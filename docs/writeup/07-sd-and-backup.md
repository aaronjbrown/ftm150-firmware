# 7. The SD card and backups

This chapter answers the second headline question: **how does a backup get from the settings EEPROM onto the SD card?** The byte-level format of the backup files is the subject of the **ftm150-backup** repo; §7.6 summarises it and gives the firmware evidence.

## 7.1 The short answer

1. MAIN reads its EEPROM in 128-byte blocks, four blocks per 512-byte group, with a 128-byte `AH086$` header in front of the first group (`bk_build_header_group` MAIN fffadc4d, `bk_stream_next_group` MAIN fffad8d2). **C**
2. It sends each group to SUB over the 500 kbit/s link as eight hex-text data frames: op 5 creates the file, op 6 appends (191 times for an ALL backup), op `0x11` closes it ([chapter 5](05-main-sub-link.md)). **C**
3. SUB decodes the hex and `fwrite`s each 512-byte group to the open file with its own FAT library, through the on-chip SD host (SDHI). **SUB adds no header, framing, checksum or padding.** **C**

So the file is a raw EEPROM image behind the header. **C**

## 7.2 The call chain

```
MAIN bk_build_header_group (fffadc4d)  header + 3 blocks into the 512-byte buffer 0x33800
MAIN link_st5_idle (fffac06e)          op 5, folder 1, length 0x200
MAIN bk_stream_next_group (fffad8d2)   next 4 blocks; op 6 … ; when done, op 0x11
       │  link frames (status frame with the job, then 8 data frames)
       ▼
SUB  link_handle_frame (ffe40678)      hex → binary into the request block
SUB  sd_job_submit (ffe6861a)          folder "FTM150\BACKUP", name + ".dat"
SUB  sd_task (ffe6b412) → sd_job_dispatch (ffe688b4) → sd_job_write (ffe68d8d)
SUB  sd_stream_write (ffe6b916)        op 5: fopen("w"); op 6: fwrite; op 0x11: fclose
SUB  link_build_reply (ffe41051)       echoes the job id → MAIN sends the next group
```

**C** for every step. If SUB is already busy, the request is dropped silently and MAIN times out. **C**

## 7.3 What each backup type contains

The backup type is selected by a mode byte on MAIN. SUB tells the types apart **only by file size and folder**. **C**

| Type | Folder on the card | Size | EEPROM content (after the 128-byte header) | Tag |
|---|---|---|---|---|
| ALL (`CLN…`) | `I:\FTM150\BACKUP` | `0x18000` (98,304 B) | A0 `0x0080`–`0xFFFF`, then A2 `0x0000`–`0x7FFF` | **C** (code and SUB's size check) |
| MEM | `I:\FTM150_MEMORY-CH` | `0xA200` | channel-related ranges only | **C** (size), **I** (exact ranges) |
| SYS | `I:\FTM150\BACKUP` | `0x400` | a few settings blocks | **C** (size), **I** (exact ranges) |

In the ALL file, **file offset = EEPROM address** for A0 (the header occupies offsets `0x00`–`0x7F`, where A0 has no live data). **C** Which of MAIN's mode values is which type was first inferred from the folders and sizes. SUB's index, whose three sections (ALL, MEM, SYS) match MAIN's types 0, 1 and 2, supports that mapping. **I** (strong)

The header (built by `bk_build_header_group`): magic `AH086$` at +0, the market byte at +8 (a copy of the ROM stamp at EE `0x47F`), the variant byte at +9 (a copy of the destination code at EE `0x47D`), the MAIN version at +`0x0A`, and a sum8 of the preceding bytes at +`0x7F`. **C** There is no other checksum in the file. **C**

## 7.4 `$index.dat`

`I:\FTM150\BACKUP\$index.dat` lists the backups the radio offers for restore. **SUB writes it; MAIN only reads it.** **C**

- It is `0x2D0` bytes: three sections (ALL, MEM, SYS) × 10 entries × 24 bytes. Each entry is a BCD timestamp (YY MM DD hh mm ss), the 16-byte file name without `.dat`, and two zero bytes, newest first. No magic, count or checksum. **C**
- `sd_index_rebuild` (SUB ffe6667b) builds it by scanning the folders. Files are accepted only with the exact size, a `.dat` suffix and printable names; the `CLN`/`SYS` prefix is not checked. **C**
- It is rebuilt **only** on a card-mount edge (power-up or card insertion), or by op `0x73`, which MAIN sends only from SD FORMAT (`sd_menu_format` MAIN fffb40ca). A third call site, a delayed request in `sd_task` (SUB ffe6b534), never runs: its only trigger, `sd_request_reindex` SUB ffe66668, is not called. **C**
- **So after a backup, the card's index is stale** until the next power-up, re-insertion or format. MAIN shows the new backup from its own RAM copy in the meantime (`bk_pick_slot_name` MAIN fffac3bb). **C**
- Only files dated in 2000 or later are listed. At the end of a rebuild SUB sets its software clock to the newest timestamp it found (`clk_set_bcd_if_valid` SUB ffe8cd74, called from `sd_index_rebuild`). Since the clock starts at 2024-06-01 on every boot, backups are never dated before 2000, and newest-first order holds across power cycles. **C** (mechanism)

## 7.5 The file system and the SD driver

The file system is **not ChaN FatFs**. It is a POSIX/stdio-style FAT library (`fs_fopen` SUB ffe443d2 with `"r"`, `"w"`, `"a"`, `"r+"`; `fs_fwrite` SUB ffe4699d; `fseek`, `remove`, `rename`, `mkdir`, `opendir`, …) with negative errno codes, drive letters (`I:`), Shift-JIS support, 8.3 and long names, and a fail-safe journal. The vendor is unknown; unused code in the library gives new files the short-name extension `CEN`, which may be a hint (**I**, [open_G3](../notes/open_G3.md)). **C** (API shape)

| Feature | Detail | Tag |
|---|---|---|
| FAT types | FAT12, FAT16 and FAT32. exFAT is recognised at mount, but **there is no exFAT allocation code**; an exFAT (SDXC) card must be reformatted as FAT32 on a PC: the radio's FORMAT only clears an existing FAT volume, and the full card format in SUB (`sd_fmt_card` ffe64188, below 32 GiB) is never called | **C** (no allocator), **I** (usability) |
| `LMREPAIR` journal | 4 × 512 bytes at `X:\LMREPAIR`; every directory-changing call logs a record before it writes and clears it afterwards; replayed at mount (`fs_journal_replay` SUB ffe544c9). It protects **metadata only**, not file data | **C** |
| journal reset | `sd_repair_journal_reset` (SUB ffe683f6) depends on an enable flag that nothing ever sets, so it never runs | **C** |
| locks | all lock and unlock hooks are stubs: there is no RTOS | **C** |
| unused calls | about 60 KB of SUB is library code that nothing calls: UCS-2 path forms of most calls, character I/O, move, file times, volume check and repair, FAT copy, file split/insert/concatenate, a full card format ([open_G1](../notes/open_G1.md) to [open_G6](../notes/open_G6.md)) | **C** |
| timestamps | FAT times come from SUB's software clock | **C** |

The block driver uses the **native SD host interface (SDHI) at `0x8AC00`**, 4-bit bus, with DMAC channel 3 moving data in 512-byte blocks. It does not use SPI; CRCs are checked in hardware. **C** `sd_card_identify` (SUB ffe6299e) runs the usual CMD0/CMD8/ACMD41/CMD2/CMD3 sequence and supports SDSC and SDHC. Card detect is the SDHI CD pin through group interrupt BL1. **C**

**Power loss during a backup.** The journal keeps the directory consistent, and after replay the file size is cut to its allocated chain. The short file then fails the index's size check and is ignored. **C** (mechanics), **I** (that this is the outcome in practice)

**Full card during a backup.** There is no free-space check before a backup. When the card fills up, SUB closes the short file and reports a failed job, and MAIN shows "Error" for about 3 s (`bk_show_link_error` MAIN fffb41c4), not "SD Card Full". The short file stays on the card, but the index accepts only exact sizes, so it is not offered for restore, and the next backup overwrites it. Until the card is taken out and put back, or the radio is restarted, every further backup, restore or FORMAT also shows "Error". With ten backups of the same type on the card, the oldest of that type is deleted when the new file is opened. **C** (code; not tried on a radio) See [open_OM](../notes/open_OM.md).

**FAT copies.** Normal writes update only the first FAT: the cache copies a sector to the second FAT only when a cache line is one sector long (SUB ffe4b133–ffe4b141), and drive I: uses five (SUB ffe6139f). Only a format writes both; the library's own FAT copy function (SUB ffe4d226) is never called. A PC check of a used card may report that the two FATs differ. **C** (code), not tested on a card ([open_QSD](../notes/open_QSD.md))

## 7.6 Restore, and what is not in a backup

Restore reads the file back with op `0x0D` and op `0x0C` (512 bytes each). **SUB does no content checks**; MAIN does them in `bk_restore_group` (MAIN fffadf1d). **C**

- MAIN refuses a file whose magic, market or variant byte does not match the radio, or whose header sum8 is wrong. **C**
- **Restore never writes EE `0x400`–`0x47F`** (alignment, ID, destination code, stamps), in any mode. **C**
- The boot fix-ups of chapter 4 run afterwards (ID characters, the 174 MHz VFO patch). **C**
- **Not in any backup:** the Bluetooth paired list (RAM on MAIN, data on SUB/the module) and the voice-unit recordings (held in the FVS-2 itself). **C**

Format summary, for the ftm150-backup repo: an ALL file is exactly `0x18000` bytes, big-endian, a 128-byte header then EE A0 `0x80`–`0xFFFF` then A2 `0x0000`–`0x7FFF`; no checksum but the header sum8. The full field tables live there. The firmware addresses in this chapter and in [chapter 4](04-settings-storage.md) are the evidence to cite
for each field.

## 7.7 Other files SUB manages

| File or folder | Purpose | Tag |
|---|---|---|
| `I:\FTM150_MEMORY-CH`, `I:\QSOLOG` | MEM backups; a QSO log folder | **C** (folders), **I** (QSO log use) |
| `\Backup.bin` | temporary file used to compact 128-byte-record management files; **unrelated to settings backups** | **C** (mechanics), **I** (purpose) |
| `I:\RECBACKUP` | recovery journal for voice recordings. MAIN V01.03 starts none, so it is only checked for, at every index rebuild | **C** |
| WAV files | the dormant voice recorder ([chapter 6](06-sub-platform.md)); not created with MAIN V01.03 | **C** |

Evidence: [../notes/sub_sd_writer.md](../notes/sub_sd_writer.md), [../notes/link_protocol.md](../notes/link_protocol.md), [../notes/sub_rS1.md](../notes/sub_rS1.md), [../notes/sub_rS2.md](../notes/sub_rS2.md), [../notes/open_OC.md](../notes/open_OC.md) · Format: the **ftm150-backup** repo ·
Open questions: the FAT library's vendor is an open point in [sub_sd_writer](../notes/sub_sd_writer.md) §7
