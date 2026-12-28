# G6: uncalled functions in the application part of SUB, `ffe613d7`–`ffe8f70a`

Scope: 85 functions (about 9 KB) that nothing live calls or points to. Sources: `work/bundle/sub` (disassembly first), the SUB V01.02 ROM image and the notes named below. All addresses are SUB unless marked MAIN. Names: `annotations/sub/sub_gG6.tsv`.

## Counts

85 functions named, 85 C, 0 I. 18 globals named, all C. No live path to any of the 85 was found. `C` covers what the code does; where this file says what a routine was meant for, that is marked I.

## 1. The 4.6 KB block at ffe63110 is a full SD card format, not a screen

**Verdict:** C. `sd_fmt_card` ffe64188 to `sd_fmt_progress_dec` ffe63110 (22 functions) format a whole card: partition table, boot sector, FATs, root directory. The drawing function of the work list is `fs_memcpy` ffe5ca8c, and the "bitmaps" are format parameters and a boot sector template. There are no icons to name.

| Address | Name | Content |
|---|---|---|
| ffe00149 | `g_sd_fmt_boot_fat16` | boot sector template, 62 bytes, "NO NAME", "FAT16"; `sd_fmt_write_boot` changes the 6 to 2 for FAT12 |
| ffe00187 | `g_sd_fmt_boot_fat32` | boot sector template, 90 bytes, "NO NAME", "FAT32" |
| ffe001e1, ffe001ed, ffe001f1 | `g_sd_fmt_fat32_head`, `_fat16_head`, `_fat12_head` | the first reserved FAT entries |
| ffe370b8 | `g_sd_fmt_param_sdhc` | 2 entries of 0x2C bytes for SDHC cards |
| ffe37110 | `g_sd_fmt_param_sdsc` | 11 entries of 0x2C bytes for standard-capacity cards |

The five addresses of the work list from ffe3713c on are entries inside `g_sd_fmt_param_sdsc`, so they have no labels of their own:

| Entry | Address | Card below | Sectors/track, heads | Boundary unit | Cluster | FAT |
|---|---|---|---|---|---|---|
| 0 | ffe37110 | 2 MiB | 16, 2 | 16 | 16 | 12 |
| 1 | ffe3713c | 8 MiB | 32, 2 | 16 | 16 | 12 |
| 2 | ffe37168 | 16 MiB | 32, 2 | 32 | 32 | 12 |
| 3 | ffe37194 | 32 MiB | 32, 4 | 32 | 32 | 12 |
| 4 | ffe371c0 | 64 MiB | 32, 8 | 32 | 32 | 12 |
| 5 | ffe371ec | 128 MiB | 32, 8 | 64 | 32 | 16 |
| 6 | ffe37218 | 256 MiB | 32, 16 | 64 | 32 | 16 |
| 7 | ffe37244 | 504 MiB | 63, 16 | 128 | 32 | 16 |
| 8 | ffe37270 | 1008 MiB | 63, 32 | 128 | 32 | 16 |
| 9 | ffe3729c | 2016 MiB | 63, 64 | 128 | 64 | 16 |
| 10 | ffe372c8 | above | 63, 128 | 128 | 64 | 16 |

The SDHC entries use 63 sectors per track, 128 or 255 heads (change at 0x7E0000 sectors), boundary unit and partition start 8192, 64 sectors per cluster, FAT32. The sizes look like the tables of the SD Association's file system specification (I, from memory; the specification is not in the repo).

**How it works.** `sd_fmt_card(drive)` finds the volume. `sd_fmt_card_run` starts the card like `sd_card_mount` ffe62e74, up to three times. `sd_fmt_calc_layout` takes the capacity from the CSD and works out the layout. Then follow the MBR with one partition, the boot sector (FAT32: with its backup at +6), FSInfo at +1 and +7, both FATs and the root directory. MMC cards (ffe6422e) and cards of 32 GiB or more (ffe63cc8) are refused with -5. The step counters card+0x2F4 (left) and card+0x2F8 (total) have no reader, so no progress display is left.

**What it means for the radio.** The live FORMAT (op 0x50, `fs_format` ffe57aaa) only clears the FATs and the root directory of a card that is already mounted as FAT12/16/32 (`open_QSD.md` §3). This block would also format a blank card, a card with a damaged partition table, or an exFAT card below 32 GiB. The radio contains the code but MAIN has no way to start it. **C** for the code; that such a card fails in the live FORMAT is **C** from code, not tried on a radio. It is a library option the product does not use, like the blocks in `open_G2.md` and `open_G5.md` (I).

**exFAT.** The format tests for FAT bits 0x40 in four places (ffe63ce1, ffe64133, ffe632a7, ffe632fa), but no parameter entry has that value and `sd_fmt_write_fats` returns -2 for it. exFAT was foreseen but not written here either.

**Size of the card struct.** The block uses card+0x2C8..0x2F3 (parameters) and +0x2F4, +0x2F8. `g_sd_card` 22b7c is therefore 0x2FC bytes and ends exactly at `g_sd_drv_ctx` 22e78; the table says 0x2D0.

## 2. The missing halves of live features

| Feature | Uncalled part | What it shows |
|---|---|---|
| Append stream | `sd_append_init`, `_pause`, `_resume`, `_write`, `_get_state`, `sd_append_queue_put`, `sd_append_stream_open_m1` | `sd_append_queue_put` is the only code that raises `g_sd_append_queue_count` (ffe6e80f). So even if MAIN opened the stream with job type 2, SUB would never write a byte to the file. The dormant state found in `open_OM.md` (question 26) is deeper than a missing MAIN command: the data source in SUB is gone too. **C** |
| Voice recorder | `rec_open_next_part` ffe6ca4f | long recordings were to be split into numbered files; nothing raises `g_rec_part_no` or starts a new part. **C** |
| Card index | `sd_request_reindex` ffe66668 | the only writer of 3 to `g_sd_job_pending`, so it is the missing trigger of the dead branch in `sd_task` (ffe6b504–ffe6b534). `sd_task` keeps a 3 that is set while a job runs (ffe6b50f–ffe6b519), so a job handler was probably meant to request the rebuild (I). That call would have cured the stale index after a backup (chapter 7) |
| Folder creation | `sd_job_make_folders` ffe684c2 | a job of its own that makes the folders of `g_sd_folder_name_tbl`; now part of `sd_index_rebuild`. **C** |
| Bluetooth timers | `bt_at_wait_tick`, `bt_countdown_tick`, `bt_hfp_seq_tick` | see below |
| USB | `usb_dplus_pullup_off` ffe710c4 | the detach to match `usb_vbus_changed`; without it the D+ pull-up is never switched off by this path. **C** |
| Inputs, dimmer, ADC | `in_encoders_stop`, `in_encoders_clear`, `dac_disable_link_control`, `adc_ch23_enable`/`_disable` | the "off" side of functions of which only the "on" side is called. **C** |

**Lost AT timeout.** `bt_at_wait_tick` ffe6f7ce is the timeout of `g_bt_at_wait`: 500, less 5 per call. At the 200 Hz of `sub_timer_tick` that would be 0.5 s (I: rate and caller are reasoned). It is not called, so after AT+SCAN=0 the word is cleared only by an OK or ERROR from the module (ffe6f4ba, ffe6f4f8). Until one arrives, `bt_queue_hfpconn`, `bt_send_restore` and `bt_send_scan_stop` refuse to send. If the module's answer is lost, connecting by address, module reset and stopping a search are blocked until any later OK or ERROR, or a restart. **C** from code, not tried on a radio.

## 3. Unused library parts

- **Bit, BCD and byte-order helpers, ffe72823–ffe72cc0 (17 functions).** All `util_`. Several do the job of the live `bcd_*` functions. `util_bcd_to_digits` passes the codes 0x64 (blank glyph) and 0xCA through; the meaning of 0xCA is not shown. **C**
- **C library streams, ffe8d1af–ffe8dcbe.** `rt_freopen`, `rt_fclose`, `rt_fflush`, `rt_foprep`, `rt_fofind`, `rt_fofree`, `rt_fopen_low`: the only root is the uncalled stdio start-up ffe3f9d5 (`open_G1.md`). The SD card code uses its own `fs_` functions. Also three table getters and `rt_dtou`, a second entry into `rt_dtoi`. **C**
- **Seven empty functions** (ffe70fbd, ffe71bde, ffe71bdf, ffe71be0, ffe727c6, ffe8f6f9, ffe8f70a). The last two stand among the unused-vector stubs but end in RTS, not RTE. **C**

## 4. Check of the readings in open_QSV.md section 1

All of its readings in this range hold, with one addition: ffe71856 returns whether e444 is not 0, not the value (its table row already says so). "Opens the next part" for ffe6ca4f is right, but the routine changes neither the part number nor `g_audio_path`, so it would need a caller that does.

Oddities in dead code, for the record: `sd_append_write` does not limit the length to its 0x80-byte buffer (ffe6dc92); `rec_open_next_part` tests a constant instead of the `fs_fseek` result (ffe6ca9f) and calls `fs_fclose(0)` when the open fails (ffe6cbc7); `sd_wait_card_state` has no timeout.

## 5. Proposed edits elsewhere

| File | Exact old text | New text |
|---|---|---|
| `annotations/sub/sub_sd.tsv` 22b7c, type | `byte[0x2D0]` | `byte[0x2FC]` |
| `annotations/sub/sub_sd.tsv` 22b7c, comment | `type +0x2C0)` | `type +0x2C0; +0x2C8..0x2FB format parameters and step counters, used only by the uncalled sd_fmt_* code)` |
| `annotations/sub/sub_sd.tsv` 9239, comment | `4 = job in slot, 3 = re-index` | `4 = job in slot, 3 = re-index (written only by the uncalled sd_request_reindex ffe66668)` |
| `annotations/sub/sub_vSC.tsv` e1ec, comment | `sd_append_stream_step runs while non-zero` | `sd_append_stream_step runs while non-zero. Raised only by the uncalled sd_append_queue_put (ffe6e80f), so always 0` |
| `annotations/sub/sub_vSC.tsv` 5a2d4, comment | `append stream state: 0 closed, 2 open (` | `append stream state: 0 closed, 1 paused (only the uncalled sd_append_pause sets it), 3 never opened (D-init, and sd_task ffe6b467 on card removal), 2 open (` |
| `annotations/sub/sub_vSC.tsv` 5a3f4, comment | `cleared by bt_parse_response on OK/ERROR;` | `cleared only by bt_parse_response on OK/ERROR, because its timeout bt_at_wait_tick ffe6f7ce (bits 31-16 time left, bit 15 running) is uncalled;` |
| `annotations/sub/sub_vSC.tsv` e414, comment | `[2]/[3] values at 0xE41E/0xE422 read by adc_get_value(4/5)` | `[2]/[3] values at 0xE41E/0xE422 read by adc_get_value(4/5), their enable flags written only by the uncalled adc_ch23_enable/disable and rec_wav_init, no reader` |
| `annotations/sub/sub_rS1.tsv` 22e88, comment | `0 init, 2 levels accepted from MAIN (dac_enable_link_control)` | `0 init, 1 levels from MAIN ignored (only the uncalled ffe663b6 and ffe663ca set it), 2 levels accepted from MAIN (dac_enable_link_control)` |
| `annotations/sub/sub_vSB.tsv` ab1a, comment | `cleared by usb_init` | `cleared by usb_init. Read only by the uncalled getter usb_get_upload_done ffe7181d` |
| `annotations/sub/sub_rS2.tsv` ffe6db08, comment | `Only caller sd_append_stream_open (ffe6a256)` | `Callers sd_append_stream_open (ffe6a256) and the uncalled sd_append_stream_open_m1 (ffe6a347)` |
| `annotations/sub/sub_vSC.tsv`, rows 55f5c, e434, e436, e444, e1f1, 5a3f0 and `sub_vSB.tsv`, rows 9234, 9235 | `(undisassembled)` | delete; the code is now disassembled and named |
| `docs/notes/sub_sd_writer.md` line 291 | `The only writes of `[0x9239]` are `#4` (`ffe688a5`, `FUN_ffe6861a`) and `#0` (sd_task).` | `The only live writes of `[0x9239]` are `#4` (`ffe688a5`, `FUN_ffe6861a`) and `#0` (sd_task); `#3` is written only by `sd_request_reindex` `ffe66668`, which nothing calls.` |
| `docs/notes/open_OK.md` line 85 | `from a delayed request (`[0x9239]` = 3)` | `from a delayed request (`[0x9239]` = 3; its only writer `sd_request_reindex` ffe66668 is uncalled)` |
| `docs/notes/sub_rS1.md` line 40 | `(probably not: an SDXC card would have to be reformatted as FAT32 with `fs_format`)` | `(probably not, and `fs_format` cannot convert it: it needs a mounted FAT volume. Only the uncalled `sd_fmt_card` ffe64188 writes a new file system, and only below 32 GiB)` |
| `docs/notes/sub_vSE.md` line 17 | `("NO NAME    FAT16/FAT32") - not on the list` | `("NO NAME    FAT16/FAT32") and first FAT entries, used only by the uncalled card format (`open_G6.md`)` |
| `docs/writeup/07-sd-and-backup.md` line 50 | `A third call site is dead code.` | `A third call site, a delayed request in `sd_task` (SUB ffe6b534), never runs: its only trigger, `sd_request_reindex` SUB ffe66668, is not called.` |
| `docs/writeup/07-sd-and-backup.md` line 60 | `an exFAT (SDXC) card would have to be reformatted as FAT32` | `an exFAT (SDXC) card must be reformatted as FAT32 on a PC: the radio's FORMAT only clears an existing FAT volume, and the full card format in SUB (`sd_fmt_card` ffe64188, below 32 GiB) is never called` |
| `docs/open-questions.md` row 26 | `The recorder, the WAV player and the append stream never run with this firmware pair.` | `The recorder, the WAV player and the append stream never run with this firmware pair. The append stream also has no live data source in SUB (`notes/open_G6.md`).` |
| `docs/open-questions.md` §28, new item | – | `- **Bluetooth command wait without a timeout:** the timeout of `g_bt_at_wait` (`bt_at_wait_tick` `SUB ffe6f7ce`) is not called, so a lost answer to AT+SCAN=0 blocks connecting by address, module reset and a further search stop until any later OK or ERROR (`notes/open_G6.md`).` |

Optional type: a struct for the 0x2C-byte parameter entries, also at card+0x2C8. Fields shown by the code: +0 word sectors per track, +2 word heads, +4 dword boundary unit, +8 dword partition LBA, +0xC dword sectors, +0x10 word sectors per cluster, +0x12 word bytes per sector, +0x14 byte FAT bits, +0x18 dword sectors per FAT, +0x1C word reserved sectors, +0x20 dword sectors before the data area, +0x24 dword highest cluster number, +0x28 dword recomputed sectors per FAT.

## 6. Open

- Which code was meant to feed the append stream. The 128-byte records and the QSOLOG folder suggest a QSO log (I); no producer is left in the image.
- The meaning of digit code 0xCA in `util_bcd_to_digits`.
- What reads card+0x2F8 or 0x2F4 in the full library: probably a progress call that was not linked (I).
