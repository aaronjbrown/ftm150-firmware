# Open question 19, MAIN range D: review of the I rows of `main_rD.tsv`

Scope: the 115 `func` and 4 `global` rows tagged `I` in `annotations/main/main_rD.tsv`. Five functions belong to other jobs and were not touched: `fffa7170`, `fffa79fc`, `fffa7d91`, `fffa7df5` (status frames) and `fffa4251` (power-off trigger). That leaves 114 rows.

**Method.** Each function was read as decompiler output together with its callers and callees (`work/bundle/main/`). In addition, the call targets and RAM references of all 110 functions were extracted from `disasm.asm` and compared with the comment. Full instruction-level reading was done only where it decides the verdict: `fffa204c`, `fffa20b3`, `fffa2208`, `fffa2214`, `fffa2223`, `fffa24a4`, `fffa500f`, `fffa6545`, `fffa6639`, `fffa97b4`, and parts of `fffa32cc`, `fffa47d7`, `fffa562e`, `fffa583e`, `fffa9b00`, `fffab236`. ROM tables (fff85ac8, fff85b38, fff85b4c, fff85b60, fff85bb8, fff85bc4, fff85bd0, labels fff81e71) were read from the image. "No writer" below means no direct reference in the disassembly; indirect writes were not excluded.

## Counts

| | Rows |
|---|---|
| Promoted to C, name kept | 102 (98 functions, 4 globals) |
| Promoted to C with a new name | 10 |
| Left I, comment improved | 2 (`fffa2442`, `fffa9b00`) |
| Not in this job | 5 |

"C" here means that the code shows what the function does. It does not mean a role was checked on a radio.

## Renames

| Address | Old | New | Evidence |
|---|---|---|---|
| fffa22bc | `txrx_ptt_change_sequence` | `txrx_ptt_release_sequence` | `txrx_ptt_event` calls it when the PTT request 0x397A2.7 is clear; the other caller is `tx_off_restore_rx`; it calls `txrx_tx_end_restore` |
| fffa23e6 | `ui_dualwatch_cancel` | `txrx_ptt_swap_cancel` | acts only on 0x3983C.4, which is set by the PTT-swap paths (`key_fn_swap_ptt`, `ptt_ext_press`); swaps the main band back |
| fffa2a77 | `ui_toggle_band_function` | `dial_fast_step_toggle` | toggles working +0xB bit4 (1 MHz step, used by `vfo_calc_dial_step`) or bit0 (10-channel step, used by the memory step) |
| fffa500f | `scan_tick_pms_list` | `scope_sweep_step` | runs when the non-main band has flags4.0, which is AUX_REC (scope/PMG sweep), not PMS; steps `scope_cur_ch` 0x3058A |
| fffa5ff7 | `pms_refresh_other_band` | `scope_refresh_other_band` | tests flags4.0 of the other band, then `scope_start_mem` + `band_retune_cur` there |
| fffa6545 | `pmg_mode_enter_from_home` | `band_return_to_mem_or_pmg` | fffa6558: flags3.7 set -> `pmg_mode_enter`, clear -> `band_enter_mem_mode`; also used when leaving WX |
| fffa6639 | `band_to_memory_both` | `band_to_memory_cur` | fffa663f-fffa6649: two exclusive branches, each ending in RTS |
| fffa92d9 | `disp_build_variant_entry` | `disp_build_direct_entry` | draws 3 or 6 digits of `g_entry_buf`; SUB titles the screen "MEMORY CH" / "FREQUENCY" |
| fffab2fa | `disp_put_mem_number` | `disp_put_mem_empty` | called only when working +0xB bit6 (no usable memory) is set; writes eight '-' and blank digits |
| fffab768 | `disp_scan_icon` | `disp_freq_dot` | SUB draws bit3 of page 1 +8/+9 as the decimal point |

## Comments that were wrong and are now corrected

| Address | Was | Now | Evidence |
|---|---|---|---|
| fffa295f, fffa2866, fffa6566, fffa66dc, fffa67ed | flags4 bit0 called "PMS" | AUX_REC: this band runs the scope or PMG sweep | the bit gates `scope_start_mem`, `scope_save_band_state`, `scope_exit`; PMS limits are bit3 |
| fffa20b3 | "probably PTT/TX request" | PTT event, press and release | sole setter fff943e0; 0x397A2.7 selects `tx_start` or the release sequence |
| fffa280a, fffa2821, fffa2838, fffa284f | read as bands A and B | key sources: A = front mic/panel, B = rear mic | setters fff92d22/fff92fa2 and fff930bf/fff93308; hold bits from `mic_key_repeat_tick` |
| fffa9e83 | 0x3983C.7 "dual watch" | key lock icon | bit7 of `key_state`; frame A +2 bit6 |
| fffa9b00 | list of cumulative masks | one-hot test of nine key bits | fffa9b00 onward; tables fff81cc3/fff81de1 |
| fffa97b4 | the id always goes to frame B +2 | the id goes to 0x393E4; frame B +2 and the key-guide call only when bit7 is set | fffa9937-fffa99c2 |
| fffa99c4, fffa99da, fffa99f0, fffa9a12 | screen ids 1-4 | ids 0x81-0x84 | same branch, index id & 0x7F |
| fffab11d | icon at +0x1C | icon at +0x1D (+0x1C and +0x1E are zeroed) | stores to 0x36ABD / 0x36ABE |
| fffa4b1a, fffa4c26 | "band-edge handling" | shift, recentre or restart of the scope on the other band | callees `scope_shift_one`, `scope_shift_page`, `scope_recenter`, `scope_start_mem` |
| fffa47d7 | not mentioned | clears MEM_RECALL of the *other* band | fffa48cf-fffa48d9: band A selected -> BCLR #4 of 0x39846, else 0x39836 |
| fffa6043 | origin of 0xFE unknown | written by `scope_key_long` (fff9d1ce) into the pending record | reference search on 0x3974A |

## Rows left I

- `fffa2442` `dial_evt_393fd_handler`. **Verdict:** I. **Evidence:** the body clears 0x393FD.7 and calls `dial_on_rotate` if 0x39743 is not zero. **What is still unknown:** no direct reference sets bit 7 of 0x393FD, and 0x39743 has only this one reader and no writer, so the path looks unused. An indirect writer, or a proof that there is none, would settle it.
- `fffa9b00` `key_decode_sub_frame`. **Verdict:** I. **Evidence:** the decoding into key codes is clear. **What is still unknown:** which physical key each of the nine bits is. The SUB code that fills those bytes, or one key-press capture, would settle it.

## Proposed edits

Rename in other files (old -> new):

- `annotations/main/functions.tsv` lines for the ten addresses above, column `name`: old -> new as in the rename table (lines 775, 777, 791, 855, 885, 893, 895, 922, 952, 955). Skip this if the file is regenerated by the rebuild.
- `annotations/main/main_ui_flags.tsv | 397a6 | comment | tx_inhibit_reject/txrx_ptt_change_sequence clear | tx_inhibit_reject/txrx_ptt_release_sequence clear`
- `annotations/main/main_vMA.tsv | 38086 | comment | tx_mod_off, txrx_ptt_change_sequence, pccmd_33_handler | tx_mod_off, txrx_ptt_release_sequence, pccmd_33_handler`
- `annotations/main/main_vMA.tsv | 39a98 | comment | pmg_find_dup_freq, scan_tick_pms_list | pmg_find_dup_freq, scope_sweep_step`
- `annotations/main/main_band_evt.tsv | 3056f | comment | band A UI activity timer 0x3c (ui_activity_a, ui_toggle_band_function) | band A fast-step timeout 0x3c (ui_activity_a, dial_fast_step_toggle); on expiry clears bits 0/2/4 of working +0xB`
- `annotations/main/main_types.spec`, line 195: old `cleared by ui_dualwatch_cancel, link_tick`; new `cleared by txrx_ptt_swap_cancel, link_tick`
- `annotations/sub/sub_vSB.spec`, line 3 comment: old `disp_put_mem_number,`; new `disp_put_mem_empty,`
- `annotations/sub/sub_vSB.spec`, line 28: old `(0x46 from disp_put_mem_number)`; new `(0x46 from disp_put_mem_empty)`
- `annotations/sub/sub_vSB.spec`, line 39: old `I  MAIN disp_scan_icon (blink copy only when not scanning); SUB draws it as the decimal dot`; new `C  decimal point (MAIN disp_freq_dot; blinks while scanning)`. The enum member `SB_MOD_SCAN_DOT` can stay.
- `docs/notes/sub_vSB.md`, line 7: old `disp_put_mem_number`; new `disp_put_mem_empty`

Types, `annotations/main/main_types.spec` lines 108-109 (working record +0xB):

- old `WK_SCAN_HOLD_2    0x04 ?  cleared with bit 4 when a dual-watch scan stops (& 0xEB)`; new `WK_STEP_5MHZ      0x04 I  5 MHz dial step (vfo_calc_dial_step: multiplier x 5; disp_freq_digits blanks the kHz digits)`
- old `WK_SCAN_HOLD_4    0x10 ?  see bit 2`; new `WK_STEP_1MHZ      0x10 C  1 MHz dial step (dial_fast_step_toggle, vfo_calc_dial_step)`
- add `WK_STEP_10CH      0x01 C  memory step of 10 channels (dial_fast_step_toggle)` and `WK_NO_MEMORY      0x40 C  no usable memory (set in mem_band_step, shown by disp_put_mem_empty)`. Neither bit has a member in the enum today.

Other rows and docs:

- `annotations/main/main_rA.tsv | fff8dd2f | name | tx_set_power_level | tx_set_deviation`, and comment: old `TX power: EE cal`; new `TX deviation: EE cal`; also old `halved if 0x304f8.5 (low power)`; new `halved if 0x304f8.5 (MODE_NARROW)`. **I**, strong: the two calibration bytes are the ones the adjust screen labels DEVIATION (`fffa5b5d`), the value is halved for narrow FM, and 9600 bps data gets fixed values. If accepted, `g_dac_txpwr_want`, `g_txpwr_trim_vhf_tbl`, `g_txpwr_trim_uhf_tbl` and the comments that quote the old name need the same correction (`main_rA.tsv` fff8b8f1, `main_ui_flags.tsv` 397a8, `main_vMA.tsv` 3807e, `main_vMB.tsv` fff80759 and fff80781, `docs/notes/main_rA.md`, `main_vMC.md`, `open_OA.md`).
- `docs/notes/main_rD.md` §4, first item: replace with "- `txrx_ptt_event` (fffa20b3) handles PTT press and release: 0x397A2.7 set -> `tx_start`, clear -> `txrx_ptt_release_sequence` (`docs/notes/open_QD.md`). **C**"
- `docs/notes/main_rD.md` §4, second item: replace with "- The frame-B key-guide layouts are the pages with screen id 0x81-0x84 (`docs/notes/open_QD.md`). **C** The role of `disp_build_frame_b_scope` is covered by another note."
- `docs/notes/main_rD.md` §2: old `0x0A/0x1A (scan-limit flags3.5) or 0x02+2·bank/0x12+2·bank (flags3.6)`; new `0x0A/0x1A (M-GRP mode, flags3.5) or 0x02+2·bank/0x12+2·bank (band select, flags3.6)`
- `docs/open-questions.md` line 181: old `(the worst are MAIN range A, 113 of 194, and range D, 115 of 195)`; new `(the worst is MAIN range A, 113 of 194; range D was reviewed in notes/open_QD.md and has 7 of 195 left, 5 of them covered by other questions)`

## New open items

- `fff8dd2f`: confirm that serial DAC channel 1 is the deviation control and find the real TX power DAC (above).
- `adj_item10_adc_offset_nop` (fffa5962, tagged C) has a doubtful name: the label ADCOFFSET is shown for item 0 when 0x39443 == 2, and items above 9 are not drawn. The address is only an RTS.
