# SUB const data 0xFFE30000-0xFFE3FFFF: variable naming (work list SD)

*Source: SUB const data `ffe30000`–`ffe3ffff` (work list SD). Dated 2026-11-15. Cleaned copy of the workspace findings file.*

Outputs: `annotations/sub/sub_vSD.tsv` (157 globals, 151 C / 6 I) and `annotations/sub/sub_vSD.spec` (types `sd_glyph_t`, `sd_key_t`,
`sd_smeter_seg_t`, `sd_serial_ring_init_t`, `sd_job_slot_t`, `sd_sect_copy_t`, `sd_sect_clear_t`).
All 863 work-list rows are covered: each one is either named or lies inside a named array. No rows are left unnamed.

## Key structure: glyph descriptor `sd_glyph_t` (12 B)
`{ushort w; ushort h; byte *pix; dword 0}`. `pix` holds w*h bytes, one byte per pixel (0x00/0xFF), row-major, in ROM
FFE00258..FFE2F0xx. `disp_draw_bitmap(x,y,desc,mode)` draws one; `ui_get_bytes_0_2(desc,&w,&h)` reads its size.
The fonts are reached through 256-entry pointer tables in the initialised **.data** section. Its ROM image FFE3DF40..FFE3F9D4
is copied to RAM 0x5A23C by `rt_initsct`, so RAM address = ROM - 0xFFE3DF40 + 0x5A23C.

| RAM table | ROM image | font (ROM array) | missing-char glyph |
|---|---|---|---|
| 0x5A594 | FFE3E298 | 7x7 `g_font_7x7_glyphs` FFE3885C [161] | FFE38FDC (97 refs) |
| 0x5A994 | FFE3E698 | 18x28 `g_font_18x28_glyphs` FFE3750C [101] | FFE379BC (154 refs) |
| 0x5AD94 | FFE3EA98 | 6x7 `g_font_6x7_glyphs` FFE3C3B8 [101] | FFE3C868 (154) |
| 0x5B194 | FFE3EE98 | 9x17 `g_font_9x17_glyphs` FFE3C874 [101] | FFE3CD24 (154) |
| 0x5B594 | FFE3F298 | 9x23 `g_font_9x23_glyphs` FFE3CD30 [101] | FFE3D1E0 (154) |

Font index: 0-9 digits, 10-35 A-Z, 36-61 a-z, 62-93 symbols, 0xB7-0xCA extras. The 7x7 font also has 0x65-0x92 and
0xAC-0xBD (probably kana). The "154 refs / 0 functions" rows are the missing-char glyphs that fill the unused slots.
Digit sets (10 pointers each, in .data): 0x5A404/47C/4CC/544/5B994/9E4/A34 point to 12x17 digits FFE3C238;
0x5A42C/4A4/4F4/56C/5B9BC/A0C/A5C point to 12x23 digits FFE3C2BC; 0x5A454 points to 24x28 digits FFE37494;
0x5A51C points to 32x9 digits FFE3D354.

## Address map
| Range | Contents |
|---|---|
| FFE33322-FFE36C9C | `g_sjis_to_ucs2_e040_tbl` word[7357] (SJIS 0xE040.. to UCS-2, companion of SE's 8140 table) |
| FFE36FA4 | pointer to the hex digits "0123456789ABCDEF" at FFE00100 (the fw version "01.02" follows) |
| FFE36FD8 | `g_serial_ring_init_tbl` [4] (link ring 0x2C4/0x12C4, 0x1000/0x800; 3 other ports 0x100/0x40) |
| FFE37070-FFE370B8 | SD R1 error masks per command (dword[2], indexed by card type card+0x2C6); CMD6 driver-strength args |
| FFE372F4 / FFE37384 | job-slot init tables for 0x22E8C and 0x22F1C (4 x 0x24) |
| FFE37414 / FFE37438 / FFE37460 | SD folder-name ptrs [8], QSO/WAV management file names [9], "$index.dat" |
| FFE37468 (unref) | `I:\FTM150`, `\BACKUP`, `\GPSLOG`, `I:\FTM150_MEMORY-CH`, `I:\QSOLOG`, `I:\PHOTO`, `I:\VOICE` |
| FFE37488-FFE3915C | glyphs: 24x28 digits, 18x28 font, bold 7-px button letters, key caps (13..36x11), 21x7 SQL-type tags, 7x7 font, status icons, S-meter segment glyphs, lock, logo (148x15) |
| FFE391DC..FFE3952C | S-meter segment tables (`sd_smeter_seg_t[10]`) and the popup OK/CANCEL buttons (normal and selected) |
| FFE3952C-FFE3C22C | 24 keyboard layouts `sd_key_t[40]`, stride 0x1E0: scr22 keypad, memory-tag keyboard and lay10 keyboard, 8 pages each (p1, p1_v1, p1_v2, p2, p3a/b, p4a/b; the a/b choice is b158&3) |
| FFE3C22C-FFE3D510 | 12x17/12x23 digits (12x32 set FFE3C334 unreferenced), 6x7/9x17/9x23 fonts, FM/AM tags, status labels S / S-DX / ASP / AUTO (afcc bits5-6), SQL/VOL, sub-kHz pairs .25/.33/.50/.66/.75 (b028/b029), banners (b03a), mode tags and icons VFO/M-ALL/M-UHF/M-VHF/M-AIR/HOME/OTHER/WX CH/PMG/PMS/M-GRP |
| FFE3D510/D5B0/D650 | S-meter tables for opscr, s27 and s2a |
| FFE3D6F0-FFE3D828 | message-bar graphics (b0ba C0-C2), scope step labels [10] (b0a4), 8x5 SQL tags, 7x5 shift marks |
| FFE3D8BC-FFE3D96C | C runtime: printf flag bits, _Ldtob pow10 doubles (FFE3D8E4, 9 doubles), heap min chunk 0x400, _INITSCT D/B tables |
| FFE3DF40 | .data ROM image (0x1A94 B, copied to 0x5A23C) |

The SQL tags map to `afdd`/`afdf` values 1..10 as TN, TSQ, RTN, DCS, PR, PAG, DEN, T-D, D-T, JR. This matches the MAIN `sql_type_t`.

## Integration notes
- [OB] The five arrays now start at FFE37488 (24x28 digits [11]), FFE379C8 (button letters [55]), FFE37C5C (key caps
  [240]), FFE3C22C (12x17 [11]) and FFE3C2B0 (12x23 [11]). Every digit set is [plain 0, slashed 0..9], and the RAM
  pointer tables point at [1]. The unreferenced 12x32 set FFE3C334 is g_glyph_digit12x32_tbl[11]. See open_OB.md.
- `g_glyph_digit12x17_tbl` (FFE3C238, 120 B) overlaps the bogus function `nonfunc_glyph_desc_ffe3c284` (entry FFE3C280).
  That function needs to be removed for the array type to apply.
- `g_rt_data_rom_image` is left untyped because it overlays the .data pointer tables.
- Inferred (I) rows: `g_hex_digits_uc_ptr`, `g_sd_cmd6_drv_strength_args`, `g_glyph_lbl_sdx`, and the three
  banners, now `g_glyph_banner_m_adj` / `_a_adj` / `_fctry`: the bitmaps read "M-ADJ", "A-ADJ", "FCTRY" (see open_OB.md item 2 for the MAIN triggers).
- Settings/SD/link relevance: the folder-index table (link op 0xC9 p2) and the job-slot buffer layout match
  sub_sd_writer.md. GPSLOG/PHOTO/VOICE path strings exist but nothing references them.
