# SUB ROM const data outside 0xFFE30000-0xFFE3FFFF (work list SE)

*Source: SUB ROM const data outside `ffe30000`–`ffe3ffff` (work list SE). Dated 2026-11-15. Cleaned copy of the workspace findings file.*

Work list: 213 rows. Named 138 bases (133 C, 5 I); the other 75 rows are interior bytes of the arrays/structs below
(table elements, string tails, `0x1[R2]` element refs). Nothing left unnamed. Names: `annotations/sub/sub_vSE.tsv`; types
`se_sci_baud_t`, `se_serial_cfg_t`, `se_bar_step_t`, `se_sjis_map_t` in `annotations/sub/sub_vSE.spec`.

## Map

| Range | Content |
|---|---|
| FFE00100-FFE00115 | `g_hex_digits_ver_str` "0123456789ABCDEF" + **"01.02" = SUB firmware version** (link_build_reply parses chars 0x10/0x11 and 0x13/0x14 into reply bytes 0x6F/0x70, so MAIN gets SUB version 01/02) |
| FFE00118-FFE0012D | `g_sci_baud_tbl` 11 × {SMR,BRR} for SCI1/2/6 |
| FFE0012E-FFE00141 | `g_scifa10_baud_tbl` 10 × {SCSMR,SCBRR} |
| FFE00144 | `g_sd_func_bit_tbl` 0x01 (then 02 04 08 10) |
| FFE00149-FFE001F3 | FAT16/FAT32 boot sector templates ("NO NAME    FAT16/FAT32") and first FAT entries, used only by the uncalled card format (`open_G6.md`) |
| FFE001F4-FFE00257 | `g_bcd_from_byte_tbl` 0..99 -> BCD |
| FFE1C9FE-FFE1CAFD | `g_disp_font_char_remap_tbl` ASCII -> glyph index (0x64 = blank) for disp_draw_text |
| FFE1CB08, FFE1D466/4A8/4EA/52C, FFE2D184/1C6/208 | 8 × `se_bar_step_t[33]` SQL/S-meter bar width tables (one per screen layout); all identical non-linear 0..29 px except FFE1D466 (mono screen, linear 0..32) |
| FFE2F1EC-FFE2F2BC | C runtime (printf): flag chars, 32-char pad strings (" ", "0", "*", "+", "-"), hex digit sets |
| FFE2F2BD | "" used by the C-locale block FFE3F8BC |
| FFE2F2BE-FFE2F335 | six word[10] digit-weight tables (BCD 0x10/0x100/0x1000 steps and decimal 10/100/1000 steps) used by the unreferenced helpers bcd_from_word (ffe3fd3a), bcd_from_byte_div (ffe3fe0c), bcd_to_word (ffe3fe91) and bcd_to_byte (ffe3feee); see open_OC.md |
| FFE2F336 | `g_link_tmr_reload_tbl` {2, 400, 20} link soft timers |
| FFE2F33C-FFE2F353 | `g_serial_port_cfg_tbl` 4 × `se_serial_cfg_t` |
| FFE2F354-FFE2F553 | g_crc16_ccitt_tbl word[256], polynomial 0x1021; used only by the uncalled crc16_ccitt and crc16_ccitt_update (open_G1.md) |
| FFE2F554-FFE2F5A7 | three zero-terminated SJIS remap lists (NEC row 13, IBM ext) |
| FFE2F5A8-FFE33321 | `g_sjis_to_ucs2_8140_tbl` UCS-2 for SJIS 0x8140-0x9FFC (7869 words); E040.. half at FFE33322 (other range) |
| FFE8FB34-FFE8FB54 | environ strings ENV1/ENV2/ENV9 (table FFE3DF40) |
| FFE8FB55-FFE8FBE5 | FAT layer: stdin/stdout/stderr names, illegal-char sets, numeric tail "1", LFN-only chars "+,;=[]", FS type names, FSInfo signatures "RRaA"/"rrAa", ":\LMREPAIR" |
| FFE8FBF8-FFE8FD54 | SD application paths and fopen modes (see below) |
| FFE8FD58-FFE8FE77 | Bluetooth module AT commands and response tokens |
| FFE8FE78-FFE8FEF3 | UI text: sub-kHz suffixes, "MB", entry headers, memory-list and BT-list soft keys, per-layout ">" cursor marks |
| FFE8FEF4-FFE8FF30 | C runtime: printf length qualifiers "hjltzL", float hex digits, "0", ".", "false"/"true" |

## Serial ports (FFE2F33C, confirmed)
SCI2 = MAIN link **500000 baud 8N1**; SCIFA10 9600 8N1; SCI6 115200 8N1 (BT module, AT strings); SCI1 9600 8N1.
The baud tables fit PCLKB = 48 MHz with a 16x base clock (e.g. 115200: n=0, N=25; 500000: n=0, N=5; 9600: n=1, N=77).
Code 0x1E0 gives ~50000 baud (01/0E). sci2_set_format's default entry (FFE0012C = 00/1E, ~96.8k) differs from the
others' default (9600).

## SD layout strings (bear on the SD backup format)
- Root `I:\` (FFE8FCA5, copied as a dword into g_sd_path) + `\` (FFE8FCA9) + folder + file.
- Folder table FFE37414 (index = link 0xC9 byte): 0 FTM150, 1 FTM150\BACKUP, 2 FTM150, 3 FTM150_MEMORY-CH, 4 QSOLOG, 5-7 FTM150.
- File table FFE3743C: QSOMNG, QSOMSGFAT, QSOPCTFAT, QSOMSGDIR, QSOPCTDIR, QSOMSG, WAVMNG, QSOWAVFAT, QSOWAVDIR (.dat); `$index.dat` at FFE37460.
- Folders created at mount (FFE37468): I:\FTM150, I:\FTM150\BACKUP, I:\FTM150\GPSLOG, I:\FTM150_MEMORY-CH, I:\QSOLOG, I:\PHOTO, I:\VOICE.
- `\Backup.bin` (FFE8FD3D, sd_backup_bin_paths), `I:\RECBACKUP` recording journal, `I:\LMREPAIR` FS journal, `.dat` ext (sd_job_submit).
- fopen modes: SD layer w/a/r+/r at FFE8FD28-2F; recorder/player copies at FFE8FD4C-54.

## Bluetooth
Init sequence (bt_send_init_seq): AT+AUTOLINK=1, AT+MICGAIN=8, AT+SPKGAIN=11, AT+HFPCONN. Others: AT+SCAN=0/1,
AT+AUTOLINK=0, AT+RESTORE, AT+HFPAUDIO=1, AT+MICEN=0/1, AT+PLIST, AT+HFPCONN=<12 hex BD addr>. Parsed tokens: OK, ERROR,
+HFPSTAT, +DEVSTAT, +HFPDEV, +SCAN, +HFVGS, +HFPAUDIO, +HFPHUNG, +PLIST.
