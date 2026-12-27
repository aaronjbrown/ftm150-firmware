# Open items, job QB: `I` rows of MAIN range B

*Source: docs/open-questions.md §19. Inputs: `work/bundle/main` and `work/bundle/sub` (disassembly first, decompiler second) and the big-endian MAIN ROM image. All addresses are MAIN unless marked SUB.*

## Counts

| Table | `I` rows at start | Promoted to C | Left at I | Renamed (included in Promoted) |
|---|---|---|---|---|
| `annotations/main/main_rB.tsv`, func | 55 | 53 | 2 | 16 |
| `annotations/main/main_rB.tsv`, global | 11 | 10 | 1 | 4 |
| **Total** | **66** | **63** | **3** | **20** |

`C` covers what the code does: its conditions, the state it writes and its callers. Where a comment also gives a meaning that is only reasoned, the comment says so. "Dead" below means that no producer was found in V01.03, not that the code cannot run.

## 1. Renames

**Verdict:** resolved (C).

| Address | Old | New | Evidence |
|---|---|---|---|
| fff90e03 | `periph_c1xxx_init` | `mtu8_clkout_init` | the 0xC16xx block is MTU8; TIORH 0x30 toggles MTIOC8B every 12 counts, 2 MHz on PD4 |
| fff9128c | `dtmf_key_tone` | `snd_locked_key_tone` | state 0x10 makes `snd_tone_delayed_start` (fff9177c) call `snd_tone_on`, a single tone, not `snd_dtmf_tone_on`; both callers (fff9a949, fff9b474) are reached only with LOCK on |
| fff93a88 | `vox_update_from_link` | `ptt_update_from_link` | link byte 8 carries the front-mic PTT (bit0, SUB P24), the headset +HFPHUNG report (bit2) and the headset VOX (bit3), so VOX is one of three sources |
| fff93e2b | `ptt_press_stop_scan` | `ptt_press_close_memlist` | fffa0b85 is `memlist_exit`; it does not stop a scan |
| fff93e33 | `ptt_press_clear_3956e` | `ptt_press_clear_evt6_latch` | clears 0x3956E.0, which only `bt_evt6_set_vox_latch` sets |
| fff93e52 | `ptt_press_exit_mode_a1` | `ptt_press_exit_dent_screen` | 0x397A1.1 is set by `dent_start` (menu item KEYPAD) |
| fff93e85 | `ptt_press_exit_mode_9c` | `ptt_press_exit_direct_entry` | 0x3979C.1 is set by `vfo_direct_entry` and `mem_direct_entry` |
| fff93eae | `ptt_press_band_op` | `ptt_press_stop_band_scan` | fff8e322 is `scan_flag_stop_cur`, reached with BAND_FLAG2_SCAN set |
| fff93ecd | `ptt_press_if_9552` | `ptt_press_in_popup` | reached while a popup is drawn; 0x39552 is the timed-message counter |
| fff943b0 | `txrx_ptt_abort` | `txrx_dcs_tail_start` | sets 0x39799.7; `isr_tpu3_tgi3a` then sends the DCS turn-off (fffb5640) and clears the bit (fffb5a04). It is the normal end of a DCS transmission |
| fff956e7 | `audio_path_tx_mode_a8` | `audio_path_tx_ext_ptt` | 0x397A8.5 means that the PORT7.5 line keyed TX |
| fff96103, fff96145 | `sql_override_a/b` | `band_a/b_scan_active` | true for scan, tone search and the Home look in dual watch; it opens no squelch |
| fff9651b | `clk_init_module_a16` | `adc1_init_adsam` | MSTPCRA bit16 is S12AD1; the function writes ADSAMPR and ADSAM |
| fff96848 | `band_set_hold_16` | `band_start_redraw_delay` | the only reader of the counter redraws when it reaches 0 |
| fff98fe2 | `ram_clear_303c8` | `bt_dev_list_fill_ff` | 0x303C8 is `g_bt_dev_list`; `bt_dev_list_clear` (fffb06df) is a second function with the same effect |
| 39802, 39803 | `g_vol_a_alt`, `g_vol_b_alt` | `g_vol_a_bt`, `g_vol_b_bt` | used only in main state 3 (Bluetooth connected) with BT AUDIO = AUTO |
| 3956e | `g_vox_flags` | `g_sub_ptt_flags` | see `ptt_update_from_link` |
| 39520 | `g_vox_hold` | `g_bt_audio_hold_timer` | set only by `audio_activity_hold`, whose callers all need Bluetooth connected |

## 2. Corrections and findings

- **P-key labels confirm two functions (C).** The label table at fff85056 has 12 characters per entry, index = code − 0xDC. 0xDD is "2nd PTT" (`key_fn_swap_ptt`) and 0xE3 is "SQL OFF" (`key_fn_moni_or_dtmf`, `key_fn_toggle_monitor`).
- **Key codes 0x91–0xA1 and 0xA5 have no producer (C for V01.03).** They are absent from the code table fff81de1, from the literals in `key_decode_sub_frame` and from the ladder table fff8080d. `mic_front_key_91` and `mic_front_key_a5` are therefore dead. `mic_rear_key_other` is in the same position.
- **PA temperature uses AN100 and the supply uses AN103 (C).** `adc1_read` masks 1 and 8; the old comments said AN000 and AN003. Both `pa_temp_poll` and the C row `pwr_supply_voltage_poll` (fff9370a) are corrected.
- **`g_supply_volt` is in 0.1 V units (C).** The factor is 0x8A (138), and adjust item 8 is labelled "-BATTERY-" with "13.8V P3KEY" (fff81ecb, fff81f16). `adj_store_measurement` stores the reference in ee_block2[0x2E].
- **`audio_activity_hold` is inert by default (C).** It needs 0x3983C.0. That bit is 0 in all three ROM default blocks (fff81f8a, fff81fea, fff8204a), and no code other than the state-block load sets it.
- **Boot seeds the voice-unit busy flag the wrong way round (C).** The debounce sets 0x397AA.5 when PORT8.7 is high (fff92c39); the boot code at fff900ca sets it when the pin is low. The debounce overrides the seed after two equal samples.
- **`audio_speaker_mute` waits 0x3C, not 0x39** (fff95c9a, fff95cd9).
- **`meter_cal_ptr_rx1/rx2` return a pointer in R1 (C).** Both now have the prototype `uchar *…(void)`; the callers store R1 at fff94b01, fff94b07, fff94bbc and fff94bc2. The row for rx1 was already C, only its type and comment changed.

## 3. Rows left at I

- **`fan_on` fff93a4c, `fan_off` fff93a67, `g_fan_hold` 39556.** PORTA.3 is on when the PA is hot or after 5 s of TX, with a 2 s minimum hold. This fits a fan, but no string, menu or register names the load. The schematic or a measurement on the pin would settle it.

## 4. Meanings still reasoned inside C rows

- PD4 (2 MHz) as the ADC MCLK; P0.2/PA.1 as PLL lock detect; PORTB.6 as an external speaker jack switch; the connector pin of the data PTT PORT7.5; PD3=1/PD6=0 as receiver audio to the modulator. Each needs the schematic.
- The +HFPHUNG report as a headset button press (see open_QS2.md).
- The purpose of PORTA.7 in `audio_speaker_mute` and of the latch 0x3956E.0.

## Proposed edits

`file | address | column | old | new`. "Replace X with Y" means the word only, the rest of the text stays.

| File | Address or line | Column | Old | New |
|---|---|---|---|---|
| `annotations/main/main_vMA.tsv` | c1280, c1600, c1601, c1602, c1603, c1606, c1608 | comment | `periph_c1xxx_init` | `mtu8_clkout_init` |
| `annotations/main/main_vMA.tsv` | 89163, 8916e | comment | `clk_init_module_a16` | `adc1_init_adsam` |
| `annotations/main/main_band_evt.tsv` | 30593, 305a3 | comment | `band_set_hold_16` | `band_start_redraw_delay` |
| `annotations/main/main_rD.tsv` | fffa2eae, fffa2ec1 | comment | `band_set_hold_16` | `band_start_redraw_delay` |
| `annotations/main/main_timers_popup.tsv` | 39799 | comment | `bit7 PTT aborted (set txrx_ptt_abort fff943be` | `bit7 DCS turn-off tail (set txrx_dcs_tail_start fff943be` |
| `annotations/main/main_timers_popup.tsv` | 3951f | comment | `vox_update_from_link` | `ptt_update_from_link` |
| `annotations/main/main_ui_flags.tsv` | 397a6 | comment | `vox_update_from_link` | `ptt_update_from_link` |
| `annotations/main/main_ui_flags.tsv` | 397b5 | comment | `sql_override_a/b` | `band_a/b_scan_active` |
| `annotations/main/main_types.spec` | line 545 | field, confidence | `vol_a_alt       I  EE 0xB0` | `vol_a_bt        C  EE 0xB0` |
| `annotations/main/main_types.spec` | line 546 | field, confidence | `vol_b_alt       I  EE 0xB1` | `vol_b_bt        C  EE 0xB1` |
| `annotations/main/main_types.spec` | lines 554, 555 | confidence | `vol_a … I`, `vol_b … I` | `C` |
| `annotations/main/main_types.spec` | `KEYST_PTT_SWAPPED` | confidence | `I` | `C` |
| `annotations/main/main_types.spec` | `TKF_MONITOR_10` | confidence, text | `I  monitor toggle state (key_fn_toggle_monitor; mic key scan clears)` | `C  SQL OFF key held (key_fn_toggle_monitor; mic key scan clears on release)` |
| `annotations/main/main_types.spec` | `TKF_MONITOR_20` | confidence, text | `I  monitor toggle state (key_fn_toggle_monitor)` | `C  SQL OFF latched (key_fn_toggle_monitor toggles)` |
| `annotations/main/main_types.spec` | `TKF_MONI_TONE` | confidence, text | `I  MONI/DTMF key tone active (key_fn_moni_or_dtmf sets, snd_beep_stop clears)` | `C  DTMF memory playing from the menu (key_fn_moni_or_dtmf sets, snd_beep_stop clears)` |
| `annotations/sub/sub_rS2.tsv` | ffe6e8f0, ffe6e934 | comment | `vox_update_from_link` | `ptt_update_from_link` |
| `docs/notes/main_rB.md` | line 13 | text | `periph_c1xxx_init` | `mtu8_clkout_init` |
| `docs/notes/main_rB.md` | line 18 | text | `vox_update_from_link` | `ptt_update_from_link` |

The older job notes open_OA.md:228, open_OC.md:72 and 81, open_OF.md:93, open_OG.md:55, open_OK.md:18, open_QF.md:38, open_QS2.md:27 and main_vMA.md:32 also use old names. They are records of past jobs, so whether to update them is the coordinator's choice.

## New open items

- 0x3956E.0: `bt_evt6_set_vox_latch` (fffb02bc) sets it on Bluetooth event 6, and the next dial, key or PTT press is spent on clearing it. SUB V01.02 has no writer of that event, so the purpose is unknown.
- `bt_dev_list_fill_ff` (fff98fe2) and `bt_dev_list_clear` (fffb06df) are duplicate code; no difference in effect was found.
