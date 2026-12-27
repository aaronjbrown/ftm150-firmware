# SUB range S3 (`ffe73000`–`ffe7a000`): LCD screen renderers

*Source: SUB range S3, `ffe73000`–`ffe79fff`. Dated 2026-11-15. Cleaned copy of the workspace findings file.*

All 163 `FUN_` entries named in `annotations/sub/sub_rS3.tsv` (125 C, 38 I), plus 12 RAM globals.
The whole range is **display rendering**: SUB draws the 192x54 LCD from a display-state image that MAIN sends.

## Display pipeline (context, partly outside the range)
- `ffe72003` (outside the range) copies the 0x1b8-byte display image `0xae0a..` (received from MAIN) into a shadow copy at `0xafc2..`
  and writes the XOR change map to `0xb17a..` (byte i of `b17a` = changed bits of `afc2+i`). `ffe71f4d` (display task)
  sets `g_disp_full_redraw` (0xad2c) when a bulk change happens, calls the screen dispatcher `ffe720a4` (screen id
  `b09e`/`b09f`/`afc3`), then `ui_popup_draw`, `disp_lcd_refresh_if_dirty` and `disp_update_contrast`.
- Framebuffer `0xb40e` is 1 byte per pixel, 192x54. Primitives outside the range: `ffe72ce1` fill_rect(x,y,w,h,on),
  `ffe72e2f` blit(x,y,bitmap*,normal), `ffe72dab` frame_rect, `ffe72f64` draw_string(x,y,font,map,str,len,gap,normal),
  `ffe7221b` get bitmap w/h. A bitmap is `{u16 w, u16 h, u8 *pix}` in ROM (`ffe38xxx`/`ffe39xxx`/`ffe3dxxx`).
- `disp_lcd_pack_pages` packs page buffer `0xdc8e` into 1bpp rows `0x68520` and then into `0x68010` with 32-bit word byte reversal.
- `sys_tick_isr` (INTB vector 136, set up by `disp_irq136_init`, requested by software through IR136) runs link poll `ffe402f8` and the display task.

## Sub-range map
| Range | Subsystem | Key functions |
|---|---|---|
| ffe73066–ffe7347a | LCD flush, LCD contrast, tick timer | disp_lcd_refresh_if_dirty, disp_lcd_pack_pages, disp_irq136_init/isr |
| ffe734b1–ffe75e4a | Main dual-band screen (b09f=0x60): ~37 element drawers in A/B pairs, each with a `*_need_*` redraw predicate | disp_screen_main_draw, disp_draw_freq_a/b, disp_draw_mode_tag_a/b, tone_draw_sql_type_a/b, meter_draw_smeter_a/b |
| ffe75ead–ffe7668d | Popup overlay: message boxes and OK/CANCEL dialogs | ui_popup_draw, ui_popup_draw_confirm_msg2 |
| ffe7668e–ffe77e8d | Single-band large screen (b09f=0x28), band by `g_mono_band_sel` | disp_screen_mono_draw, disp_mono_* |
| ffe77e8e–ffe79cb9 | Band scope (b09f=0x20/0x21): header plus bar graph (13/23/47 bars), step label, markers | scope_screen_draw, scope_draw_bars |
| ffe79cba–ffe79fff | Screen b09f=0x25, PMG: band header plus 1..5 channel level columns (continues into S4 at ffe7a0b0..ffe7aefc) | disp_s25_draw_screen |

## Display-state bytes, as decoded (shadow at afc2; band A / band B)
- afc4: b6 key lock, b5/b4/b3 icons (bitmaps ffe3d318 'M', ffe39030, ffe39054). afc5: b6 SD card, b5 Bluetooth,
  b3 'V' icon, b0-1 selected band (1 = B).
- afc8/afc9: b0 frequency as an 8-glyph string (never sent by MAIN V01.03), b1 compact digits, b2 show memory name instead of frequency, b3-6 mode (0x08 VFO, 0x10 WX CH, 0x20 HOME,
  0x40 memory; memory group in afce/afe1: M-ALL, M-AIR, M-VHF, M-UHF, OTHER, PMS, M-GRP).
- afca/afcb: b0-2 modulation (1 FM, 2 AM), b5-6 shift (-, +, split). afcc/afcd: b0 SQL box, b1 VOL box, b2-3 meter style,
  b5-6 31x11 status label. afcf/afd0 squelch level (0..32), afd1/afd2 S-meter (0..10), afd3/afd4 volume (0..127),
  afd5/afd8 channel number (3 chars), afdb/afdc b4/b5 icons, afdd/afdf tone/squelch type (1..10: TN, TSQ, RTN, DCS, PR, PAG, ...).
- b022/b02e: frequency digits; b028-9/b034-5 sub-kHz digits; afe2/b002 8-char memory name.
- Scope: b0a2 cursor, b0a3 centre marker, b0a4 step label (1..10), b0ad/b0b9/b0be bar heights, b0e3 width mode.
- Popup: b05d type, b05e OK/CANCEL selection, b05f/b060 lengths, b061/b070 text lines.

## Settings storage / SD backup
Nothing in this range stores settings or touches the SD card. Relevant points:
- The SD icon is afc5 bit6 of the MAIN-supplied display image. MAIN sets it from g_link_state, which follows the SUB SD state (card mounted and $index.dat ready); it blinks while $Index is read or after an aborted job (open_OB.md item 3).
- SD backup/restore confirmations most likely appear through the generic popup (`ui_popup_draw_confirm_msg1/2`: OK/CANCEL
  with text in b061/b070, selection in b05e). Those bytes sit in the afc2 shadow of the MAIN display image (copied from ae0a+0x9b..), so the
  dialog text and the selection are owned by MAIN and SUB only renders them. This is inferred and not traced to the backup code.
