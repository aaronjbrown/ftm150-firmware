# SUB range S5 (`ffe81000`–`ffe88000`): LCD screen renderers

*Source: SUB range S5, `ffe81000`–`ffe87fff`. Dated 2026-11-14. Cleaned copy of the workspace findings file.*

All 176 `FUN_` in the range are named in `annotations/sub/sub_rS5.tsv` (135 C, 41 I) plus 2 globals (`e339`, `e33a`).

## How the SUB display works (context, CONFIRMED)
- Framebuffer: 192 × 54 px, one byte per pixel, at RAM `0xB40E` (stride 0xC0). Primitives outside this range:
  `ffe72ce1` fill rect (x,y,w,h,on), `ffe72dab` rect outline, `ffe72e2f` blit bitmap `{w,h,ptr}`, `ffe72f64` draw text
  (font select 0–4, optional LCD char map `ffe1c9fe`), `ffe72235` centre text, `ffe7221b` get bitmap size. `[e1cf]=1` = framebuffer dirty.
- MAIN sends the whole screen *content* (not pixels): `ffe72003` copies the 0xDC-byte block `ae0a` → `afc2` and
  `aee6` → `b09e`, storing the XOR of old/new in change masks `b17a` (for `afc2`) and `b256` (for `b09e`).
  Every element has a `*_dirty` helper that tests `[ad2c]` (full redraw) or its slice of the mask (`b17a+off` ↔ `afc2+off`).
- Dispatcher `ffe720a4` (outside range): `[b09e]`=0xF3 → layout `[afc3]`; 0xF1 → screen `[b09f]`; 0xF0 → splash `[afc3]`.

## Sub-range map
| Range | Screen | Key functions | Data |
|---|---|---|---|
| ffe8101d–ffe8153f | F1/0x22 direct-entry keypad (title FREQUENCY / MEMORY CH ffe8fe8c/96, `ffe80d84`/`ffe80dc1` outside range) | `disp_scr22_draw_keypad`, 6 page renderers | key tables `ffe3952c..ffe3a24c` (40 × 12 B: x,y,icon,alt icon); key flags `b13e[40]`; page `[b0a0]`, variant `[b14c]&7` |
| ffe8158f–ffe82733 | F1/0x23 memory-channel list | `disp_memlist_draw`, `disp_memlist_draw_row` (ch/HOM, MHz.kHz, 8-char tag), popups MR/WRITE/EDIT/GRP ON/DELETE, tag-edit keyboard (`disp_memtag_*`, 11-char field `b118`) | rows `b0ac/b0cf/b0f2/b115` (0x23 stride), cursor `b0ab`, mode `b0a4`, popup cursor `b0a3` |
| ffe82783, ffe827ab | GPIO from link frame bytes 0xBE / 0xC6 | `io_set_backlight_color` (P6 bit2/bit3), `io_set_pc5` (PMG mode running) | 0x8C026, 0x8C02C (board use I) |
| ffe827c4–ffe82da8 | F3/02 list + message bar | `disp_lay02_*` | |
| ffe82de8–ffe8340e | F3/07 header + numbered list | `disp_lay07_*` | |
| ffe83465–ffe83a26 | F3/08 settings list (label 9 + value 12) | `disp_lay08_*` | rows stride 0x16 |
| ffe83a7d–ffe8406f | F3/0x11 list with softkeys CONNECT / DEL ALL·DEL / NEW·STOP (I: Bluetooth device list) | `disp_btlist_*` | softkey cursor `b0a1` |
| ffe840c6–ffe84766 | F3/0x10 20-char text entry keyboard | `disp_lay10_kbd_*` | field `b0b2`, cursor `b0b1`, tables `ffe3b32c..ffe3c04c` |
| ffe847b6–ffe84a29 | F0/00 blank, F0/02 all-on, F0/08 logo, F0/09 logo + 2 lines (opening message) | `disp_scrf0_*`, `disp_logo_*` | logo `ffe39150`, text `afcd`, `afd7` |
| ffe84a44–ffe84f8f | F3/0x0B list with multi-select highlight (flag bit1) | `disp_lay0b_*` | |
| ffe84fe6–ffe855a7 | F3/0x13 settings list (label 12 + value 9) | `disp_lay13_*` | |
| ffe855fe–ffe87c41 | F1/0x26 dual-band operating screen | `disp_opscr_draw`, 11 elements × upper/lower + dirty helpers | band A `afc8/b022...`, band B `afc9/b02e...`; swap `g_opscr_band_swap` (e339) |
| ffe87d0c–ffe87fab | F1/0x27 second operating-screen variant (continues past range end) | `disp_opscr2_*` | swap `e33a` |

Operating-screen element roles beyond the frequency digits (mode icon, meter bar/segments, power icon, channel number,
name text) are INFERRED from layout and value ranges only.

## Settings storage / SD backup
Nothing in this range touches the SD, the file system or settings storage. The range is pure rendering of screen
content that MAIN sends; the SET-menu list layouts (F3/08, F3/0x13) show labels and values only as text MAIN supplies.
SUB holds no settings semantics here. The memory-list screen shows MAIN's record format on screen (ch, freq digits,
8-char tag), not the stored format.
