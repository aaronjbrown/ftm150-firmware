# SUB range S4 (`ffe7a000`–`ffe80fff`): LCD screen renderers

*Source: SUB range S4, `ffe7a000`–`ffe80fff`. Dated 2026-11-14. Cleaned copy of the workspace findings file.*

Names: `annotations/sub/sub_rS4.tsv`. All 142 `FUN_` in the range are named: 119 C and 23 I. Six RAM globals are also named.
Tags: **C** = seen in code or data, **I** = inferred.

## How the SUB draws the LCD (context, outside the range)

- Framebuffer: 192 × 54 pixels, one byte per pixel, at RAM `0xB40E`. `[0xE1CF]=1` marks it dirty. **C**
- Primitives (not in S4; they are left for their own range): `ffe72ce1` fill_rect(x,y,w,h,on), `ffe72e2f` blit(x,y,&bitmap,normal),
  `ffe72f64` draw_string(x,y,font,map,str,len,gap,normal), `ffe72dab` frame(x,y,w,h,{thick,on}), `ffe7221b` get bitmap w/h.
  A bitmap descriptor is `{s16 w, s16 h, u8 *pixels}` (one byte per pixel). I rendered them from flash to identify the labels. **C**
- **The display is driven by MAIN.** `ffe72003` copies two 0xDC-byte buffers (`0xAE0A`→`0xAFC2`, `0xAEE6`→`0xB09E`). These are the
  220-byte MAIN→SUB link frames. It stores the XOR with the previous copy in `0xB17A` / `0xB256` as change masks. **C**
  Each screen element has a draw function and a "dirty" predicate, which tests its mask bytes or the full-redraw flag `0xAD2C`.
- The dispatcher `ffe720a4` switches on frame-B byte 0 (`0xB09E`) and then on `0xAFC3` (the 0xF3 frames) or `0xB09F` (the 0xF1 frames). **C**

## Subsystem map

| Sub-range | Screen (dispatch key) | Content | Key functions | Tag |
|---|---|---|---|---|
| `ffe7a0b0`–`ffe7bc5b` | F1 / 0x25 (`ffe79cba`, just below the range) | single-band frequency screen: big digits, name, sub-band freq, S-meter / SQL / VOL bars, SQL type (TN TS RT DC PR PG DE TD DT TR), shift ±, FM/AM, VFO/MR/HOME tag, 1–5 level columns at the bottom | `disp_s25_draw_*`, `disp_s25_dirty_*`, `disp_draw_level_column` | C (layout), I (some icon meanings) |
| `ffe7bd1e`–`ffe7dad3` | F1 / 0x24 | frequency screen with a top status-icon row (bits of `0xAFC4`/`0xAFC5`), channel number, S-meter, and a 5-line × 11-char text panel at x = 99 (`0xB0A8`…) | `disp_s24_draw_screen` + 27 drawers + 27 predicates | C / I (icon meanings) |
| `ffe7db18`–`ffe7e1f0` | F1 / 0x29 | 4-row list (label 7 + value 14), cursor `0xB0AB` | `disp_s29_*` | C |
| `ffe7e245`–`ffe7f29b` | F3 / mode 4 | 3×3 soft-key grid (6-char labels, stride 0x0A from `0xB0DB`), message bar / level graphic | `disp_m04_*` | C |
| `ffe7f2db`–`ffe7f665` | F3 / mode 0x0A | title + 3 text lines | `disp_m10_*` | C |
| `ffe7f6ad`–`ffe80665` | F3 / mode 1 | **SET-mode category grid**: DISPLAY, TX, RX, MEMORY, CONFIG, AUDIO, SIGNALING, SCAN, DATA, SD CARD, OPTION, RESET/CLONE (labels are fixed bitmaps; selection `0xB0AA` = 1..12) | `disp_set_draw_btn_*` | C |
| `ffe80695`–`ffe80d22` | F3 / mode 0x0C | **SD CARD info screen**: usage bar plus used / free / total MB | `disp_sdinfo_*`, `disp_fmt_mb` | C |
| `ffe80d84`–`ffe80dc1` | F1 / 0x22 | "FREQUENCY" / "MEMORY CH" direct-entry header (`ffe8fe8c` / `ffe8fe96`) | `disp_s22_*` | C |

## Field layout of frame A (`0xAFC2` + n), as used by the frequency screens (I unless noted)

| Address (A/B band) | Meaning |
|---|---|
| `AFC5` &3 | band selector → `0xE337` / `0xE338` (**C**) |
| `AFC8`/`AFC9` | bit0 = string-form frequency, bit1 = small font, bit2 = name display, bits3-6 = channel mode (0x08 VFO, 0x10 ?, 0x20 HOME, 0x40 memory) |
| `AFCA`/`AFCB` | bits0-2 = modulation (1 FM, 2 AM), bit3 = decimal dot, bits5-6 = shift (1 −, 2 +, 3 ±) |
| `AFCC`/`AFCD` | bit0 SQL label, bit1 VOL label, bits2-3 S-meter style, bits5-6 a 3-state tag (bitmaps ffe3d228/21c/234/258) |
| `AFCE`/`AFE1` | memory group (0..9 → MALL/MAIR/MVHF/MUHF/OTHER/PMG/PMS… bitmaps) |
| `AFCF`/`AFD0` | squelch level; `AFD1`/`AFD2` S-meter 0..10; `AFD3`/`AFD4` volume 0..127 |
| `AFDD`/`AFDF` | SQL type 1..10 (**C** from the bitmaps) |
| `B022`/`B02E` | 8 frequency digits (6 big + 2 for the sub-kHz suffix: 25/33/50/66/75) (**C**) |
| `AFE2`/`B002` | 8-char memory name |

## Bearing on settings storage / SD backup

- SUB does **not** hold radio settings in this range. Every value shown comes from MAIN's display frames, so these renderers have
  no settings or backup role. **C**
- The SET menu has a top-level **SD CARD** category (button 10). The **SD info screen** (F3 mode 0x0C) calls `sd_get_capacity_mb` itself
  (`ffe80d22`, on each full redraw). It shows used/free/total MB from `g_sdinfo_*` (`0x5A208/0C/10`). Its labels come from MAIN
  (frame text at `0xB0DB`); only the "MB" unit (`ffe8fe88`) is SUB ROM. **C** No backup/restore logic is in this range.
