# Open items, job G1: uncalled SUB code from ffe3f9d5 to ffe480da

*Scope: the 55 functions of SUB V01.02 between `ffe3f9d5` and `ffe480da` that nothing calls (question 27). Sources: `work/bundle/sub` (disassembly first) and the little-endian ROM image. All addresses are SUB. Names are in `annotations/sub/sub_gG1.tsv`.*

## What the code is

Nothing here is a removed radio feature. It is the unused remainder of ordinary source files that the linker kept whole, between live functions of the same files. A search of the ROM for a 32-bit pointer to any of the 55 entries found none, and no real path to them turned up. **C**

- **C library stdio, low-level half (`ffe3f9d5`–`ffe3fd39`).** Start-up and shutdown of the three standard streams, the low-level open/close/read/write, and a character input and output that calls **address 0** with a function code (0x1210000 in, 0x1220000 out) in R1 and a parameter block in R2 (`ffe3fd14`, `ffe3fd2f`). Address 0 is on-chip RAM, so this would crash on the radio. **C** It matches the simulator I/O of the Renesas start-up samples, left in the project unchanged. **I** So `printf`, `puts` and stdin have no working output or input on SUB, and no debug console is hidden behind them. **C** for these low-level routines.
- **Digit helpers (`ffe3ff66`–`ffe401e0`).** Five more of the BCD, decimal and ASCII conversions next to those in `open_OC.md` §1. Only the hex pair is live. **C**
- **Emptied external flash driver (`ffe417b5`–`ffe4181f`).** Four empty stubs and one intact routine that polls a 16-bit bus address: bit 7 against the written data, bit 5 as time-out. That is the data polling of a parallel NOR flash. The stubs' argument shapes fit erase(address) and program(destination, source, length). The driver points to a flash on the external bus of an earlier board or of a template; nothing shows one on this radio. **I**
- **Serial format string (`ffe41b0e`).** Sets a port from text such as `5000,8,1,N,N`. **C** It parses a flow-control field that no `set_format` function reads, and its baud list lacks 0x60 and 0x480. A string that asks for 9600 or 115200 baud therefore gives 500 kbit/s. **C** The live code uses the ROM table `FFE2F33C`, so this has no effect.
- **CRC-16 (`ffe43e50`, `ffe43e90`).** Polynomial 0x1021, start value 0 or given, with a table at `FFE2F354`; all 256 entries match a computed table. Nothing live uses it, so neither the MAIN link nor the SD code has a software CRC. **C**
- **SD file library, unused calls (`ffe4419a`–`ffe480da`).** `fgetc`, `fgets`, `fputc`, `fputs` and `feof`, each in the library's usual layers, plus the lock-delete stubs of its teardown `ffe53966`. Of the stream calls the application uses only `fopen`, `fread`, `fwrite`, `fseek`, `ftell`, `fflush` and `fclose`, besides file-level calls such as rename and remove. This supports the reading that the file system is a complete general-purpose library with a stdio-style interface. **C** for the functions, **I** for the origin.

## Counts

| | C | I | Total |
|---|---|---|---|
| Functions | 47 | 8 | 55 |
| Globals | 5 | 0 | 5 |

No function of the work list is left unnamed.

## Points worth knowing

- **Lock stubs.** `ffe4417b`–`ffe4434c` hold eight groups of four stubs in the order lock, unlock, create, delete: cache, FAT, device, FILE table, DIR table, one unused, journal, global. The teardown `ffe53966` calls the delete stubs in the same order as `fs_init` `ffe535ca` calls the create stubs, with errno -0x30 global, -0x32 cache, -0x31 FAT, -0x33 FILE table, -0x34 DIR table, -0x41 journal. The bodies are empty, so the `C` of these names rests on the call sites, the errno codes and the position in the group.
- **`fs_fputc` is costly by design.** `fs_fputc_core` writes the sector buffer, the FSINFO sector (FAT32) and the directory entry after every byte (`ffe45e6f`, `ffe45e92`, `ffe45ef7`). `fs_fputs` does it once per string.
- **`fs_feof` differs from C.** It compares position and size (`ffe480c7`), so it is true as soon as the last byte has been read. On a bad FILE it returns -1, which is also not 0.
- **File mode byte.** The checks at `ffe4593c` and `ffe45ceb` agree with `fs_fopen_open_entry`: FILE+0x442 is 0x01 read, 0x10 write, 0x20 append, with both bits for the `+` modes (0x11, 0x21), and 0xFF while the slot is being opened.
- **`link_put_disp_frame` `ffe4174a`** is a function form of the frame copies that `link_handle_frame` makes inline (`ffe40e2b`, `ffe40e77`). It does not set the "copy changed" flag 0x2E, so it looks older than that flag. **I**

## Left at I

| Address | Name | What is missing |
|---|---|---|
| ffe3fcac | `rt_lowlvl_lseek` | returns -1 and has no caller; only its place and its three arguments suggest lseek |
| ffe417b6, ffe417c2 | `flash_erase_stub`, `flash_program_stub` | bodies removed; another firmware built from the same source would show them |
| ffe417d2 | `flash_poll_dq7` | the bit tests are certain; that the device is a flash is reasoned, as no command write or address is left |
| ffe4424b, ffe44254, ffe4425d, ffe44268 | `fs_spare_lock_take`, `_release`, `_create`, `_delete` | no caller at all; the roles come from the order of the other groups |

`g_link_unk_2d` (0x2D) is C for its use only. Nothing writes it and only the uncalled `ffe403f9` reads it, so its purpose is unknown.

## Older statements checked

- **"No CRC polynomial constants appear in SUB"** (`sub_sd_writer.md`) is wrong: the table for 0x1021 is at `FFE2F354`. The conclusion stands, since only uncalled code uses it.
- **"Undisassembled"** no longer holds for `ffe3f9d5` and `ffe400d3`.
- The statements about `g_rt_files`, `g_link_frame_store_state`, the soft-timer groups and the two display frame buffers stay true for running code. The new functions add only uncalled readers and writers.

## Proposed edits elsewhere

- `annotations/sub/sub_oOC.tsv`, row e6d4, old: `only by the uncalled ffe3f9d5 (undisassembled)`, new: `only by the uncalled rt_init_iolib (ffe3f9d5)`.
- `annotations/sub/sub_oOC.tsv`, row ffe2f2fa, old: `also MOV.L #0xffe2f2fa at ffe40100 in the undisassembled routine at ffe400d3`, new: `also the uncalled dec_ascii2_to_byte ffe400d3`.
- `annotations/sub/sub_vSE.spec`, `se_serial_cfg_t`, old: `  0x05 byte pad I  0`, new: `  0x05 byte flow C  flow control as parsed by the uncalled serial_set_format_str: 1 H, 2 X, else 0; no set_format function reads it, 0 in the ROM table`.
- `annotations/sub/sub_sd.tsv`, row ffe4d341, old: `FILE valid: -? if NULL or fp+0x442 (in use) is 0`, new: `FILE valid: -0xD if NULL, -6 if fp+0x442 (open mode, 0 = free) is 0, else 0`.
- `docs/notes/sub_sd_writer.md`, old: `no CRC polynomial constants appear in SUB)`, new: `the only CRC in SUB, a CRC-16 0x1021 table at FFE2F354, is used by uncalled code alone, see open_G1.md)`.
- `docs/notes/sub_rS1.md`, old: `+0x442 read-only`, new: `+0x442 open mode (0 free, 0x01 read, 0x10 write, 0x20 append, + modes 0x11/0x21)`.
- `docs/notes/sub_vSE.md`, after the row `FFE2F33C-FFE2F353`, add: `| FFE2F354-FFE2F553 | g_crc16_ccitt_tbl word[256], polynomial 0x1021; used only by the uncalled crc16_ccitt and crc16_ccitt_update (open_G1.md) |`.
- `docs/writeup/06-sub-platform.md`, old: `five BCD/hex helpers at SUB ffe3fd3a–ffe3ff35 have no callers;`, new: `ten BCD, decimal and hex helpers at SUB ffe3fd3a–ffe401e0 have no callers;`.
- `docs/notes/open_OC.md` §1, the bullet that starts `The gaps ffe3ff66–ffe4004a`: add at its end `All seven are now named, see open_G1.md.`

## New open questions

None that matter for the product. If a second RX firmware from the same maker is ever decoded, `ffe417b5`–`ffe4181f` is worth comparing with it.
