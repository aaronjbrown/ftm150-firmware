# Open items, job QF: `I` rows of MAIN range F, core, backup and settings

*Source: docs/open-questions.md §19. Inputs: `work/bundle/main` and `work/bundle/sub` (disassembly first, decompiler second) and the big-endian ROM image. All addresses are MAIN unless marked SUB.*

## Counts

| Table | `I` rows at start | Promoted to C | Left at I | Renamed (included in the promoted) |
|---|---|---|---|---|
| `annotations/main/main_rF.tsv` | 11 | 11 | 0 | 1 |
| `annotations/main/main_core.tsv` | 18 | 18 | 0 | 0 |
| `annotations/main/main_backup.tsv` | 7 | 7 | 0 | 1 |
| `annotations/main/main_settings.tsv` | 1 | 1 | 0 | 0 |
| **Total** | **37** | **37** | **0** | **2** |

`C` covers what the code does. Three comments still mark one part as reasoned or unknown: the origin of `g_section_addr_tbl`, the purpose of `sci1_poll_text_tx`, and the size of `g_sci1_text_buf` (section 5). Four further `C` rows in `main_rF.tsv` got corrected comments (section 3).

## 1. Renames

| Address | Old | New | Evidence |
|---|---|---|---|
| fffb44dc | `bt_key_menu` | `bt_dev_list_toggle_actions` | opens no menu: it closes the action list if 0x3979C.2 is set (fffb450a), else opens it through `bt_select_paired_dev` (fffb4500). Reached by key 0x2E on screen kind 0x19 (fffb095c) and by BACK on layout 0x12 (fffb0f8f), which `disp_select_screen_layout` picks only while the list is open |
| fffa6878 | `link_frames_init_flag2` | `link_frames_init_all_on` | the 2 written to byte 1 is a screen id: SUB `ui_screen_dispatch` (SUB ffe720a4) draws F0/02 with `disp_scrf0_allon` (SUB ffe847f3), all pixels on |

`annotations/main/functions.tsv` still holds the old names. It is generated and follows at the next rebuild.

## 2. `tone_dec_aux_a/b` decode three audible tones, not bell or pager

**Verdict:** resolved, C.

`tone_edge_a` sends an edge period here when 0x30506 & 7 is not 0. `tone_setup_band` picks the window row of ROM fff8573a from the same bits (fffb4f60–fffb4f86). With the 750 kHz TPU0 count the windows give:

| 0x30506 bit | Row (offset) | Window win_lo..win_hi | Frequency | Good periods needed | Meaning |
|---|---|---|---|---|---|
| 0 | 29 (0x74) | 687..744 | 1008–1092 Hz | 0x54 = 80 ms | 1050 Hz weather alert |
| 1 | 28 (0x70) | 309..352 | 2131–2427 Hz | 0xB6 = 80 ms at 2280 Hz | JR FREQ |
| 2 | n − 3 | centred on n × 100 Hz, n = 3–30 | 300–3000 Hz | 30n = 0.3 s | PR FREQ |

- **Bit 0 is the weather alert.** `wx_load_channel` (fffa635d) gives every WX channel record the sql/step byte 0xB8, which is type 11, and `g_sql_mode_word_tbl`[11] at fff853e6 is 0x0100. `band_load_rec_tone` (fff870d9) keeps the bit only when `BAND_FLAG2_WX_ALERT` is set and `sql_override_a/b` returns 1; the PC probe flag bypasses that test. So the enum member `SQL_WORD_OVERRIDE` is misnamed.
- That 1050 Hz is the alert tone of the US and Canadian weather service is outside knowledge. The firmware shows the frequency window and the WX ALERT flag.
- **Pager** uses the CTCSS decoder: bit 7 loads the CTCSS window from 0x30052 (fffb4f0b).
- CTCSS and pager arm IRQ5 / IRQ13 (band A / B, unswapped). The three audible tones arm IRQ7 / IRQ10.

## 3. The "half-period" window is a full period

**Verdict:** resolved, C. Every write to IRQCR5, 7, 10 and 13 is 4 (`tone_setup_band` fffb4e49, fffb4e7b, fffb4ead, fffb4ede; `tone_decoder_start` fff8db48, fff8db66), which selects the falling edge only. The period passed by `tone_edge_a` is therefore one whole cycle, and the table fff8582a holds whole cycles too (11194 counts = 67.0 Hz). The ±1/8 window tests a single cycle; the ±1 % window tests the mean of the last two (fffb6501). Corrected comments: `tone_dec_ctcss_a`, `g_tone_win_wide_hi_a`, `g_tone_win_lo_a`, `g_tone_win_wide_lo_a`.

## 4. DCS codeword rotations

**Verdict:** resolved, C. `g_dcs_cw_rot1` and `g_dcs_cw_rot2` are the 23-bit codeword (bits 30..8) rotated right by 8 and by 16 bits. I repeated the byte moves and shifts of fffb5078–fffb514c in a script on 1,000 random codewords, and all matched. DCS repeats its codeword without a gap, so three rotations let the receiver match after fewer bits than a full wait for alignment; this last point is reasoned (I).

`g_dcs_rx_shift` holds four registers because the ISR samples at 16,667/31 = 537.6 Hz, four times 134.4 bit/s; each sampling phase has its own register. Entry 0 also shifts out the codeword in TX, so the name covers only half of its use.

## 5. Other findings

- **TX tone level.** EE block2 bytes 0x14/0x15 are DCS DEV and 0x16/0x17 CTCSS DEV (144 / 430), the bytes the adjustment items 4 and 5 edit. 0x304F8 bit 5 is NARROW, not wide as the old comments said: the 0xD1/256 scaling applies to wide FM.
- **`g_sys_flags`.** The old comment left out bits 6 (EEPROM busy) and 7 (state dirty) and did not say which boot reason is which: bit 0 software reset, bit 1 power key.
- **Peripheral registers.** Each name is backed by its use: `ICU_GENBL0` bits 3 and 13 match the bits `isr_groupbl0_sci_err` tests, and `adc_init` writes sampling registers for exactly the channels read (unit 0: 1–7, unit 1: 0 and 3). The addresses match the RX65N register map from memory; no manual was opened.
- **`g_section_addr_tbl`.** All 13 values are region edges found elsewhere. That the linker operators `__sectop`/`__secend` made the table is I; no code reference was found.
- **`sci1_poll_text_tx`.** Its transmit-complete half is live. Its text half has no trigger: no code sets 0x397A6 bit 2 or writes 0x37DAE.
- **APO timer** counts seconds: half hours × 1800, decremented at 1 Hz. The warning at 0xB4 comes 3 minutes before power-off.

**What is still unknown:** the purpose of the text at 0x37DAE and the true size of the buffer (at most 0x180 bytes, the next referenced RAM is 0x37F2E). A computed store could have been missed in the search.

## Proposed edits elsewhere

"comment" edits replace only the quoted part.

| File | Where | Old | New |
|---|---|---|---|
| `annotations/main/main_rE.tsv` | fffb0884, comment | `bt_key_menu` | `bt_dev_list_toggle_actions` |
| `annotations/main/main_rA.tsv` | fff8e339, comment | `tone-search bit 0x30506.0` | `weather-alert tone bit 0x30506.0` |
| `annotations/main/main_gui_types.spec` | enum `sql_mode_word_t` | `SQL_WORD_OVERRIDE     0x100` | `SQL_WORD_WX_ALERT     0x100` |
| `annotations/main/main_types.spec` | `tone_dec_t` +0x00 | `full-period upper limit P + P/100` | `upper limit P + P/100 for the mean of two periods` |
| `annotations/main/main_types.spec` | `tone_dec_t` +0x02 | `half-period upper limit P + P/8` | `single-period upper limit P + P/8` |
| `annotations/main/main_types.spec` | `tone_dec_t` +0x04 | `full-period lower limit P - P/100` | `lower limit P - P/100 for the mean of two periods` |
| `annotations/main/main_types.spec` | `tone_dec_t` +0x06 | `half-period lower limit P - P/8` | `single-period lower limit P - P/8` |
| `docs/notes/link_protocol.md` | line 321 | ``\| `FUN_fffa6878` \| `link_frames_init_flag2` \| I \|`` | ``\| `FUN_fffa6878` \| `link_frames_init_all_on` \| C \|`` |
| `docs/notes/link_protocol.md` | line 346 | ``\| `FUN_fffad7fb` \| `sci1_poll_text_tx` \| I \|`` | ``\| `FUN_fffad7fb` \| `sci1_poll_text_tx` \| C \|`` |
| `docs/notes/main_rF.md` | line 12 | `` `bt_key_menu` fffb44dc `` | `` `bt_dev_list_toggle_actions` fffb44dc `` |
| `docs/notes/main_rF.md` | line 30 | `for one half period` | `for one single period` |
| `docs/notes/main_rF.md` | section 2, DCS | `(the meaning of the rotations is **I**)` | `(rotated right by 0, 8 and 16 of 23 bits, **C**)` |
| `docs/notes/main_rF.md` | section 2, `tone_dec_aux_*` | `(bell, pager or PR-frequency style).` | `(1050 Hz weather alert, JR FREQ, PR FREQ).` |
| `docs/notes/main_rF.md` | section 2, next line | `Its role is **I**.` | `See open_QF.md §2. **C**` |
| `docs/writeup/03-main-subsystems.md` | line 99 | `window ±1 % for the full period, ±12.5 % for a half period` | `window ±12.5 % for each period, ±1 % for the mean of two` |
| `docs/writeup/03-main-subsystems.md` | line 100 | `**C** (code), **I** (meaning of the rotations)` | `**C** (rotated right by 0, 8 and 16 bits)` |
| `docs/writeup/03-main-subsystems.md` | line 103 | ``bell, pager, PR frequency: `tone_dec_aux_*` \| **I**`` | ``PR FREQ, JR FREQ (2280 Hz), weather alert (1050 Hz): `tone_dec_aux_*` \| **C**`` |

`docs/notes/README.md` needs a line for this file.

## New open questions

1. What is the text at 0x37DAE for, and was its trigger 0x397A6 bit 2 removed from this version?
2. Does the all-pixels-on screen show on a real radio during a reset? `boot_soft_reset` and `boot_factory_reset` send only one frame A, while SUB accepts a pair in the order B then A (open_OI.md §2.4), so it depends on the B frame sent before it.
