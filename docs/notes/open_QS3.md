# QS3: naming review of SUB ranges S3 and S4 (LCD screen drawers)

Scope: the 60 rows tagged I in `annotations/sub/sub_rS3.tsv` (38) and `annotations/sub/sub_rS4.tsv` (22). Sources: SUB V01.02 decompiler text and disassembly, the glyph bitmaps rendered from SUB flash, and the MAIN V01.03 code that writes each display byte. The byte table in [`open_OI.md`](open_OI.md) was the lead; the bits used here were read again in the MAIN code.

## 1. Counts

- Start: 60 I (59 functions, 1 global). Promoted to C: 60. Left I: 0.
- Of the 60, 27 were also renamed and 33 kept their name.
- 35 further C rows were renamed: 29 redraw predicates that follow their drawer, 4 string-frequency drawers whose C name was wrong, and 2 drawers of the PMG screen (sqlvol label, frequency). 62 renames in all.

## 2. Findings

- **Status icons, C.** Each icon bit was followed from the MAIN setting to the SUB glyph: V = VOX, M = SUBBAND MUTE, power symbol = APO, telephone = AUTO DIALER, padlock = key lock, bell = BELL RINGER, X = channel skipped in scan.
- **The memory-name and string-frequency drawers had each other's meaning, C.** afe2/b002 hold the memory name (MAIN `disp_put_name` fffab236, shown large when afc8/afc9 bit2 is set). The drawers called `alpha_tag` print the frequency bytes b022/b02e as eight raw glyphs and run only when afc8/afc9 bit0 is set. MAIN V01.03 clears that bit in `disp_freq_digits` (fffab503, fffab553), and none of its stores to 0x36AA6 / 0x36AA7 sets it, so they never draw with this MAIN.
- **Main-band code, C: 1 means band B is main, 2 means band A.** MAIN fffa9e91 sends 1 when 0x3983B bit6 is clear. `disp_build_frame_b` (fffa7dab-7dba) copies bit6 to the "band A selected" flag, so bit6 set means A. SUB agrees: value 1 selects the band B fields (ffe766cc-e4, ffe77122-44). `open_OI.md`, `sub_vSB.md` and `sub_vSB.spec` have it the wrong way round.
- **F1/0x25 is the PMG screen, C.** MAIN fffa946b sends 0x25 while 0x3984D bit1 is set, and `pmg_mode_enter` (fffa6566) sets that bit. The boxes at the bottom are channel level columns with a peak frame, not soft keys.
- **Dead paths with this MAIN, C.** On the PMG screen MAIN sends b0a3 = 0 and b0a5 = 0 (fffa7a71, fffa7a97), so the marker-column glyphs and all three sub-band drawers print nothing.
- **Scope width mode, C.** Bit0 is the narrow span and bit1 a scope over memories (MAIN fffa79fc). SUB draws 47, 23, 23 or 13 bars for 0..3 (ffe78e6e).

## 3. Renames

The "Was" column is the tag of the row before this review.

| Address | Old | New | Was | Evidence |
|---|---|---|---|---|
| ffe73dc7 | `disp_draw_icon_afc5_b3` | `disp_draw_icon_vox` | I | afc5 bit3 = `vox_level` != 0 (MAIN fffa9ee0); boxed V glyph |
| ffe73e19 | `disp_draw_icon_afc4_b5` | `disp_draw_icon_submute` | I | afc4 bit5 = SUBBAND MUTE bits (MAIN fffa9f0f-f47, menu fffb24d2); boxed M glyph |
| ffe73e6b | `disp_draw_icon_afc4_b4` | `disp_draw_icon_apo` | I | afc4 bit4 = `apo_setting` != 0 (MAIN fffa9f4a); power-symbol glyph |
| ffe73ebd | `disp_draw_icon_afc4_b3` | `disp_draw_icon_auto_dialer` | I | afc4 bit3 = AUTO DIALER bit 0x3984B.2 (MAIN fffa9e83, menu fffb22be); telephone glyph |
| ffe74227 | `disp_draw_alpha_tag_a` | `disp_draw_freq_alt_a` | C | b022/b02e with afc8/afc9 bit0 is the string-form frequency, not the memory name; name now matches the S4 and S6 twins |
| ffe74315 | `disp_draw_alpha_tag_b` | `disp_draw_freq_alt_b` | C | b022/b02e with afc8/afc9 bit0 is the string-form frequency, not the memory name; name now matches the S4 and S6 twins |
| ffe74d71 | `disp_draw_icon_afdb_b4_a` | `disp_draw_icon_bell_a` | I | afdb/afdc bit4 = BELL RINGER (MAIN fffab004 / fffab11d); bell glyph |
| ffe74dc3 | `disp_draw_icon_afdb_b4_b` | `disp_draw_icon_bell_b` | I | afdb/afdc bit4 = BELL RINGER (MAIN fffab004 / fffab11d); bell glyph |
| ffe75021 | `disp_draw_text_line_a` | `disp_draw_name_a` | I | afe2/b002 is the memory name (MAIN fffab236) |
| ffe75123 | `disp_draw_text_line_b` | `disp_draw_name_b` | I | afe2/b002 is the memory name (MAIN fffab236) |
| ffe75225 | `disp_draw_status_label_a` | `disp_draw_rx_tag_a` | I | S / S-DX / ASP / AUTO follow the receive front-end state 0x3984A bits 0/7 (MAIN fff9ab64-abb4) |
| ffe752c1 | `disp_draw_status_label_b` | `disp_draw_rx_tag_b` | I | S / S-DX / ASP / AUTO follow the receive front-end state 0x3984A bits 0/7 (MAIN fff9ab64-abb4) |
| ffe75583 | `disp_need_icon_afc5_b3` | `disp_need_icon_vox` | C | afc5 bit3 = `vox_level` != 0 (MAIN fffa9ee0); boxed V glyph |
| ffe755ab | `disp_need_icon_afc4_b5` | `disp_need_icon_submute` | C | afc4 bit5 = SUBBAND MUTE bits (MAIN fffa9f0f-f47, menu fffb24d2); boxed M glyph |
| ffe755d3 | `disp_need_icon_afc4_b4` | `disp_need_icon_apo` | C | afc4 bit4 = `apo_setting` != 0 (MAIN fffa9f4a); power-symbol glyph |
| ffe755fb | `disp_need_icon_afc4_b3` | `disp_need_icon_auto_dialer` | C | afc4 bit3 = AUTO DIALER bit 0x3984B.2 (MAIN fffa9e83, menu fffb22be); telephone glyph |
| ffe75699 | `disp_need_alpha_tag_a` | `disp_need_freq_alt_a` | C | b022/b02e with afc8/afc9 bit0 is the string-form frequency, not the memory name; name now matches the S4 and S6 twins |
| ffe756f4 | `disp_need_alpha_tag_b` | `disp_need_freq_alt_b` | C | b022/b02e with afc8/afc9 bit0 is the string-form frequency, not the memory name; name now matches the S4 and S6 twins |
| ffe75b67 | `disp_need_icon_afdb_b4_a` | `disp_need_icon_bell_a` | C | afdb/afdc bit4 = BELL RINGER (MAIN fffab004 / fffab11d); bell glyph |
| ffe75b8f | `disp_need_icon_afdb_b4_b` | `disp_need_icon_bell_b` | C | afdb/afdc bit4 = BELL RINGER (MAIN fffab004 / fffab11d); bell glyph |
| ffe75c09 | `disp_need_text_line_a` | `disp_need_name_a` | C | afe2/b002 is the memory name (MAIN fffab236) |
| ffe75c79 | `disp_need_text_line_b` | `disp_need_name_b` | C | afe2/b002 is the memory name (MAIN fffab236) |
| ffe75ce9 | `disp_need_status_label_a` | `disp_need_rx_tag_a` | C | S / S-DX / ASP / AUTO follow the receive front-end state 0x3984A bits 0/7 (MAIN fff9ab64-abb4) |
| ffe75d68 | `disp_need_status_label_b` | `disp_need_rx_tag_b` | C | S / S-DX / ASP / AUTO follow the receive front-end state 0x3984A bits 0/7 (MAIN fff9ab64-abb4) |
| ffe7681a | `disp_mono_draw_icon_afc5_b3` | `disp_mono_draw_icon_vox` | I | afc5 bit3 = `vox_level` != 0 (MAIN fffa9ee0); boxed V glyph |
| ffe7686c | `disp_mono_draw_icon_afc4_b4` | `disp_mono_draw_icon_apo` | I | afc4 bit4 = `apo_setting` != 0 (MAIN fffa9f4a); power-symbol glyph |
| ffe768be | `disp_mono_draw_icon_afc4_b3` | `disp_mono_draw_icon_auto_dialer` | I | afc4 bit3 = AUTO DIALER bit 0x3984B.2 (MAIN fffa9e83, menu fffb22be); telephone glyph |
| ffe76e97 | `disp_mono_draw_text_line` | `disp_mono_draw_name` | I | afe2/b002 is the memory name (MAIN fffab236) |
| ffe76f63 | `disp_mono_draw_alpha_tag` | `disp_mono_draw_freq_alt` | C | b022/b02e with afc8/afc9 bit0 is the string-form frequency, not the memory name; name now matches the S4 and S6 twins |
| ffe7702f | `disp_mono_draw_icon_afdb_b4` | `disp_mono_draw_icon_bell` | I | afdb/afdc bit4 = BELL RINGER (MAIN fffab004 / fffab11d); bell glyph |
| ffe77353 | `disp_mono_draw_status_label` | `disp_mono_draw_rx_tag` | I | S / S-DX / ASP / AUTO follow the receive front-end state 0x3984A bits 0/7 (MAIN fff9ab64-abb4) |
| ffe77f12 | `scope_draw_status_label` | `scope_draw_rx_tag` | I | S / S-DX / ASP / AUTO follow the receive front-end state 0x3984A bits 0/7 (MAIN fff9ab64-abb4) |
| ffe78547 | `scope_draw_text_line` | `scope_draw_name` | I | afe2/b002 is the memory name (MAIN fffab236) |
| ffe78603 | `scope_draw_alpha_tag` | `scope_draw_freq_alt` | C | b022/b02e with afc8/afc9 bit0 is the string-form frequency, not the memory name; name now matches the S4 and S6 twins |
| ffe79cba | `disp_screen_fkey_draw` | `disp_s25_draw_screen` | I | F1/0x25 is the PMG screen (MAIN fffa946b); its columns are channel levels, not soft keys |
| ffe79d5d | `disp_fkey_draw_status_label` | `disp_s25_draw_tag_icon` | I | same tag; name now matches its predicate `disp_s25_dirty_tag_icon` |
| ffe79e18 | `disp_fkey_draw_sql_vol_box` | `disp_s25_draw_sqlvol_label` | C | part of the PMG screen; matches `disp_s25_dirty_sqlvol_label` |
| ffe79ea0 | `disp_fkey_draw_freq` | `disp_s25_draw_freq` | C | part of the PMG screen; matches `disp_s25_dirty_freq` |
| ffe777ff | `disp_mono_need_icon_afc5_b3` | `disp_mono_need_icon_vox` | C | afc5 bit3 = `vox_level` != 0 (MAIN fffa9ee0); boxed V glyph |
| ffe77827 | `disp_mono_need_icon_afc4_b4` | `disp_mono_need_icon_apo` | C | afc4 bit4 = `apo_setting` != 0 (MAIN fffa9f4a); power-symbol glyph |
| ffe7784f | `disp_mono_need_icon_afc4_b3` | `disp_mono_need_icon_auto_dialer` | C | afc4 bit3 = AUTO DIALER bit 0x3984B.2 (MAIN fffa9e83, menu fffb22be); telephone glyph |
| ffe779de | `disp_mono_need_text_line` | `disp_mono_need_name` | C | afe2/b002 is the memory name (MAIN fffab236) |
| ffe77a65 | `disp_mono_need_alpha_tag` | `disp_mono_need_freq_alt` | C | b022/b02e with afc8/afc9 bit0 is the string-form frequency, not the memory name; name now matches the S4 and S6 twins |
| ffe77b1e | `disp_mono_need_icon_afdb_b4` | `disp_mono_need_icon_bell` | C | afdb/afdc bit4 = BELL RINGER (MAIN fffab004 / fffab11d); bell glyph |
| ffe77c8e | `disp_mono_need_status_label` | `disp_mono_need_rx_tag` | C | S / S-DX / ASP / AUTO follow the receive front-end state 0x3984A bits 0/7 (MAIN fff9ab64-abb4) |
| ffe7923c | `scope_need_status_label` | `scope_need_rx_tag` | C | S / S-DX / ASP / AUTO follow the receive front-end state 0x3984A bits 0/7 (MAIN fff9ab64-abb4) |
| ffe795d3 | `scope_need_text_line` | `scope_need_name` | C | afe2/b002 is the memory name (MAIN fffab236) |
| ffe796a2 | `scope_need_alpha_tag` | `scope_need_freq_alt` | C | b022/b02e with afc8/afc9 bit0 is the string-form frequency, not the memory name; name now matches the S4 and S6 twins |
| ffe7bdc9 | `disp_s24_draw_icon_afc4b6` | `disp_s24_draw_icon_lock` | I | afc4 bit6 = `key_state` bit7 (MAIN fffa9f00); padlock glyph, not an "A" |
| ffe7c002 | `disp_s24_draw_icon_afc5b3` | `disp_s24_draw_icon_vox` | I | afc5 bit3 = `vox_level` != 0 (MAIN fffa9ee0); boxed V glyph |
| ffe7c054 | `disp_s24_draw_icon_afc4b5` | `disp_s24_draw_icon_submute` | I | afc4 bit5 = SUBBAND MUTE bits (MAIN fffa9f0f-f47, menu fffb24d2); boxed M glyph |
| ffe7c0a6 | `disp_s24_draw_icon_afc4b4` | `disp_s24_draw_icon_apo` | I | afc4 bit4 = `apo_setting` != 0 (MAIN fffa9f4a); power-symbol glyph |
| ffe7c0f8 | `disp_s24_draw_icon_afc4b3` | `disp_s24_draw_icon_auto_dialer` | I | afc4 bit3 = AUTO DIALER bit 0x3984B.2 (MAIN fffa9e83, menu fffb22be); telephone glyph |
| ffe7c8be | `disp_s24_draw_icon_afdb_b4` | `disp_s24_draw_icon_bell` | I | afdb/afdc bit4 = BELL RINGER (MAIN fffab004 / fffab11d); bell glyph |
| ffe7c930 | `disp_s24_draw_icon_afdb_b5` | `disp_s24_draw_icon_x` | I | afdb/afdc bit5 = scan skip (MAIN fffaa6fc); X glyph; name now matches the S3 and S6 twins |
| ffe7d004 | `disp_s24_dirty_icon_afc4b6` | `disp_s24_dirty_icon_lock` | C | afc4 bit6 = `key_state` bit7 (MAIN fffa9f00); padlock glyph, not an "A" |
| ffe7d228 | `disp_s24_dirty_icon_afc5b3` | `disp_s24_dirty_icon_vox` | C | afc5 bit3 = `vox_level` != 0 (MAIN fffa9ee0); boxed V glyph |
| ffe7d250 | `disp_s24_dirty_icon_afc4b5` | `disp_s24_dirty_icon_submute` | C | afc4 bit5 = SUBBAND MUTE bits (MAIN fffa9f0f-f47, menu fffb24d2); boxed M glyph |
| ffe7d278 | `disp_s24_dirty_icon_afc4b4` | `disp_s24_dirty_icon_apo` | C | afc4 bit4 = `apo_setting` != 0 (MAIN fffa9f4a); power-symbol glyph |
| ffe7d2a0 | `disp_s24_dirty_icon_afc4b3` | `disp_s24_dirty_icon_auto_dialer` | C | afc4 bit3 = AUTO DIALER bit 0x3984B.2 (MAIN fffa9e83, menu fffb22be); telephone glyph |
| ffe7d5b7 | `disp_s24_dirty_icon_afdb_b4` | `disp_s24_dirty_icon_bell` | C | afdb/afdc bit4 = BELL RINGER (MAIN fffab004 / fffab11d); bell glyph |
| ffe7d5fb | `disp_s24_dirty_icon_afdb_b5` | `disp_s24_dirty_icon_x` | C | afdb/afdc bit5 = scan skip (MAIN fffaa6fc); X glyph; name now matches the S3 and S6 twins |

## 4. Corrections without a rename

- `disp_s24_draw_icon_sd` and `disp_s24_draw_bt_icon`: names were right; the MAIN source of each bit is now in the comment.
- `disp_draw_level_column`: the fifth argument is two separate stack bytes, the selected column (b0a2) and a marker column (b0a3). See ffe7ace4-ace8. The prototype stays empty because the callers write only those two bytes of the slot.
- `disp_draw_icon_x_*`: "skip/mute-type marker" is now scan skip only.

## 5. Rows left I

None. One meaning stays open inside C rows: the receive-tag drawers are C for what they draw and for the MAIN state behind it, but nothing in either image says what ASP and AUTO stand for.

## 6. Proposed edits elsewhere

Format for table rows: `file | address | column | old | new`; comment edits replace only the quoted part.

- `annotations/sub/sub_vSD.tsv | ffe39024 | comment | 7x7 X-shaped status icon, afdb/afdc bit5; disp_draw_icon_x_a/b, mono, s24 (afdb_b5), s2a | 7x7 X icon = channel skipped in scan, afdb/afdc bit5; disp_draw_icon_x_a/b, mono, s24, s2a`
- `annotations/sub/sub_vSD.tsv | ffe39030 | comment | 7x7 boxed status icon, afc4 bit4; disp_draw_icon_afc4_b4 and mono/s24/s2a twins | 7x7 boxed power-symbol icon = APO on, afc4 bit4; disp_draw_icon_apo and mono/s24/s2a twins`
- `annotations/sub/sub_vSD.tsv | ffe39048 | comment | 7x7 boxed 'V' icon, afc5 bit3; disp_draw_icon_afc5_b3 and twins | 7x7 boxed 'V' icon = VOX on, afc5 bit3; disp_draw_icon_vox and twins`
- `annotations/sub/sub_vSD.tsv | ffe39054 | comment | 7x7 status icon, afc4 bit3; disp_draw_icon_afc4_b3 and twins | 7x7 telephone icon = AUTO DIALER on, afc4 bit3; disp_draw_icon_auto_dialer and twins`
- `annotations/sub/sub_vSD.tsv | ffe3906c | comment | disp_draw_icon_afdb_b4_a/b and twins | disp_draw_icon_bell_a/b and twins`
- `annotations/sub/sub_vSD.tsv | ffe39090 | comment | s24 (afc5b6), s2a | s24, s2a`
- `annotations/sub/sub_vSD.tsv | ffe3912c | comment | s24 (afc4b6), s2a | s24, s2a`
- `annotations/sub/sub_vSD.tsv | ffe3d318 | comment | 7x7 boxed 'M' icon, afc4 bit5; disp_draw_icon_afc4_b5, s24, s2a | 7x7 boxed 'M' icon = SUBBAND MUTE, afc4 bit5; disp_draw_icon_submute, s24, s2a`
- `annotations/sub/sub_vSD.tsv | ffe3d21c | comment | disp_draw_status_label_a/b, fkey, mono, opscr power icon | disp_draw_rx_tag_a/b, s25, mono, scope, opscr`
- `annotations/sub/sub_vSD.tsv | ffe3d228 | comment | disp_draw_status_label_* | disp_draw_rx_tag_*`
- `annotations/sub/sub_vSD.tsv | ffe3d234 | comment | disp_draw_status_label_* | disp_draw_rx_tag_*`
- `annotations/sub/sub_vSD.tsv | ffe3d258 | comment | disp_draw_status_label_* | disp_draw_rx_tag_*`
- `annotations/sub/sub_vSD.tsv | ffe3d21c | confidence | I | C` (rendered from flash: the letters S-DX are plain)
- `annotations/sub/sub_vSC.tsv | 5a4cc | comment | disp_fkey_draw_freq | disp_s25_draw_freq`
- `annotations/sub/sub_vSC.tsv | 5a4f4 | comment | disp_fkey_draw_freq | disp_s25_draw_freq`
- `annotations/sub/sub_vSB.spec` SB_ICO2_MAIN_BAND_MASK: old `1 = band A is main, 2 = band B (SUB: (x&3)==1 picks band data in mono/op screens, 0xE335/0xE337/0xE338/0xE339)`; new `1 = band B is main, 2 = band A is main (MAIN 0x3983B bit6 clear / set, fffa9e91); SUB: (x&3)==1 picks band B data (0xE335..0xE339)`
- `annotations/sub/sub_vSB.spec`: old `SB_ICO1_AUTO_DIALER      0x08 I`; new `SB_ICO1_AUTO_DIALER      0x08 C`
- `annotations/sub/sub_vSB.spec`: old `SB_ICO1_SUBBAND_MUTE     0x20 I`; new `SB_ICO1_SUBBAND_MUTE     0x20 C`
- `annotations/sub/sub_vSB.spec`: old `SB_ICO1_KEY_LOCK         0x40 I`; new `SB_ICO1_KEY_LOCK         0x40 C`
- `annotations/sub/sub_vSB.spec`: old `SB_CHM_ALT_FREQ          0x01 I`; new `SB_CHM_ALT_FREQ          0x01 C`
- `annotations/sub/sub_vSB.spec`: old `SB_MTR_RX_TAG_MASK       0x60 I`; new `SB_MTR_RX_TAG_MASK       0x60 C`
- `docs/notes/open_OI.md` table row +03 bits 1..0: old `main band: 1 = A, 2 = B`; new `main band: 1 = B, 2 = A`
- `docs/notes/sub_vSB.md`: old `bits0-1 main band (1 A, 2 B;`; new `bits0-1 main band (1 B, 2 A;` (the same text is quoted in `docs/notes/open_OB.md`, a record of past edits, which can stay)
- `docs/notes/sub_rS3.md`: old `| ffe79cba–ffe79fff | Screen b09f=0x25: band header plus 1..5 soft-key boxes (continues into S4 at ffe7a0b0..ffe7aefc) | disp_screen_fkey_draw |`; new `| ffe79cba–ffe79fff | Screen b09f=0x25, PMG: band header plus 1..5 channel level columns (continues into S4 at ffe7a0b0..ffe7aefc) | disp_s25_draw_screen |`
- `docs/notes/sub_rS3.md`: old `afc8/afc9: b0 show memory name instead of frequency, b1/b2 font/compact layout`; new `afc8/afc9: b0 frequency as an 8-glyph string (never sent by MAIN V01.03), b1 compact digits, b2 show memory name instead of frequency`
- `docs/notes/sub_rS3.md`: old `b022/b02e: frequency digits or 8-char name;`; new `b022/b02e: frequency digits;`
- `docs/notes/sub_rS3.md`: old `afe2/b002 8-char text line.`; new `afe2/b002 8-char memory name.`
- `docs/open-questions.md`: `disp_s24_draw_icon_afc4b6` is quoted as the example of an opaque name and is now `disp_s24_draw_icon_lock`. Use another example or say that none is left.
- `docs/writeup/00-overview.md`: `disp_s24_draw_icon_afc4b6` is quoted as the example of an opaque name and is now `disp_s24_draw_icon_lock`. Use another example or say that none is left.
- `agents/range-brief-sub.md`: `disp_s24_draw_icon_afc4b6` is quoted as the example of an opaque name and is now `disp_s24_draw_icon_lock`. Use another example or say that none is left.

## 7. New open questions

- What do the receive tags ASP and AUTO do, beyond PORTA bit2, the DAC channel 4 value, and the squelch and meter tables (MAIN fff9ab22 onwards)? The manual or a measurement would settle it.
- `MEML_ATT_B` (0x3984A bit0) is described as the band B partner of `AUDIO_ATT_A`. Here it behaves as one front-end state shown on both bands (MAIN fffaa044-0096), so the name deserves a second look.
