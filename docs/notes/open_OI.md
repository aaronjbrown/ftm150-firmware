# Open item OI: byte layout of the MAIN -> SUB status frames A and B (open-questions.md #12)

*Static analysis of MAIN V01.03 (EXP) and SUB V01.02. Addresses are run-time addresses. C = shown by code or data, I = reasoned. All offsets are hexadecimal frame offsets; bit 0 is the LSB.*

No new annotation rows: every address used here already has a name. All corrections to existing rows are under "Proposed edits".

## 1. Verdict

**Resolved, C** for the layout, buffer selection, SUB addresses and almost every field. Every byte 0x00..0xDB of both frames is accounted for below, including the ones nothing writes or reads. The residual I items are listed in "What is still unknown".

The question's premise needs correcting: `fffa7170` and `fffa79fc` are not the builders. They only refresh a few fast-changing bytes just before a frame is sent. The builders are `disp_build_frame_a` (MAIN fffa9fb7), `disp_build_frame_b` (MAIN fffa7d91) and `disp_build_popup_text` (MAIN fffa77cc). `link_send_frame` (MAIN fffa6a53) adds the frame A trailer.

Main disagreements with the existing names:

- **+0xC5 is LCD CONTRAST, not backlight.** MAIN copies `lcd_contrast` (0x3980D); SUB uses it as the data byte of LCD command 0x81. The LCD DIMMER level is +0xBF (SUB DAC DA1) and BACKLIGHT COLOR is +0xBE (SUB P62/P63).
- **+0x19/+0x1A bit 4 is the BELL RINGER icon**, not a DCS hint.
- **SUB 0xB0B8/0xB0B9/0xB0BA** are message-bar attribute / text length / text start when the F3 value line is drawn, not flags / text / icon.

## 2. How frames are built, chosen and stored

### 2.1 Source buffers

| Buffer | MAIN address | Length | Role |
|---|---|---|---|
| A | 0x36AA0 | 0xC8 | frame A, steady phase |
| B | 0x36B68 | 0xDC | frame B, steady phase |
| A2 | 0x36C44 | 0xC8 | frame A, blink phase |
| B2 | 0x36D0C | 0xDC | frame B, blink phase |
| data | 0x36DE8 | 0xDC | SD data frame (not a status frame) |

- **C** A is only 0xC8 bytes long, because B starts at 0x36AA0 + 0xC8. The second copy is always at +0x1A4. An element blinks when the two copies differ.
- **C** `link_tick` (MAIN fffa68ca) rebuilds all four buffers when `g_sys_flags` 0x393CC bit 4 (0x10, `SYS_REDRAW`) is set, then sets 0x397A9 bit 7 (0x80, link TX due).
- **C** While the PTT is swapped (`KEYST_PTT_SWAPPED`), `link_tick` inverts the main-band bit for the duration of the build, so the frame shows the other band as main.

### 2.2 Alternation (checked in the disassembly of MAIN fffa693d and fff90f8f)

- **C** `isr_tpu2_tgi2a` (MAIN fff90f8f) divides by 5 (0x38776) to set 0x3979E bit 0 (data frame due). Every fifth of those (0x38775) sets 0x3979C bit 5 (0x20, status frame due), toggles 0x3979C bit 6 (0x40) and clears 0x3979E bit 0.
- **C** `link_schedule_tx` (MAIN fffa693d) runs only while SCI6 is idle (SSR.TEND = 1, SCR.TIE = 0). With 0x3979C bit 6 = 0 it calls fffa7170 and fffa77cc and sends A; with bit 6 = 1 it calls fffa79fc and sends B. So A and B alternate one status tick at a time.
- **C** After a rebuild (0x397A9 bit 7) it forces B, clears that bit and sets 0x3979C bit 6. The next status tick therefore sends A, which gives SUB a B-then-A pair.
- **C** The steady or blink copy is chosen by 0x3979C bit 4 (0x10, toggled every 10 soft ticks by `tick_soft_timers`, MAIN fff91a4e): 1 selects A/B, 0 selects A2/B2. If A2 +0x9B (0x36CDF, popup type) is non-zero the steady copies are always used, so nothing blinks under a popup.

### 2.3 Copy to the transmit frame (disassembly of MAIN fffa6a53)

- **C** Source offset n goes to transmit offset n: 0x5F words (0xBE bytes) are copied to `g_link_tx_frame` 0x3707C. There is no header or length byte.
- **C** For B, B2 and the data frame (recognised by the end pointers 0x36C26, 0x36DCA and 0x36EA6) a further 0x0F words are copied, giving 0xDC bytes.
- **C** For A and A2 the write pointer steps back by one, so the job id overwrites +0xBD, and the trailer then runs from +0xBE in order. The source bytes A +0xBD..+0xC7 are never sent.
- **C** `isr_sci6_txi` (MAIN fffa6e84) sends positions 1..0xDB. The trailer ends at +0xD9, so **+0xDA and +0xDB of an A frame are left over from the previous B or data frame**. SUB does not read them.

### 2.4 Landing in SUB RAM

| Stage | Frame A byte n | Frame B byte n |
|---|---|---|
| receive buffer (`link_rx_assemble_frame` SUB ffe40591) | 0xEF50 + n | 0xEF50 + n |
| pair store (`link_handle_frame` SUB ffe40678) | 0x1DF + n | 0x103 + n |
| display receive copy | 0xAE0A + n | 0xAEE6 + n (through 0xAD2E + n) |
| display shadow used by the drawers (`disp_frame_diff`) | **0xAFC2 + n** | **0xB09E + n** |
| XOR change mask | 0xB17A + n | 0xB256 + n |

- **C** Byte 0 is the sync byte 0xF0..0xFF, and any later byte with (b & 0xF0) == 0xF0 restarts reception (SUB ffe40591). No field may reach 0xF0. There is no off-by-one: the sync byte itself is stored at +0.
- **C** Independent check of the offsets: the three SUB scope bar sets start at +0x0F (47 bars), +0x1B (23) and +0x20 (13). All three are centred on +0x26, which is MAIN bar index 0x1E (+8 + 0x1E), the index MAIN uses as the centre channel (MAIN fffa79fc).
- **C** `link_handle_frame` accepts a pair only in the order B then A. It reads the trailer directly from 0xEF50 + n, and applies the radio bytes +0xBE..+0xC6 only when `g_link_state` == 2.
- **C** `disp_update` needs byte 0 of both pages to match. A change in A +0/+1, B +0/+1 or A +0x9B..+0xBC forces a full redraw.

## 3. Frame A byte table

MAIN address = 0x36AA0 + offset (blink copy 0x36C44 + offset). SUB address = 0xAFC2 + offset. State-block members are given with their RAM address (`g_state_block` 0x397F2). "both" in the Tag column means MAIN writer and SUB reader agree. When +0 is F0, only +0/+1, the splash text, the popup and the trailer are written; the other bytes are stale.

| Offset | Bits | MAIN source | Meaning | SUB reader | Tag |
|---|---|---|---|---|---|
| 00 | byte | `disp_build_frame_header` fffa93d0 | kind: F0 splash/adjust/shutdown, F1 normal screens, F3 menu | `ui_screen_dispatch` ffe720a4 (0xAFC2) | C both |
| 01 | byte | F1: 0. F3: ROM fff81c23[`g_menu_screen_kind` 0x3941F − 1], 2 becomes 4 when 0x397CF bit 7 | F0: 00 blank, 02 all on, 08 logo, 09 logo + text. F3: menu layout id | ffe720a4 (0xAFC3) | C both |
| 02 | 6 (40) | `key_state` 0x3983C bit 7 | key lock | status-row drawers ffe73cd1..ffe73ebd and the mono, F1/24 and F1/2A twins | C both (padlock glyph) |
| 02 | 5 (20) | `main_band` 0x3983B bit 0 with SUB BAND off (0x3984B, 0x3984D bit 3) | sub-band muted, 'M'; blinks while the band is active | same | C both |
| 02 | 4 (10) | `apo_setting` 0x397F6 != 0; copy 2 only while `g_apo_timer` > 0xB3 | APO on; blinks near timeout | same | C both |
| 02 | 3 (08) | `bt_dial` 0x3984B bit 2 | AUTO DIALER on | same | C MAIN, I glyph |
| 02 | 7, 2..0 | always 0 | unused | none | C |
| 03 | 6 (40) | `g_link_state` >= 3, blink in 3/4/7 | SD card icon | ffe73d23..ffe73dc7 and twins | C both |
| 03 | 5 (20) | 0x3984B bit 1; copy 2 only when `g_task_main_state` > 2 | Bluetooth on; steady once the main task state is above 2, otherwise blinks | same | C both |
| 03 | 3 (08) | `vox_level` 0x39808 != 0 | VOX on | same | C both |
| 03 | 1..0 (03) | 0x3983B bit 6 (0x40) | main band: 1 = B, 2 = A | band-select globals 0xE335/7/8/9 | C both |
| 04 / 05 | 1 (02) | working record A 0x304F8 / B 0x30508 TX bit, `SKF_TX_MOD_ON`; fffa7170 | band A / B transmitting | `io_set_outputs_from_link` ffe66470, from the receive copy 0xAE0E / 0xAE0F: A P80, B P64 | C both; LED is I |
| 04 / 05 | 2 (04) | squelch or monitor state; fffa7170 | band A / B busy. PMG, scope and single-band Bluetooth modes can copy the other band's value | same: A P82, B PC1 | C both; LED is I |
| 06 / 07 | 6..3 (78) | band mode `band_a.mode` 0x39812 / `band_b.mode` 0x39822, `flags1` bit 3 | 08 VFO, 10 WX, 20 HOME, 40 memory | mode tags ffe73f0f / ffe7409b and twins | C both |
| 06 / 07 | 2 (04) | `disp_put_name` fffab236 | show the name instead of the frequency | name and frequency drawers | C both |
| 06 / 07 | 1 (02) | `disp_put_mem_number` fffab2fa, `disp_freq_digits` fffab4ea | compact digits | frequency drawers | C both |
| 06 / 07 | 0 (01) | always cleared (fffab4ea) | SUB "text frequency" mode, never requested by this MAIN | frequency drawers | C |
| 08 / 09 | 2..0 (07) | working record AM bit | 1 FM, 2 AM; 0 in copy 2 while `sql_scope_flags` bit 5 is set (blinks) | modulation box | C both |
| 08 / 09 | 3 (08) | `disp_scan_icon` fffab768 | **decimal point of the frequency**; copy 2 omits it while `flags2` 0x39834 / 0x39844 bit 2 (scan) is set, so the point blinks during a scan | frequency drawers | C both |
| 08 / 09 | 6..5 (60) | `disp_shift_icon_a/b` fffaaf6e / fffaafb9 | 20 −, 40 +, 60 split; blinks in REVERSE | shift icon | C both |
| 0A / 0B | 0 (01) | 0x397A5 bit 5 / 0x397A4 bit 5 | SQL box: bar shows +0D / +0E | meter area | C both |
| 0A / 0B | 1 (02) | 0x397BB bit 1 / bit 0 | VOL box: bar shows +11 / +12 | meter area | C both |
| 0A / 0B | 3..2 (0C) | `smeter_symbol` 0x39804 | S-METER SYMBOL 1..3 | S-meter drawers | C both |
| 0A / 0B | 6..5 (60) | `audio_cfg` 0x3983A bit 7; `memlist` 0x3984A bits 0 and 7 | receive tag, same for both bands: 00 S, 20 S-DX, 40 ASP, 60 AUTO | label drawer ffe75225 and twins | C both; feature meaning I |
| 0B..14 | 10 chars | F0/09 only, fffa93d0 | splash line 1 (overlays the fields above) | `disp_logo_msg_line1` ffe84876 | C both |
| 0C / 1F | byte | `disp_band_a_memory` fffaa416 / `disp_band_b_memory` fffaaa9a | memory group A / B: 0 M-ALL, 1 M-AIR, 2 M-VHF, 3 M-UHF, 4 OTHER, 5 and 7 PMG, 9 M-GRP. SUB also draws 8 = PMS | mode tags as above | C both |
| 0D / 0E | byte | `sql_level` 0x3981A / 0x3982A × 2 | squelch bar 0..32; written only while its SQL box is shown | bar table ffe1cb09 | C both |
| 0F / 10 | byte | `smeter_hold` 0x3056D / 0x3057D, moves by at most 2 per refresh; fffa7170 | S/PO meter 0..10 | S-meter drawers | C both |
| 11 / 12 | byte | `vol_a` 0x3980B / `vol_b` 0x3980C (or the alternates 0x39802 / 0x39803) << 2, 0x7C becomes 0x7F; fffa7170 | volume bar 0..127 | bar drawers | C both |
| 13..15 / 16..18 | 3 glyphs | `disp_put_band_char0..2` fffabc9b, fffabcd1, fffabd07 | channel number, PMS edge, HOM, Pn, TUN or PMS; 0x64 = blank | ffe74c32 / ffe74c7f | C both |
| 15..1E | 10 chars | F0/09 only, fffa93d0. The destination screen writes 0x1E bytes, +0B..+28 | splash line 2 | ffe848e3 (0xAFD7) | C both |
| 19 / 1A | 4 (10) | `g_settings_blk` 0x3000E / 0x3001E != 0 and squelch word 0x30506 / 0x30516 & 0xE000; fffab004 / fffab11d | **BELL RINGER armed** (bell glyph) | glyph ffe3906c drawers | C both |
| 19 / 1A | 5 (20) | memory record skip flag, or WX skip bitmap 0x3981E/0x3981F | channel is skipped in scan ('X') | ffe74ccd / ffe74d1f, glyph ffe39024 | C both |
| 1B / 1D | byte | squelch word 0x30506 / 0x30516; fffab004 / fffab11d | squelch type A / B, 0..10 | `tone_draw_sql_type_a/b` | C both |
| 1C / 1E | byte | constant 0 | none | none | C |
| 20..27 / 40..47 | 8 chars | `disp_put_name` fffab236 | memory name A / B in **ASCII** (0x20 space, 0x2D '-') | name drawers, with the ASCII-to-glyph map | C both |
| 28..3F / 48..5F | 48 bytes | no writer except the splash overlay on +28 | unused | none | C |
| 60..67 / 6C..73 | 8 glyphs | fffabd3d..fffabeb7 | frequency A / B: six digits, then the two sub-kHz digits | frequency drawers | C both |
| 68..6B / 74..77 | 8 bytes | no writer | unused | none | C |
| 78 | byte | `disp_build_status_icons` fffa9e83 | banner: 1 M-ADJ, 2 A-ADJ, 3 FCTRY, 4 X-RPT, 0 none | ffe7ce39, ffe8ae75 | C both |
| 79..7F | 7 bytes | no writer | unused | none | C |
| 80..85 | 6 bytes | `disp_init_frame_a_tail` fffabeed, constant 25 03 13 00 00 00 | probably a build date, 2025-03-13 (I) | none | C constant |
| 86..89 | 4 hex chars | `g_link_req_len` 0x39A78; zero when there is no job | SD job length | job code, from 0xEFD6 | C both |
| 8A..91 | 8 hex chars | `g_link_req_offset` 0x300E8; zero when there is no job | SD job offset (always 0) | job code, from 0xEFDA | C both |
| 92..9A | 9 bytes | no writer | unused | none | C |
| 9B | byte | popup tables fff8099f / fff80e45; fffa77cc | popup type: 0 none, 3 / 5 message, 7 / 9 dialog (one or two lines) | `ui_popup_draw` ffe75ead (0xB05D) | C both |
| 9C | byte | dialog: `g_confirm_flags` bit 4 | 0 OK, 1 CANCEL | same (0xB05E) | C both |
| 9D, 9E | bytes | popup table | length of line 1, line 2 | same | C both |
| 9F..AD, AE..BC | 15 + 15 glyphs | popup table; message 0x5C puts `g_bk_file_name` in line 2, message 0x59 patches +A2 with the PMG number | popup line 1, line 2 | same (0xB061, 0xB070) | C both |
| BD | byte | `g_link_req_id` 0x395CD | SD job id | 0xF00D | C both |

### 3.1 Trailer +0xBE..+0xDB (written by `link_send_frame` MAIN fffa6a53, read by `link_handle_frame` SUB ffe40678)

| Offset | SUB address | MAIN source | Meaning | SUB effect | Tag |
|---|---|---|---|---|---|
| BE | 0xF00E | `backlight_color` 0x3980E != 0 | BACKLIGHT COLOR: 0 WHITE, 1 AMBER | `io_set_backlight_color` ffe82783: 1 sets P63 and clears P62, 0 the reverse | C value and pins; that the pins switch the LEDs is I |
| BF | 0xF00F | ROM fff80998[LCD DIMMER setting 0x3000F] | LCD dimmer level 0..0x40 (MAX 0x40, MID 0x1E, OFF 0) | `dac_set_level_from_link` ffe663d4: DAC DA1 | C value and DAC; backlight drive is I |
| C0 | 0xF010 | `g_mic_sel_flags` 0x397C9 | bit 4 (10): clock shift off (fff8b88e), 0 = CLOCK TYPE B active in receive; bit 2 (04): VOX mic selected (fff95758); bit 0 (01): mic audio path | `io_set_outputs_from_link` ffe66470: bit 4 drives P34 active low, bit 2 P83, bit 0 P54 | C bits and pins; use of the pins I |
| C1 | 0xF011 | see the list below | Bluetooth and VOX flags | Bluetooth requests | C both |
| C2 | 0xF012 | `g_bt_request` 0x3956F | Bluetooth request: 1 connect, 4 restore, 8 start scan; 2 and 0x10 are ignored; any other value stops the scan | Bluetooth task | C both |
| C3 | 0xF013 | `vox_level` 0x39808 | headset VOX threshold: 0x34 LOW, 0x18 HIGH, 200 when VOX is off, transmitting, or 0x39512 != 0 | `g_bt_vox_gain` through ffe6e9be | C both |
| C4 | 0xF014 | `vox_delay` 0x39809 | headset VOX delay index 0..5; 0 while transmitting or 0x39512 != 0 | index into ffe36d88 | C both |
| C5 | 0xF015, 0xB087 | `lcd_contrast` 0x3980D | **LCD CONTRAST 1..9** | `disp_update_backlight_level` ffe733c5: LCD command 0x81 with ffe1cafe[level]. Also passed to `usb_set_report_level` ffe71742 | C both |
| C6 | 0xF016 | 0x39836 or 0x39846 bit 0, and 0x3984D bit 1 | PMG (primary memory group) mode running | `io_set_pc5` ffe827ab: PC5 | C value and pin; use of PC5 unknown |
| C7, C8, C9 | 0xF017..0xF019 | 0x395D1, 0x395D2, 0x395D3; zero without a job | SD job opcode, p1, folder | SD job code | C both |
| CA..D9 | 0xF01A..0xF029 | `g_bk_file_name` 0x38152; zero without a job | SD job file name | SD job code | C both |
| DA, DB | 0xF02A, 0xF02B | not written | stale bytes of the previous frame | none | C |

Bits of +0xC1:

- bit 0 (01): Bluetooth on (0x3984B bit 1, or 0x3956D != 0). SUB requests module power on or off.
- bit 1 (02): VOX on (0x39808 != 0, 0x3951F == 0 and menu level 0x39400 == 0). SUB ffe6e9be.
- bit 3 (08): speaker path not muted (0x397A4 bit 4 clear). SUB sets `g_bt_mic_req`, which `bt_mic_update` turns into the headset mic enable command.
- bit 4 (10): 0x397BB bit 6, always sent together with bit 0. SUB requests the paired-device list.

Why +0xC5 is contrast: MAIN reads 0x3980D, the byte `menu_lcd_contrast_change` (MAIN fffb1e1b) edits. SUB `disp_lcd_cmd` (ffe72700) does not send a general command: it always writes 0x81 to the LCD port and then its argument, and its only caller is ffe73403 in `disp_update_backlight_level`. `disp_lcd_reset` (ffe722b9) also sends 0x81 followed by ffe1cafe[0xE1CE]. The dimmer has its own byte, +0xBF.

## 4. Frame B byte table

MAIN address = 0x36B68 + offset (blink copy 0x36D0C + offset). SUB address = 0xB09E + offset. From +2 on the frame is a union selected by +0 and +1.

### 4.1 Bytes common to all screens

| Offset | MAIN source | Meaning | SUB reader | Tag |
|---|---|---|---|---|
| 00 | fffa93d0 | kind, equal to A +00 | ffe720a4 (0xB09E) | C both |
| 01 | fffa93d0 | F1: screen id 21, 22, 23, 24, 25, 28, 29, 2A or 60. F3: 20. F0: 60 | ffe720a4 (0xB09F) | C both |
| 02 | `disp_select_screen_layout` fffa97b4: `g_screen_layout` & 0x7F | keypad page; written only when the layout has bit 7, otherwise stale. The F3/11 screen reuses it | 0xB0A0 | C both |
| A0..C7 | `disp_copy_keyguide` fffa9ac8, from `g_keyguide_map` 0x39379 | 40 key flags for the on-screen keypad; written only when the layout has bit 7. The F3/11 screen reuses it | 0xB13E[40] | C both |
| C8..DB | no writer | unused | none | C |

SUB also has renderers for F1 screens 20, 26 and 27, which this MAIN never sends (C from fffa93d0). F1/60 (dual band), F1/28 and F1/2A use nothing in frame B beyond +0/+1; whatever else is there is stale.

### 4.2 F1/21 band scope (`disp_build_frame_b_scope` MAIN fffa79fc)

| Offset | MAIN source | Meaning | SUB reader | Tag |
|---|---|---|---|---|
| 04 | scope position − centre + 0x1E | cursor bar index, 0x1E = centre | 0xB0A2 | C both |
| 05 | constant 0 | centre marker, never set | 0xB0A3 | C |
| 06 | 0, or step index + 1 | step label 1..10 | 0xB0A4 | C both |
| 08..44 | `g_scope_rssi_a` / `_b`, 0x3E bytes from centre − 0x1E | bar heights; SUB draws 47, 23 or 13 of them | 0xB0AD, 0xB0B9, 0xB0BE | C both |
| 45 | bit 0 narrow span, bit 1 `BAND_FLAG4_SCOPE_MEM` | width mode; overwrites the 62nd bar byte | `g_scope_width_mode` 0xB0E3 | C both |

Offsets 03, 07 and 46..9F have no writer or reader on this screen.

### 4.3 F1/25 PMG columns (`disp_build_frame_b_scope` MAIN fffa79fc)

| Offset | Meaning | SUB reader | Tag |
|---|---|---|---|
| 03 | number of columns, 1..5 | 0xB0A1 | C both |
| 04 | selected column, 1-based | 0xB0A2 | C both |
| 05, 07 | constant 0; SUB's marker and sub-band area are never used | 0xB0A3, 0xB0A5 | C |
| 06 | `misc_fb` 0x3984D bit 2: baseline style | 0xB0A4 | C both |
| 08..0C | level per column (`g_scope_rssi`) | 0xB0A6 | C both |
| 0D..11 | peak per column (`g_scope_peak`) | 0xB0AB | C both |
| 12..16 | 1 = draw the column number | 0xB0B0, `disp_draw_level_column` ffe7aefc | C both |

### 4.4 Other F1 screens

| Screen | Offset | MAIN source | Meaning | SUB reader | Tag |
|---|---|---|---|---|---|
| 22 direct entry (fffa92d9) | 0C | entry type | 0 FREQUENCY, 1 MEMORY CH | 0xB0AA | C both |
| 22 | 2E..37 | entry buffer | 10 glyphs, 0x4B = '.'; the cursor glyph 0x58 is only in B2, so it blinks | 0xB0CC | C both |
| 23 memory list (fffa7df5) | 04 | edit cursor | tag-edit cursor; 0x80 in B2 (blinks) | 0xB0A2 | C both |
| 23 | 05 | action cursor | popup selection 0..3 | 0xB0A3 | C both |
| 23 | 06 | `memlist` state − 1 | 0 list, 1 list with popup, 2 tag edit | 0xB0A4 | C both |
| 23 | 07 | action scroll | 0 = MR/WRITE/EDIT/GRP, 1 = WRITE/EDIT/GRP/DELETE | 0xB0A5 | C both |
| 23 | 0D | list cursor | cursor row 0..3 | 0xB0AB | C both |
| 23 | 0E + 23·n, n = 0..3 | `g_memlist_page` 0x3881B | row: channel[3], MHz[3], kHz[5], filler 0xCA, tag[8] in ASCII at +13, M-GRP mark at +1B | 0xB0AC + 0x23·n | C both |
| 23 | 7A..89 | tag edit buffer | tag being edited; SUB shows 11 of the 16 | 0xB118 | C both |
| 23 | 9A..9D | action availability | bit 6 = action disabled; MAIN reads them back (fff9f39b, fffa07de) | 0xB138[4] | C both |
| 24 adjust (fffab7a9) | 0A + 0B·n, n = 0..4 | adjust text | five lines of 11 glyphs | 0xB0A8 + 0x0B·n | C both |
| 29 memory edit | 0D | cursor | item row | 0xB0AB | C both |
| 29 | 19 + 16·n, n = 0..3 | item text | {flags (bit 6 hides), label[7], value[14]} | 0xB0B7 + 0x16·n | C both |

On screen 23 the WX list also writes +0A = 0 and +0C = 7, and the builder can touch +99 and +9E. SUB reads none of these there.

### 4.5 F3 menus (`menu_build_screen` MAIN fffb6a96)

The generic rule is `g_menu_scr_buf` (0x3847D)[i] goes to B +0x0E + i. 0xBA bytes are copied, or 0x92 when a keypad is shown, so that +0xA0 onwards keeps the key flags. The blink copy comes from 0x38559 while a value line blinks. **C**

| Layout (A +01) | Offset | Meaning | SUB reader | Tag |
|---|---|---|---|---|
| 01 category grid | 0C | selected category + 1 (1..12) | 0xB0AA | C both |
| 01 | 0D..18 | 12 button flags; bit 4 (10) = disabled, label not drawn. MAIN reads them back (fffb16da) | 0xB0AB..0xB0B6 | C both |
| others | 0C | open category | none | C |
| others | 0D | cursor row | 0xB0AB | C both |
| 02, 04 | 1A | value line attributes: bit 1 inverse, bit 2 frame, bit 5 '>' | 0xB0B8 | C both |
| 02, 04 | 1B | value line text **length** | 0xB0B9 | C both |
| 02, 04 | 1C.. | value line text; 0xC0..0xC2 select a graphic | 0xB0BA | C both |
| 07, 0A, 0B, 0C | 1B, 1C.. | title flags (bit 1 inverse, bit 5 '>', bit 6 hidden) and 18-character title | 0xB0B9, 0xB0BA | C SUB, MAIN by the generic rule |
| 02, 07, 0B | 3C + 23·n | row: index[2], flags, text[18] | 0xB0DA + 0x23·n | C both |
| 08, 13 | 3C + 16·n | row: flags, then text[21] or label and value | 0xB0DA + 0x16·n | C both |
| 04 | 3C + 0A·n, n = 0..8 | soft key: flags, label[7] | 0xB0DA + 0x0A·n | C both |
| 0A | 3C + 13·n | line: flags, text[18] | 0xB0DA + 0x13·n | C both |
| 0C | 3C + 17·n | line: flags, label[11]; the MB values are SUB's own | 0xB0DA + 0x17·n | C both |
| 10 text entry | 13, 14.. | cursor, 20-character field | 0xB0B1, 0xB0B2 | C SUB, MAIN by the generic rule |
| 11 list (Bluetooth fffb9bde, backup files fffb987b) | 02 | 1 = +A0/+B0 hold a Bluetooth peer (backup list: 0) | 0xAEE8 | C both |
| 11 | 03 | soft-key cursor; 0x80 = none | 0xB0A1 | C both |
| 11 | 04..06 | soft-key flags: bit 0 hidden, bit 1 alternate label | 0xB0A2..0xB0A4 | C both |
| 11 | 0D | cursor row | 0xB0AB | C both |
| 11 | 1A, 1B, 1C.. | header length, flags (bit 5 '>'), text | 0xB0B8..0xB0BA | C both |
| 11 | 3C + 13·n | rows | 0xB0DA + 0x13·n | C both |
| 11 | A0..AF, B0..BB | peer name[16], address[12] | `bt_set_peer_info`, from 0xAF86 and 0xAF96 | C both |

The ROM tables fff829af (screen kind per menu item) and fff81c23 (kind to layout) reach layouts 01, 02, 04, 07, 08, 0A, 0B, 0C, 10, 11 and 13, and SUB renders all of them. fff81c23 also contains 05, 06, 09, 0E, 0F and 12, but no menu item in fff829af selects them. Layout 1B, the SUB special case that keeps page 2 aside at 0xB332, is not in the MAIN table, so this MAIN never triggers it. **C** for the tables.

Bytes from +07 to the end of the menu area that a given layout does not list are either filler copied from the menu buffer or stale; no renderer for that layout reads them.

## 5. Evidence and method

- MAIN writers: every reference to the four buffers was listed over the whole disassembly by address, base-pointer loads included, and each loop or block copy was then read by hand. "No writer" means neither search nor loop range reaches the byte. Such bytes should read as zero from the start-up RAM clear (I).
- SUB readers: the same search over 0xEF50, 0xAE0A/0xAEE6, 0xAFC2/0xB09E and the change masks, with base + index accesses read individually.
- Attempts to disprove: the offsets were checked with the scope bar centring (2.4); the claim that +0xC5 is contrast was checked against the dimmer byte, the LCD command sequence and the menu handler; the bell claim was checked against the glyph, `menu_bell_ringer_change` (MAIN fffb3b65) and `tone_bell_check` (MAIN fff8db98), which use the same settings byte.
- Receive tag: `key_short_dispatch` (MAIN fff9a949, key code 0x1D) steps 00, 20, 40 and back, and `key_long_dispatch` (MAIN fff9b9d5) toggles 60. The same code drives PORTA bit 2 and the RF gain calibration bytes, so the tag is a receive-sensitivity choice. ASP and AUTO are only reachable when 0x397C3 bit 7 is set.

## 6. What is still unknown

- The electrical use of SUB P62/P63, P34, P83, P54 and PC5, and whether P80/P82/P64/PC1 are LEDs. This needs the board or a schematic.
- What S-DX, ASP and AUTO do beyond PORTA bit 2 and the gain bytes.
- The meaning of the constant at A +80..+85. A date is a guess from the digits.
- `usb_set_report_level` (SUB ffe71742) receives the contrast byte. With contrast 1..9 its USB enable (bit 6) is never set. This looks like test code or a leftover (I).

## 7. Proposed edits

### docs/open-questions.md

Replace the body of #12 (or delete the section and its index row, if resolved questions are removed).

**E1** `docs/open-questions.md`

old:

```
- **Known:** SUB renders the LCD from these frames and diffs them to redraw (**C**). The frame layout is known in part: bytes 0..0x85 and 0xBE..0xC6 (radio and UI state) are not analysed (`notes/link_protocol.md` §7, `notes/main_rD.md`, `notes/sub_vSB.md`).
```

new:

```
- **Known:** every byte of both frames is mapped from both sides in `notes/open_OI.md` (**C**). The builders are `disp_build_frame_a` `MAIN fffa9fb7` and `disp_build_frame_b` `MAIN fffa7d91`; `fffa7170` and `fffa79fc` only refresh meters and scope bars before sending. Still open: the electrical use of the SUB port pins driven by bytes +0xBE, +0xC0 and +0xC6, the meaning of the receive tags S-DX/ASP/AUTO, and the constant at A +0x80..+0x85.
```

**E2** `docs/open-questions.md`

old:

```
- **Approach:** walk each builder and record which RAM variable goes to which byte. On the SUB side, check which renderer reads each byte. Then add a byte table to `notes/link_protocol.md`.
```

new:

```
- **Approach:** trace SUB P62/P63, P34, P83, P54 and PC5 on the board, and compare the receive tags with the operating manual.
```

### docs/notes/link_protocol.md

**E3** `docs/notes/link_protocol.md`

old:

```
| 0xBE..0xC6 | 9 | `3980E`,table,`397C9`,flags,`3956F`,…,`3980D` | `F00E`..`F016` | radio status for SUB UI (not part of backup) | CONFIRMED (copy), meaning not analysed |
```

new:

```
| 0xBE..0xC6 | 9 | `3980E`,table,`397C9`,flags,`3956F`,`39808`,`39809`,`3980D`,PMG flag | `F00E`..`F016` | backlight colour, dimmer level, mic/TX line flags, BT/VOX flags, BT request, VOX threshold, VOX delay, LCD contrast, PMG active (not part of backup); byte table in open_OI.md §3.1 | CONFIRMED |
```

**E4** `docs/notes/link_protocol.md`

old:

```
6. Status-frame bytes 0..0x85 and 0xBE..0xC6 (radio/UI state), not analysed.
```

new:

```
6. (Resolved) Status-frame bytes 0..0x85 and 0xBE..0xC6: full byte tables for frames A and B are in open_OI.md.
```

### docs/writeup/05-main-sub-link.md

**E5** `docs/writeup/05-main-sub-link.md`

old:

```
Only the A-type status frames (built by `disp_build_frame_a_meters` MAIN fffa7170) carry the **file-job trailer**. Frames from `disp_build_frame_b_scope` (MAIN fffa79fc) and the data frames are copied whole with nothing appended. **C** (Both builder names are **I**.)
```

new:

```
Only the A-type status frames (built by `disp_build_frame_a` MAIN fffa9fb7) carry the **file-job trailer**. B frames (built by `disp_build_frame_b` MAIN fffa7d91) and the data frames are copied whole with nothing appended. **C** Every byte of both frames is listed in [open_OI.md](../notes/open_OI.md).
```

### docs/notes/sub_vSB.md and sub_rS3.md

**E6** `docs/notes/sub_vSB.md`

old:

```
b028/b029 = sub-kHz pair), b02e freq_b (b031/b034/b035), b03a banner, b087 backlight (+0xC5).
```

new:

```
b028/b029 = sub-kHz pair), b02e freq_b (b031/b034/b035), b03a banner, b087 lcd_contrast (+0xC5).
```

**E7** `docs/notes/sub_vSB.md`

old:

```
- +0x19/+0x1A: bit4 DCS-class tone hint (settings_blk[0xE]), bit5 'X' (WX/memory skip).
```

new:

```
- +0x19/+0x1A: bit4 BELL RINGER armed (settings_blk[0xE] / [0x1E] with a tone squelch), bit5 'X' (WX/memory scan skip).
```

**E8** `docs/notes/sub_vSB.md`

old:

```
  page-1 shadow. Only +0xC5 (backlight) is used by the display.
```

new:

```
  page-1 shadow. Only +0xC5 (LCD contrast) is used by the display; the dimmer (+0xBF) and backlight colour (+0xBE) act on the DAC and port 6 directly (open_OI.md).
```

**E9** `docs/notes/sub_rS3.md`

old:

```
| ffe73066–ffe7347a | LCD flush, backlight, tick timer | disp_lcd_refresh_if_dirty, disp_lcd_pack_pages, disp_irq136_init/isr |
```

new:

```
| ffe73066–ffe7347a | LCD flush, LCD contrast, tick timer | disp_lcd_refresh_if_dirty, disp_lcd_pack_pages, disp_irq136_init/isr |
```

### annotations/sub/sub_vSB.spec

The struct keeps its size (0xDC) and every other offset, so the three existing uses (0xAE0A, 0xAFC2, 0xB17A) need no new overlap check. If E12 is applied, `disp_update_backlight_level` will show `g_disp_p1.lcd_contrast`.

**E10** `annotations/sub/sub_vSB.spec`

old:

```
  SB_BIC_TONE_HINT         0x10 I  settings_blk[0xE] set and squelch word & 0xE000 (DCS-class); icon ffe3906c
  SB_BIC_SKIP_X            0x20 I  'X' icon ffe39024: WX channel in the misc_c/misc_d mask, also set for memories
```

new:

```
  SB_BIC_BELL              0x10 C  BELL RINGER armed: settings_blk[0xE]/[0x1E] set and squelch word & 0xE000; bell icon ffe3906c
  SB_BIC_SKIP_X            0x20 C  'X' icon ffe39024: channel skipped in scan (memory skip flag, or WX mask misc_c/misc_d)
```

**E11** `annotations/sub/sub_vSB.spec`

old:

```
  SB_MOD_SCAN_DOT          0x08 I  MAIN disp_scan_icon (blink copy only when not scanning); SUB draws it as the decimal dot
```

new:

```
  SB_MOD_SCAN_DOT          0x08 C  decimal point of the frequency; missing from the blink copy while scanning, so it blinks (MAIN disp_scan_icon)
```

**E12** `annotations/sub/sub_vSB.spec`

old:

```
  0xBE byte[7]            radio_status   I  link trailer radio status for the SUB UI
  0xC5 byte               backlight      C  backlight/dimmer level 0..9 (disp_update_backlight_level -> 0xE1CE)
  0xC6 byte               radio_status_c6 I
```

new:

```
  0xBE byte               backlight_color C  0 WHITE, 1 AMBER (io_set_backlight_color)
  0xBF byte               dimmer_level   C  LCD DIMMER level 0..0x40 (dac_set_level_from_link)
  0xC0 byte               io_flags       C  MAIN g_mic_sel_flags: bit4 P34 (active low), bit2 P83, bit0 P54
  0xC1 byte               bt_flags       C  bit0 BT on, bit1 VOX on, bit3 speaker path not muted, bit4 paired list request
  0xC2 byte               bt_request     C  1 connect, 4 restore, 8 scan
  0xC3 byte               vox_threshold  C  0x34 LOW, 0x18 HIGH, 200 off
  0xC4 byte               vox_delay      C  VOX DELAY 0..5
  0xC5 byte               lcd_contrast   C  LCD CONTRAST 1..9 (MAIN 0x3980D; LCD command 0x81 data index)
  0xC6 byte               pmg_active     C  1 = PMG mode running (io_set_pc5)
```

**E13** `annotations/sub/sub_vSB.spec`

old:

```
  0x20 char[8]            name_a         C  memory name (LCD font; MAIN fills '-' when empty)
```

new:

```
  0x20 char[8]            name_a         C  memory name in ASCII (drawn through the ASCII-to-glyph map; MAIN fills '-' when empty)
```

### Annotation rows (file | address | column | old | new)

"comment" edits without an old text replace the whole comment.

| File | Address | Column | Old | New |
|---|---|---|---|---|
| `annotations/sub/sub_vSC.tsv` | e1ce | name | `g_disp_backlight_cur` | `g_disp_contrast_cur` |
| `annotations/sub/sub_vSC.tsv` | e1ce | comment | (whole) | `last LCD contrast 0..9 sent by disp_update_contrast (from 0xB087, table FFE1CAFE); disp_lcd_reset clears it` |
| `annotations/sub/sub_rS3.tsv` | ffe733c5 | name | `disp_update_backlight_level` | `disp_update_contrast` |
| `annotations/sub/sub_rS3.tsv` | ffe733c5 | type | `void disp_update_backlight_level(void)` | `void disp_update_contrast(void)` |
| `annotations/sub/sub_rS3.tsv` | ffe733c5 | confidence | `I` | `C` |
| `annotations/sub/sub_rS3.tsv` | ffe733c5 | comment | (whole) | `LCD CONTRAST from MAIN frame A +0xC5 (0xB087), clamped to 9; on change stores 0xE1CE and sends LCD command 0x81 with ffe1cafe[n]` |
| `annotations/sub/sub_oOB.tsv` | ffe1cafe | comment | `per dimmer level 0..9` | `per LCD CONTRAST level 0..9` |
| `annotations/sub/sub_rS2.tsv` | ffe72700 | comment | (whole) | `Sets the LCD contrast: writes command 0x81, then the argument (A0 low). Only caller ffe73403` |
| `annotations/sub/sub_rS1.tsv` | ffe663d4 | comment | `(likely LCD backlight/dimmer, I)` | `= LCD DIMMER level, frame A +0xBF` |
| `annotations/sub/sub_rS5.tsv` | ffe82783 | comment | `exact signal unknown` | `= BACKLIGHT COLOR (0 WHITE, 1 AMBER)` |
| `annotations/sub/sub_rS5.tsv` | ffe827ab | comment | `signal unknown` | `on = MAIN PMG mode running; pin use unknown` |
| `annotations/sub/sub_rS2.tsv` | ffe71742 | comment | `From link_handle_frame:` | `From link_handle_frame with frame[0xC5] (LCD contrast 1..9, so bit6 is never set):` |
| `annotations/sub/sub_vSB.tsv` | b0a1 | comment | (whole) | `Union: F3/0x11 softkey cursor 1..3 (>3 none); F1/0x25 number of columns 1..5` |
| `annotations/sub/sub_vSB.tsv` | b0a3 | comment | `popup selection 0/1` | `popup selection 0..3` |
| `annotations/sub/sub_vSB.tsv` | b0b8 | comment | (whole) | `Message bar attributes for lay02/m04 (bit1 inverse, bit2 frame, bit5 '>'); BT-list header length (<=0x12)` |
| `annotations/sub/sub_vSB.tsv` | b0b9 | comment | (whole) | `Title flags: bit1 inverse, bit5 marker, bit6 hidden; lay02/m04 message bar text LENGTH (<=0x17); also scope bar set 2` |
| `annotations/sub/sub_vSB.tsv` | b0ba | comment | (whole) | `Start of the title / message bar text; first byte 0xC0..0xC2 selects a graphic (disp_m04_draw_message_bar, disp_lay02_draw_msgbar)` |
| `annotations/sub/sub_vSD.tsv` | ffe3906c | comment | `7x7 status icon` | `7x7 bell icon (BELL RINGER armed)` |
| `annotations/main/main_rD.tsv` | fffa7170 | comment | (whole) | `Refreshes frame A just before it is sent: busy/TX +4/+5, S/PO meter +0xF/+0x10 (moves by <=2), volume +0x11/+0x12; not the builder (disp_build_frame_a); caller link_schedule_tx` |
| `annotations/main/main_rD.tsv` | fffa79fc | comment | (whole) | `Refreshes frame B just before it is sent, only for F1/21 (scope: cursor +4, step +6, bars +8.., width mode +0x45) and F1/25 (PMG columns +3..+0x16); not the builder (disp_build_frame_b)` |
| `annotations/main/main_rD.tsv` | fffa93d0 | comment | `0xF0 normal, 0xF3 menu` | `0xF0 splash/adjust, 0xF1 normal, 0xF3 menu` |
| `annotations/main/main_rD.tsv` | fffa9e83 | comment | `dual watch 0x3983C.7` | `key lock 0x3983C.7` |
| `annotations/main/main_rD.tsv` | fffab768 | comment | (whole) | `Sets bit3 of frame A +8/+9, the decimal point SUB draws in the frequency; left out of the blink copy while scanning, so it blinks` |
| `annotations/main/main_backup.tsv` | 36aa0 | comment | (whole) | `Status frame source A, steady copy (0xC8 bytes; layout in open_OI.md); link_send_frame adds the trailer` |
| `annotations/main/main_backup.tsv` | 36b68 | comment | (whole) | `Status frame source B, steady copy, sent whole (0xDC)` |
| `annotations/main/main_backup.tsv` | 36c44 | comment | (whole) | `Status frame source A, blink copy: sent when UM2_TICK_10 is clear and [0x36CDF] (popup type) == 0` |
| `annotations/main/main_backup.tsv` | 36d0c | comment | (whole) | `Status frame source B, blink copy: chosen like 0x36C44` |

The function names `disp_build_frame_a_meters` and `disp_build_frame_b_scope` still describe what the functions do and can stay.

Not proposed as an edit, but worth a check by whoever owns the enum: `AUDIO_ATT_A` (0x3983A bit 7), `MEML_ATT_B` and `MEML_KEY_80` (0x3984A bits 0 and 7) are not per-band attenuators. Together they encode the single radio-wide receive tag described in section 5.

### Proposed MAIN struct for frame A

For `annotations/main/main_merge.spec`. The range check found four named items in 0x36AA0..0x36DE7: the four buffer bases themselves. Each retype is 0xC8 = 200 bytes, the same as the present `byte[200]`, and ends exactly at the next buffer. Frame B stays `byte[220]`, because it is a per-screen union.

```
struct oi_status_a_t 200  Status frame A source (0x36AA0 steady, 0x36C44 blink); SUB sees it as sb_disp_p1_t
  0x00 byte     frame_kind   C  0xF0 splash, 0xF1 normal, 0xF3 menu
  0x01 byte     layout_id    C
  0x02 byte     icons1       C  0x40 key lock, 0x20 sub-band mute, 0x10 APO, 0x08 auto dialer
  0x03 byte     icons2       C  bits0-1 main band, 0x08 VOX, 0x20 BT, 0x40 SD
  0x04 byte     busy_tx_a    C  0x02 TX, 0x04 busy
  0x05 byte     busy_tx_b    C
  0x06 byte     mode_a       C
  0x07 byte     mode_b       C
  0x08 byte     mod_a        C
  0x09 byte     mod_b        C
  0x0A byte     meter_a      C
  0x0B byte     meter_b      C
  0x0C byte     group_a      C
  0x0D byte     sql_a        C
  0x0E byte     sql_b        C
  0x0F byte     smeter_a     C
  0x10 byte     smeter_b     C
  0x11 byte     vol_a        C
  0x12 byte     vol_b        C
  0x13 byte[3]  chnum_a      C  LCD glyph codes
  0x16 byte[3]  chnum_b      C
  0x19 byte     icons_a      C  0x10 bell, 0x20 scan skip
  0x1A byte     icons_b      C
  0x1B byte     sqltype_a    C
  0x1C byte     zero_1c      C
  0x1D byte     sqltype_b    C
  0x1E byte     zero_1e      C
  0x1F byte     group_b      C
  0x20 char[8]  name_a       C  ASCII
  0x28 byte[24] unused_28    C
  0x40 char[8]  name_b       C  ASCII
  0x48 byte[24] unused_48    C
  0x60 byte[8]  freq_a       C  LCD glyph codes
  0x68 byte[4]  unused_68    C
  0x6C byte[8]  freq_b       C
  0x74 byte[4]  unused_74    C
  0x78 byte     banner       C  1 M-ADJ, 2 A-ADJ, 3 FCTRY, 4 X-RPT
  0x79 byte[7]  unused_79    C
  0x80 byte[6]  tail_const   C
  0x86 byte[21] unused_86    C  +0x86..+0x91 are filled in the TX frame, not here
  0x9B byte     popup_type   C
  0x9C byte     popup_sel    C
  0x9D byte     popup_len1   C
  0x9E byte     popup_len2   C
  0x9F byte[15] popup_text1  C  LCD glyph codes
  0xAE byte[15] popup_text2  C
  0xBD byte[11] unused_bd    C  never sent
retype  00036aa0 oi_status_a_t 200
retype  00036c44 oi_status_a_t 200
```

## 8. New open items

- `BAND_FLAG1_SINGLE_BAND` (0x39843 bit 6): the splash builder (MAIN fffa93d0) shows "X-REPEATER" at power-on when it is set, which is further evidence for the cross-band repeater reading in open question 11.
- SUB F0/09 has a path that takes a Bluetooth peer from frame A (+0x0A bit 4, name +0x29, address +0x39). MAIN always writes +0x0A = 0 on that screen, so the path is dead with this MAIN version.
