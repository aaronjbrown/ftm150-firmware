# Open items, job QS5: `I` rows of SUB ranges S5 and S6

*Source: docs/open-questions.md §19. Inputs: `work/bundle/sub` and `work/bundle/main` (disassembly first, decompiler second), bitmaps and key tables rendered from the SUB ROM image. The byte table in [`open_OI.md`](open_OI.md) was the lead; the MAIN writers used here were read again. All addresses are SUB unless marked MAIN.*

## Counts

| Table | `I` rows at start | Promoted to C | Left at I | `I` rows renamed | C rows renamed |
|---|---|---|---|---|---|
| `annotations/sub/sub_rS5.tsv` | 41 | 41 | 0 | 16 | 12 |
| `annotations/sub/sub_rS6.tsv` | 36 | 35 | 1 | 9 | 8 |
| **Total** | **77** | **76** | **1** | **25** | **20** |

The renamed C rows are the redraw predicates of renamed drawers. `C` covers what the function draws or does, its callers and the MAIN state behind it. Where a comment also gives a meaning that is only reasoned, the comment says so.

## 1. Findings

- **C** The page-1 names of the memory-tag keyboard were rotated: `page1` was the variant with a FREQUENCY key, `page1_v1` the one with a MEM CH key, and `page1_v2` the plain default page. MAIN fffa9a12 selects the two variants only during direct entry, so only screen F1/0x22 uses them.
- **C** Six element names of screen F1/0x26 were wrong. "Status", "meter bar", "level bar" and "power" are the FM/AM box, the squelch bar, the volume bar and the receive tag.
- **C** MAIN V01.03 never requests screens F1/0x26 and F1/0x27. `disp_build_frame_header` (MAIN fffa93d0) writes only 0x20 (page F3), 0x21..0x25, 0x28..0x2A and 0x60 to frame B +1. All `disp_opscr_*` and `disp_s27_*` drawers are therefore unused with this MAIN.
- **C** The string-form frequency drawers (`disp_opscr_*_freq_text`, `disp_s27_*_freq_alt`) need afc8/afc9 bit0, which MAIN fffab4ea always clears.
- **C** `rt_dadd` is a subtraction. The add core starts at ffe8eeae and nothing calls it directly.
- **C** Screen F3/0x11 serves two menus: the Bluetooth device list (MAIN fffb9bde) and the backup file list (MAIN fffb987b), which turns the soft keys off.

## 2. Renames

The "Was" column is the tag before this review.

| Address | Old | New | Was | Evidence |
|---|---|---|---|---|
| ffe82263 | `disp_memtag_kbd_page1` | `disp_memtag_kbd_page1_freq_key` | I | ffe82202 calls it for [b14c]&7 == 1; table ffe3a60c has a FREQUENCY key |
| ffe82317 | `disp_memtag_kbd_page1_v1` | `disp_memtag_kbd_page1_memch_key` | I | ffe82202 calls it for [b14c]&7 == 2; table ffe3a7ec has a MEM CH key |
| ffe823cb | `disp_memtag_kbd_page1_v2` | `disp_memtag_kbd_page1_default` | I | ffe82202 calls it in every other case; table ffe3a42c is the plain page |
| ffe82783 | `io_set_p6_sel` | `io_set_backlight_color` | I | link byte 0xBE is MAIN `backlight_color` != 0 (fffa6a53) |
| ffe85f61 | `disp_opscr_upper_status_icon` | `disp_opscr_upper_mod_icon` | I | afca/afcb & 7 selects the FM (ffe3d1ec) or AM (ffe3d1f8) bitmap; not busy or TX |
| ffe85feb | `disp_opscr_lower_status_icon` | `disp_opscr_lower_mod_icon` | I | afca/afcb & 7 selects the FM (ffe3d1ec) or AM (ffe3d1f8) bitmap; not busy or TX |
| ffe87084 | `disp_opscr_upper_status_icon_dirty` | `disp_opscr_upper_mod_icon_dirty` | C | afca/afcb & 7 selects the FM (ffe3d1ec) or AM (ffe3d1f8) bitmap; not busy or TX |
| ffe870e2 | `disp_opscr_lower_status_icon_dirty` | `disp_opscr_lower_mod_icon_dirty` | C | afca/afcb & 7 selects the FM (ffe3d1ec) or AM (ffe3d1f8) bitmap; not busy or TX |
| ffe86075 | `disp_opscr_upper_meter_bar` | `disp_opscr_upper_sql_bar` | I | value afcf/afd0 is MAIN `sql_level`*2 (fffa9fb7), drawn only with the SQL label; not S/PO |
| ffe8610b | `disp_opscr_lower_meter_bar` | `disp_opscr_lower_sql_bar` | I | value afcf/afd0 is MAIN `sql_level`*2 (fffa9fb7), drawn only with the SQL label; not S/PO |
| ffe87140 | `disp_opscr_upper_meter_bar_dirty` | `disp_opscr_upper_sql_bar_dirty` | C | value afcf/afd0 is MAIN `sql_level`*2 (fffa9fb7), drawn only with the SQL label; not S/PO |
| ffe871e7 | `disp_opscr_lower_meter_bar_dirty` | `disp_opscr_lower_sql_bar_dirty` | C | value afcf/afd0 is MAIN `sql_level`*2 (fffa9fb7), drawn only with the SQL label; not S/PO |
| ffe861a2 | `disp_opscr_upper_meter_segments` | `disp_opscr_upper_smeter` | I | afd1/afd2 0..10 is MAIN `smeter_shown` (fffa7170), thresholds 1..10 at ffe3d510 |
| ffe863ca | `disp_opscr_lower_meter_segments` | `disp_opscr_lower_smeter` | I | afd1/afd2 0..10 is MAIN `smeter_shown` (fffa7170), thresholds 1..10 at ffe3d510 |
| ffe8728e | `disp_opscr_upper_meter_segments_dirty` | `disp_opscr_upper_smeter_dirty` | C | afd1/afd2 0..10 is MAIN `smeter_shown` (fffa7170), thresholds 1..10 at ffe3d510 |
| ffe87371 | `disp_opscr_lower_meter_segments_dirty` | `disp_opscr_lower_smeter_dirty` | C | afd1/afd2 0..10 is MAIN `smeter_shown` (fffa7170), thresholds 1..10 at ffe3d510 |
| ffe865f2 | `disp_opscr_upper_level_bar` | `disp_opscr_upper_vol_bar` | I | afd3/afd4 is MAIN `vol_a`/`vol_b` << 2 (fffa7170) |
| ffe866d3 | `disp_opscr_lower_level_bar` | `disp_opscr_lower_vol_bar` | I | afd3/afd4 is MAIN `vol_a`/`vol_b` << 2 (fffa7170) |
| ffe87454 | `disp_opscr_upper_level_bar_dirty` | `disp_opscr_upper_vol_bar_dirty` | C | afd3/afd4 is MAIN `vol_a`/`vol_b` << 2 (fffa7170) |
| ffe87566 | `disp_opscr_lower_level_bar_dirty` | `disp_opscr_lower_vol_bar_dirty` | C | afd3/afd4 is MAIN `vol_a`/`vol_b` << 2 (fffa7170) |
| ffe869ec | `disp_opscr_upper_power_icon` | `disp_opscr_upper_rx_tag` | I | afcc/afcd & 0x60 selects S / S-DX / ASP / AUTO; not TX power |
| ffe86aa7 | `disp_opscr_lower_power_icon` | `disp_opscr_lower_rx_tag` | I | afcc/afcd & 0x60 selects S / S-DX / ASP / AUTO; not TX power |
| ffe8796e | `disp_opscr_upper_power_icon_dirty` | `disp_opscr_upper_rx_tag_dirty` | C | afcc/afcd & 0x60 selects S / S-DX / ASP / AUTO; not TX power |
| ffe87a72 | `disp_opscr_lower_power_icon_dirty` | `disp_opscr_lower_rx_tag_dirty` | C | afcc/afcd & 0x60 selects S / S-DX / ASP / AUTO; not TX power |
| ffe86b62 | `disp_opscr_upper_flag_icon` | `disp_opscr_upper_volsql_icon` | I | afcc/afcd bit0 draws SQL, bit1 draws VOL |
| ffe86bea | `disp_opscr_lower_flag_icon` | `disp_opscr_lower_volsql_icon` | I | afcc/afcd bit0 draws SQL, bit1 draws VOL |
| ffe87b76 | `disp_opscr_upper_flag_icon_dirty` | `disp_opscr_upper_volsql_icon_dirty` | C | afcc/afcd bit0 draws SQL, bit1 draws VOL |
| ffe87c41 | `disp_opscr_lower_flag_icon_dirty` | `disp_opscr_lower_volsql_icon_dirty` | C | afcc/afcd bit0 draws SQL, bit1 draws VOL |
| ffe890fa | `disp_s27_top_rxmode_icon` | `disp_s27_top_rx_tag` | I | afcc/afcd & 0x60 selects S / S-DX / ASP / AUTO; the RX MODE menu item is AUTO/FM/AM, a different setting |
| ffe891b5 | `disp_s27_bot_rxmode_icon` | `disp_s27_bot_rx_tag` | I | afcc/afcd & 0x60 selects S / S-DX / ASP / AUTO; the RX MODE menu item is AUTO/FM/AM, a different setting |
| ffe8a07c | `disp_s27_top_rxmode_icon_dirty` | `disp_s27_top_rx_tag_dirty` | C | afcc/afcd & 0x60 selects S / S-DX / ASP / AUTO; the RX MODE menu item is AUTO/FM/AM, a different setting |
| ffe8a180 | `disp_s27_bot_rxmode_icon_dirty` | `disp_s27_bot_rx_tag_dirty` | C | afcc/afcd & 0x60 selects S / S-DX / ASP / AUTO; the RX MODE menu item is AUTO/FM/AM, a different setting |
| ffe8ad2d | `disp_s2a_draw_icon_afc5_b3` | `disp_s2a_draw_icon_vox` | I | afc5 bit3 = `vox_level` != 0 (MAIN fffa9e83), boxed V |
| ffe8ad7f | `disp_s2a_draw_icon_afc4_b5` | `disp_s2a_draw_icon_submute` | I | afc4 bit5 = SUBBAND MUTE with SUB BAND off (MAIN fffa9e83), boxed M |
| ffe8add1 | `disp_s2a_draw_icon_afc4_b4` | `disp_s2a_draw_icon_apo` | I | afc4 bit4 = `apo_setting` != 0 (MAIN fffa9e83), power symbol |
| ffe8ae23 | `disp_s2a_draw_icon_afc4_b3` | `disp_s2a_draw_icon_dialer` | I | afc4 bit3 = AUTO DIALER, 0x3984B bit2 (MAIN fffa9e83), telephone |
| ffe8be5a | `disp_s2a_draw_icon_afdb_b4_a` | `disp_s2a_draw_icon_bell_a` | I | afdb bit4 = BELL RINGER armed (MAIN fffab004), bell |
| ffe8beac | `disp_s2a_draw_icon_afdb_b4_b` | `disp_s2a_draw_icon_bell_b` | I | afdc bit4 = BELL RINGER armed (MAIN fffab11d), bell |
| ffe8c456 | `disp_s2a_dirty_icon_afc5_b3` | `disp_s2a_dirty_icon_vox` | C | afc5 bit3 = `vox_level` != 0 (MAIN fffa9e83), boxed V |
| ffe8c47e | `disp_s2a_dirty_icon_afc4_b5` | `disp_s2a_dirty_icon_submute` | C | afc4 bit5 = SUBBAND MUTE with SUB BAND off (MAIN fffa9e83), boxed M |
| ffe8c4a6 | `disp_s2a_dirty_icon_afc4_b4` | `disp_s2a_dirty_icon_apo` | C | afc4 bit4 = `apo_setting` != 0 (MAIN fffa9e83), power symbol |
| ffe8c4ce | `disp_s2a_dirty_icon_afc4_b3` | `disp_s2a_dirty_icon_dialer` | C | afc4 bit3 = AUTO DIALER, 0x3984B bit2 (MAIN fffa9e83), telephone |
| ffe8cbba | `disp_s2a_dirty_icon_afdb_b4_a` | `disp_s2a_dirty_icon_bell_a` | C | afdb bit4 = BELL RINGER armed (MAIN fffab004), bell |
| ffe8cbe2 | `disp_s2a_dirty_icon_afdb_b4_b` | `disp_s2a_dirty_icon_bell_b` | C | afdc bit4 = BELL RINGER armed (MAIN fffab11d), bell |
| ffe8eeab | `rt_dadd` | `rt_dsub` | I | first instruction `BNOT #0x1f,R4` flips the sign of the second operand; both callers use x - (double)(int)x |

## 3. Corrections without a rename

- `rt_sbrk_grow` ffe8e734: returns the old break pointer or 0, not the size. The type is now `void *rt_sbrk_grow(int size)`.
- `rt_wcrtomb` ffe8eb22: returns the byte count or -1, which `rt_putwstr` tests at ffe8e59c. The type is now `int rt_wcrtomb(byte *dst, uint wc, void *state)`.
- `disp_s2a_draw_ch_number_a/_b`: the text starts at x = 1 and 0x62; x = 0 and 0x61 are the start of the cleared area.
- `disp_opscr_*_mode_icon`: shows the channel mode (VFO, HOME, WX CH, memory group), not a tone setting.
- The comments of the renamed redraw predicates name the new elements.

## 4. Row left I

- `g_errno` 5a238: the only access is the store of 0x58 in `rt_wctomb` (ffe8eb16). There is no reader and no second writer. A second error writer, or the library header giving EILSEQ = 0x58, would settle it.

## 5. Proposed edits elsewhere

Format for table rows: `file | address | column | old | new`. Comment edits replace only the quoted part. `open_QS3.md` §6 already lists the icon and receive-tag comments in `sub_vSD.tsv` and the `sub_vSB.spec` confidence changes; my evidence agrees with those for AUTO_DIALER, SUBBAND_MUTE, KEY_LOCK and RX_TAG.

- `annotations/sub/sub_vSD.tsv | ffe3a42c | name | g_kbd_memtag_p1_v2_keys | g_kbd_memtag_p1_default_keys`
- `annotations/sub/sub_vSD.tsv | ffe3a42c | comment | disp_memtag_kbd_page1_v2 | disp_memtag_kbd_page1_default`
- `annotations/sub/sub_vSD.tsv | ffe3a60c | name | g_kbd_memtag_p1_keys | g_kbd_memtag_p1_freq_keys`
- `annotations/sub/sub_vSD.tsv | ffe3a60c | comment | disp_memtag_kbd_page1 | disp_memtag_kbd_page1_freq_key`
- `annotations/sub/sub_vSD.tsv | ffe3a7ec | name | g_kbd_memtag_p1_v1_keys | g_kbd_memtag_p1_memch_keys`
- `annotations/sub/sub_vSD.tsv | ffe3a7ec | comment | disp_memtag_kbd_page1_v1 | disp_memtag_kbd_page1_memch_key`
- `annotations/sub/sub_vSD.tsv | ffe3d1ec | comment | disp_opscr_*_status_icon | disp_opscr_*_mod_icon`
- `annotations/sub/sub_vSD.tsv | ffe3d240 | comment | opscr flag icon | disp_opscr_*_volsql_icon`
- `annotations/sub/sub_vSD.tsv | ffe3d24c | comment | opscr flag icon | disp_opscr_*_volsql_icon`
- `annotations/sub/sub_vSD.tsv | ffe3d510 | comment | disp_opscr_upper/lower_meter_segments | disp_opscr_upper/lower_smeter`
- `annotations/sub/sub_vSE.tsv | ffe2d184 | name | g_disp_opscr_meter_bar_width_tbl | g_disp_opscr_sql_bar_width_tbl`
- `annotations/sub/sub_vSE.tsv | ffe2d184 | comment | disp_opscr_upper/lower_meter_bar | disp_opscr_upper/lower_sql_bar`
- `annotations/sub/sub_vSC.tsv | 5bb74 | comment | internal mbstate passed by rt_wcrtomb to rt_wctomb | 16-pointer state table passed by rt_wcrtomb to rt_wctomb; first pointer 0 selects UTF-8 (the mbstate is the caller's third argument)`
- `annotations/sub/sub_vSC.tsv | 5bc0c | comment | work area passed by rt_wcrtomb to rt_wctomb when dst != NULL and g_rt_wcrtomb_hook2 is set | second 16-pointer state table, passed on the stack by rt_wcrtomb to rt_wctomb`
- `annotations/sub/sub_vSB.spec` line 105: old `(io_set_p6_sel)`; new `(io_set_backlight_color)`
- `annotations/sub/sub_vSB.spec` SB_ICO1_APO: old `blink copy when g_apo_timer > 0xB3`; new `steady while g_apo_timer > 0xB3, then blinks`
- `docs/notes/open_OI.md` lines 125 and 438: old `io_set_p6_sel`; new `io_set_backlight_color`
- `docs/notes/sub_rS5.md`: old `` `io_set_p6_sel` (P6 bit2/bit3), `io_set_pc5` | 0x8C026, 0x8C02C (meaning I) ``; new `` `io_set_backlight_color` (P6 bit2/bit3), `io_set_pc5` (PMG mode running) | 0x8C026, 0x8C02C (board use I) ``
- `docs/notes/sub_rS5.md`, last paragraph: the element roles it calls INFERRED are now settled; point to this file.
- `docs/notes/sub_rS6.md`: old `rxmode_icon`; new `rx_tag`
- `docs/notes/sub_rS6.md`: old `` `rt_ddiv`/`rt_dadd` ``; new `` `rt_ddiv`/`rt_dsub` ``
- `docs/notes/equivalence.md` quotes `rt_dadd` as a past result and can stay.
- `docs/open-questions.md` §19: the SUB counts of `I` rows drop by 76.

## 6. New open questions

- What do SUB pins PC5 (set while PMG runs) and P62/P63 (backlight colour) drive? Needs the board.
- What do the receive tags S-DX, ASP and AUTO stand for? Same question as in `open_QS3.md` §7.
