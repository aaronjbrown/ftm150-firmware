# QA: names tagged I in MAIN range A

Scope: question 19 for `annotations/main/main_rA.tsv`, 113 `func` and 36 `global` rows tagged I. Every row was read in `work/bundle/main/decomp.c` with its callers and callees; band A/B twins were compared by a normalised disassembly diff; port, bit and table claims were checked in `disasm.asm` or the ROM.

**Verdict: resolved for the rows in scope, except those listed as left. (C)**

| | func | global | total |
|---|---|---|---|
| Promoted to C | 96 | 36 | 132 |
| Corrected, still I | 6 | 0 | 6 |
| Left unchanged at I (owned by another job) | 11 | 0 | 11 |
| Total | 113 | 36 | 149 |

Of the promoted and corrected rows, 26 were also renamed. "All writers/readers" statements were checked by direct references in the disassembly and by base-register offsets shown as `ref`; a write through a computed pointer that the listing does not resolve could still be missed.

## 1. Renames

**Evidence** is in the last column; the full text is in each row's comment.

| Address | Old | New | Conf. | Evidence |
|---|---|---|---|---|
| `fff8988e` | `band_retune_rf_only` | `band_retune_keep_tone` | C | path is rf_path_update_flagged fff8b572 -> rf_path_select -> pll_tune, so the PLL is retuned; what is skipped is the tone-decoder reset (0x39793.7/.6) |
| `fff898dc` | `band_retune_rf_only_fix` | `band_retune_keep_tone_fix` | C | as above, plus vfo_fix_subkhz_digit and band_eval_rx_inhibit |
| `fff8b88e` | `rf_tx_line_update` | `rf_clock_shift_line_update` | C | P00 follows rec +0xA bit7 (0x304fe/0x3050e), the CLOCK TYPE setting written by menu fffb2e6d; it is high on TX |
| `fff8c8f7` | `scope_get_hold_value` | `pmg_get_hold_time` | C | ROM fff85556 {50,110,210,410,610} indexed by g_settings_blk[0x44], the PMG HOLD setting (menu fffb2657) |
| `fff8d8e2` | `tone_a_decode_check` | `tone_a_pager_check` | C | returns at once unless 0x30506.7 (pager); uses the two PAGER CODE settings 0x52/0x53 (menu fffb39a2) |
| `fff8d9f7` | `tone_b_decode_check` | `tone_b_pager_check` | C | band B twin (normalised disassembly diff differs only in addresses and bits) |
| `fff8e1a1` | `band_flag7_clear` | `dual_rx_stop` | C | clears BAND_FLAG2_DUAL_RX; caller is menu DUAL RECEIVE MODE fffb3bf1 |
| `fff8e206` | `band_flag7_set` | `dual_rx_start` | C | sets BAND_FLAG2_DUAL_RX; same caller |
| `fff8e339` | `band_stop_special_a` | `scan_flag_stop_a` | C | clears BAND_FLAG2_SCAN 0x39834.2 and tone search 0x30506.0; reached from scan_stop fffa3a6d |
| `fff8e379` | `band_stop_special_b` | `scan_flag_stop_b` | C | band B twin |
| `fff8f894` | `mem_find_first_used` | `mem_scan_list_empty` | C | returns 1 when nothing was found (fff8f8f9..fff8f900); callers fffa3b2f/fffa3a7e show "No Memory" on 1 |
| `fff8fba0` | `audio_spk_mute_a_tx` | `data_busy_set_a_tx` | I | PE3 is gated by the DATA band flag, low while that band is busy or in TX, high when idle |
| `fff8fbc1` | `audio_spk_mute_b_tx` | `data_busy_set_b_tx` | I | PE3 is gated by the DATA band flag, low while that band is busy or in TX, high when idle |
| `fff8fbe2` | `audio_spk_mute_a` | `data_busy_set_a` | I | PE3 is gated by the DATA band flag, low while that band is busy or in TX, high when idle |
| `fff8fc03` | `audio_spk_mute_b` | `data_busy_set_b` | I | PE3 is gated by the DATA band flag, low while that band is busy or in TX, high when idle |
| `fff8fc2c` | `audio_spk_unmute_a` | `data_busy_clear_a` | I | PE3 is gated by the DATA band flag, low while that band is busy or in TX, high when idle |
| `fff8fc4d` | `audio_spk_unmute_b` | `data_busy_clear_b` | I | PE3 is gated by the DATA band flag, low while that band is busy or in TX, high when idle |
| `fff8fc6e` | `audio_spk_route_select` | `data_rx_select` | C | PE4 = 1 exactly when the data band is on receiver 1 |
| `fff8fcb2` | `audio_cfg_speaker_mode` | `data_band_cfg_flags` | C | switch on g_data_band 0x397f8 (MAIN/SUB/A FIX/B FIX, labels fff84cd7), called by menu_data_band_change fffb3d4c |
| `30502` | `g_bs_jump_class_a` | `g_rf_hw_state_a` | C | field is rf_hw_state in vfo_working_t; value 4 is also set when RF lines change, 5 after TX/inhibit/boot |
| `30512` | `g_bs_jump_class_b` | `g_rf_hw_state_b` | C | band B twin |
| `397a3` | `g_spk_route_flags` | `g_data_band_flags` | C | written by fff8fcb2 from the DATA BAND setting; also selects the band keyed by ptt_ext_press fff93377 |
| `39aba` | `g_scope_tmr_a` | `g_pmg_refresh_timer` | C | shared by both bands: loaded and counted in rx_a_idle_tick and rx_b_idle_tick, raises PEV_REFRESH_A/B |
| `39abc` | `g_scope_tmr_b` | `g_pmg_select_timer` | C | shared by both bands: raises PEV_SELECT_A/B |
| `39acc` | `g_scope_hold_vals` | `g_pmg_hold_timers` | C | loaded from pmg_get_hold_time; loop in fff9216f runs over index 0..4 |
| `3982d` | `g_scan_resume_sel_b` | `g_dual_rx_interval_b` | C | EE 0xDB, index into fff807f1 in fff8e261; twin of g_dual_rx_interval_a 0x3981d |

Prototype changes: `fff8c8f7` is `ushort pmg_get_hold_time(void)` and `fff8f894` is `char mem_scan_list_empty(void)`; both read no argument register. `39acc` is now `word[5]` (0x39acc..0x39ad5).

## 2. Corrections of meaning (name kept)

| Address | Old claim | Corrected | Evidence |
|---|---|---|---|
| fff89275, fff89319 | "undoes shift" | the record is reloaded; the shift is applied only if MODE_REVERSE (0x304f8.3) | call to fff871ad guarded by bit3 |
| fff894f7 | PC packet bytes are tone/step/mode | [5] TX power, [6] SQL type, [7] CTCSS/DCS index, [8] mode | field writes in fff894f7 |
| fff87998 | table fff80513 | tables fff8052e (AIR) and fff8057e (others) | ROM tables read by index |
| fff8b939 | settle period always from fff8074d | period 1; fff8074d only while a PMG/scope sweep runs | branch on AUX_REC and 0x30505.1 |
| fff8b49f | no receiver mapping given | IRQ13/IRQ10 or IRQ5/IRQ7 chosen by receiver, not by band | g_sys_flags.5 XOR 0x39796.3 |
| fff8903a | skipped channels always skipped | skip marks and wrap apply only while scanning | tests of 0x39834.2 |
| fff8b70a | not mentioned | at 500 MHz and above it returns without rf_path_finish_rx | fff8b72d..fff8b744 |
| fff86ce2 | result indexes "PLL settle" tables | fff80753 is 120 in all six entries, so the class has no effect there | ROM fff80753 |
| fff8d76e | "tone burst / mod change" | re-applies RF power MED/HIGH, so thermal foldback takes effect during an over | calls fff8e008 on PO level 7/10 |
| 39793, 39794 | partial bit list | all eight bits of each | fff8d8e2, fffb4d97 |

## 3. DAC channel 1 / channel 7 swap (job OJ)

`fff8dd2f` and `fff8e008` were **not changed by this job**, neither name nor comment. They stay I and still carry the old meaning. This job reached the same conclusion independently: DAC ch1 is deviation, ch7 is RF power. Evidence in addition to the adjust items (fff85b60[2]/[3], labels fff81e71):

- `fff8dfb0` passes `(tone_txpwr >> 5) & 6`, the record's TX power field, as the mode argument of `fff8e008`, so H/M/L = 0/2/4.
- `fff8e008` lowers the mode by `g_pa_temp_state` (set by the PA thermistor poll fff93905) and then sets the meter to 10/7/3. The names `tx_mod_state_3/7/10` are therefore PO meter levels.
- `fff8dd2f` halves its result for MODE_NARROW (0x304f8.5) and uses fixed values 0x8A/0xB3 for 9600 bps data. Both fit deviation, not power.

Rows in this file whose comment still relies on the old meaning, for OJ: `fff8dd2f`, `fff8dfb0`, `fff8e008`, `fff8e11e`, `fff8e153`, `fff8e159`, `fff8e15f`, `fff8e165`, `fff8d81b`. Rows edited here (`fff8b8f1`, `fff8b88e`, `fff8d526`, `fff8d76e`) use the corrected meaning and cite addresses, so they need no change after the rename.

## 4. Left at I

- PLL programming (OG): `fff89d46`, `fff89e71`, `fff8a0db`, `fff8a130`.
- Band limits (OH): `fff88443`, `fff884ba`, `fff88517`, `fff88615`.
- Power-off trigger (OE): `fff8f9ab`. Note for OE: `mem_scan_list_empty` fff8f894 stops at 999 and its candidate never equals 999, so the `pwr_off_sequence` branch is not reachable from that caller.
- DAC swap (OJ): `fff8dd2f`, `fff8e008`.

## What is still unknown

- Whether PE3 is the busy/squelch output of the data connector. The gating and levels are shown by the code; the pin's role is not. A schematic or a measurement of the connector while a signal opens the squelch would settle the six `data_busy_*` rows.
- What P00 (clock shift) and PE4 drive in hardware, and whether DAC ch5/ch6 tune band-pass filters. The computations are C; these roles are I.
- Whether P02/PA1 are PLL lock signals. `band0_task_rx_poll` waits on them by receiver, but PA1 is also the PLL data line in `pll_write_reg`.

## Proposed edits

`docs/open-questions.md`, question 19:

- old: `(the worst are MAIN range A, 113 of 194, and range D, 115 of 195)`
- new: `(the worst is MAIN range D, 115 of 195; MAIN range A is done except 17 functions, see notes/open_QA.md)`

Table rows, `file | address | column | old | new`. Only the changed words are shown for comments:

```
annotations/main/functions.tsv | fff8988e | name | band_retune_rf_only | band_retune_keep_tone
annotations/main/functions.tsv | fff898dc | name | band_retune_rf_only_fix | band_retune_keep_tone_fix
annotations/main/functions.tsv | fff8b88e | name | rf_tx_line_update | rf_clock_shift_line_update
annotations/main/functions.tsv | fff8c8f7 | name | scope_get_hold_value | pmg_get_hold_time
annotations/main/functions.tsv | fff8d8e2 | name | tone_a_decode_check | tone_a_pager_check
annotations/main/functions.tsv | fff8d9f7 | name | tone_b_decode_check | tone_b_pager_check
annotations/main/functions.tsv | fff8e1a1 | name | band_flag7_clear | dual_rx_stop
annotations/main/functions.tsv | fff8e206 | name | band_flag7_set | dual_rx_start
annotations/main/functions.tsv | fff8e339 | name | band_stop_special_a | scan_flag_stop_a
annotations/main/functions.tsv | fff8e379 | name | band_stop_special_b | scan_flag_stop_b
annotations/main/functions.tsv | fff8f894 | name | mem_find_first_used | mem_scan_list_empty
annotations/main/functions.tsv | fff8fba0 | name | audio_spk_mute_a_tx | data_busy_set_a_tx
annotations/main/functions.tsv | fff8fbc1 | name | audio_spk_mute_b_tx | data_busy_set_b_tx
annotations/main/functions.tsv | fff8fbe2 | name | audio_spk_mute_a | data_busy_set_a
annotations/main/functions.tsv | fff8fc03 | name | audio_spk_mute_b | data_busy_set_b
annotations/main/functions.tsv | fff8fc2c | name | audio_spk_unmute_a | data_busy_clear_a
annotations/main/functions.tsv | fff8fc4d | name | audio_spk_unmute_b | data_busy_clear_b
annotations/main/functions.tsv | fff8fc6e | name | audio_spk_route_select | data_rx_select
annotations/main/functions.tsv | fff8fcb2 | name | audio_cfg_speaker_mode | data_band_cfg_flags
annotations/main/main_rA.tsv | fff8b58e | comment | rf_tx_line_update | rf_clock_shift_line_update
annotations/main/main_rA.tsv | fff8e322 | name | band_stop_special_cur | scan_flag_stop_cur
annotations/main/main_rA.tsv | fff8e322 | comment | Band A -> band_stop_special_a, else band_stop_special_b | Band A -> scan_flag_stop_a, else scan_flag_stop_b
annotations/main/main_rA.tsv | fff8fc24 | name | audio_pe3_on | data_busy_line_high
annotations/main/main_band_evt.tsv | 30598 | comment | tone_b_decode_check/reset | tone_b_pager_check, tone_b_decode_reset
annotations/main/main_vMA.tsv | 3807e | comment | rf_tx_line_update | rf_clock_shift_line_update
annotations/main/main_vMC.tsv | fff85556 | comment | scope_get_hold_value | pmg_get_hold_time
```

`annotations/main/functions.tsv` may be regenerated by the rebuild, in which case its rows need no hand edit. If the C rows `fff8e322` and `fff8fc24` are renamed, their rows there change too.

`annotations/main/main_types.spec`, words to replace in the comment of each line:

- `status_flags_d`: `audio_spk_unmute_a` -> `rx_a_on_busy sets it, rx_a_idle_tick clears it`. Bit 6 is the busy flag; `data_busy_clear_a` does not test it.
- `BAND_FLAG2_DUAL_RX`: `band_flag7_set/clear` -> `dual_rx_start/stop`
- `UIM_SEARCH_USED`: `mem_find_first_used` -> `mem_scan_list_empty`
- `RFA_RX_SWAP`: `audio_spk_route_select` -> `data_rx_select`

Notes:

- `docs/notes/main_rA.md`, old: `Speaker/audio routing (PE3/PE4), band-task substate setters | `audio_spk_*`, `audio_cfg_speaker_mode`` new: `Data band busy line and receiver select (PE3/PE4), band-task substate setters | `data_busy_*`, `data_rx_select`, `data_band_cfg_flags``
- `docs/notes/main_rA.md`, old: `Scan helpers / special-mode stop | `scan_key_start`, `scan_load_resume_a/b`, `band_stop_special_*`` new: `Dual receive and scan helpers | `dual_rx_start/stop`, `scan_key_start`, `scan_load_resume_a/b`, `scan_flag_stop_*``
- `docs/notes/main_rA.md`, old: ``tone_*_decode_check`` new: ``tone_*_pager_check``
- `docs/notes/main_rA.md`, old: `0x44 (scope hold), 0x52/0x53 (tone` new: `0x44 (PMG hold), 0x52/0x53 (pager code`
- `docs/notes/main_rA.md`, old: `0x59 (scope timer)` new: `0x59 (PMG timer)`
- `docs/notes/main_types.md`, old: ``band_stop_special_a` saves` new: ``scan_flag_stop_a` saves`
- `docs/notes/main_types.md`, old: ``g_spk_route_flags` 397A3` new: ``g_data_band_flags` 397A3`
- `docs/notes/main_types.md`, old: ``audio_spk_route_select`)` new: ``data_rx_select`)`
- `docs/notes/main_vMC.md`, old: ``scope_get_hold_value`, `tx_load_tot_timer`` new: ``pmg_get_hold_time`, `tx_load_tot_timer``

The "TX power VHF/UHF" and "modulation level" wording in `docs/notes/main_rA.md`, `main_vMA.md` and `main_vMB.md` belongs to OJ's rename. No writeup chapter was found to be wrong because of this work.

## New open items

1. **Timer rate names.** `timers_tick_40hz` fff92168 and `timers_countdown_40hz` fff9216f appear to run at 20 Hz: `tick_soft_timers` raises TKS_TICK_20 on every 4th 80 Hz tick, and the setting labels agree (scan resume 20/60/100 = 1/3/5 s, dual receive interval 10 = 0.5 s). Proposed names `timers_tick_20hz` and `timers_countdown_20hz`. **C** for the tick division, **I** for the 80 Hz base, which was not measured.
2. **Question 11, X-RPT.** `rx_a_on_busy`/`rx_b_on_busy` with 0x39843.6 set, different VFO bands, and the other band on 144 or 430 call `tx_start` on the other band. That is what a cross-band repeater does, and it supports the X-RPT reading of `BAND_FLAG1_SINGLE_BAND`. **I** for the name of the mode, **C** for the behaviour (fff8cdb7, fff8d38f).
3. **`tx_mod_off` in `rf_path_tx_common`.** With ch7 as RF power, fff8b8f1 switches RF power off while the PLL and lines settle, and `band0_task_tx` raises it later. OJ may want this ordering in the TX chapter.
