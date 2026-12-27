# Open items, work list QT (program `main`): timers and state variables

*Scope: question 19 for the `I` rows of `main_timers_popup.tsv` (54), `main_band_evt.tsv` (53), `main_ui_flags.tsv` (24) and `main_state_flags.tsv` (6). All addresses are MAIN.*

**Verdict: resolved (C) for all 137 rows.** 137 rows promoted from `I` to `C`, 26 of them renamed because the old name was wrong or misleading, 0 left at `I`. No `type` value needed changing: every row outside a struct is accessed as a byte (words for `g_edit_layout` and the CTCSS windows), and rows inside a struct keep the empty type. Where one detail of a promoted row is still a guess, the comment says so (`g_pb6_state`).

**How the writers and readers were found.** Every operand in `work/bundle/main/disasm.asm` that Ghidra resolved, plus a second pass that tracks base registers through each function and resolves base + displacement, `[Rn,Rm]` and `ADD g_band_ofs` forms. Per-band variables were also searched in `work/bundle/main/decomp.c` as `(&x)[g_band_ofs]`. Bulk accesses are known and not counted as uses: `settings_state_defaults` writes 0x397F3-0x39851, and the state block is loaded and saved as EE 0x80-0xFF. A pointer computed in one function and used in another would be missed. This matters only for rows that say "no reader found" or "no writer found".

## 1. Tick infrastructure

**Verdict:** resolved, C. **The functions named `40hz` run at 20 Hz and `tick_8hz` runs at 4 Hz.**

**Evidence**

- Clock: `clk_init` fff963be writes SCKCR = 0x22C22222 and SCKCR3 = 0x400, `clk_start_pll` fff964a2 writes PLLCR = 0x1700 (x12). With the 16 MHz crystal (`notes/main_core.md`) PCLK is 48 MHz.
- `tpu_init` fff90ce8: TPU1 TCR 0x22 (PCLK/16), TGRA 37499 = **12.5 ms**; TPU2 TCR 0x22, TGRA 1499 = **0.5 ms**; TPU3 TCR 0x20 (PCLK/1), TGRA 2879 = **60 us**.
- `isr_tpu1_tgi1a` fff916c6 calls `tick_soft_timers` fff918d7 every 12.5 ms. That function toggles 0x39796 bit1 on every call (fff919d2-e2), and toggles bit2 each time bit1 becomes 1 (fff919ec-fc). So one of the two event flags is set every 25 ms, alternately 0x3979D bit5 (fff91a05) and bit4 (fff91a0a), and **each flag is set every 50 ms**.
- `ui_event_tick` fff91a59 consumes them in the main loop: bit5 runs `timers_tick_40hz` (dial A), bit4 runs `pwrkey_poll` (dial B) and, every 5th time, `tick_8hz` = 250 ms. Every 4th `tick_8hz` runs `timers_tick_apo` = 1 s.
- Independent check: the DUAL RX INTERVAL table at fff807f1 holds 10, 20, 40, 60, 100, 140, 200 ticks. At 50 ms these are 0.5, 1, 2, 3, 5, 7 and 10 s, the menu's own values. At 25 ms they would be half that.
- The flags are single bits, so a tick is lost if the main loop is blocked for more than 50 ms. Times from `timers_countdown_40hz` are therefore minimum times. Timers counted in `tick_soft_timers` run in the interrupt and are exact.

| Tick | Source | Period | Used by |
|---|---|---|---|
| TPU3 | `isr_tpu3_tgi3a` fffb5640 | 60 us | tones; each band's TX tone every 240 us, DCS RX sample every 31 ticks = 1.86 ms |
| TPU2 | `isr_tpu2_tgi2a` fff90f8f | 0.5 ms | PTT poll 1 ms, SUB data frame 5 ms, SUB status frame 25 ms |
| TPU1 | `tick_soft_timers` fff918d7 | 12.5 ms | timers marked S; ADC schedule |
| S/4 | `tick_soft_timers`, 0x3979D bit4 branch | 50 ms | `g_wait_timer`, `g_link_timeout` |
| UI | `timers_countdown_40hz` fff9216f, `pwrkey_poll` fff92081 | 50 ms | timers marked U |
| UI/5 | `tick_8hz` fff9295b | 250 ms | Bluetooth boot wait, 500 ms blink |
| UI/20 | `timers_tick_apo` fff92a86 | 1 s | APO, TOT (other work lists) |

**What is still unknown:** nothing in the rates. **Proposed edits:** section 5.

## 2. Timer table

S = 12.5 ms in the interrupt, W = 50 ms in the interrupt, U = 50 ms in the main loop, Q = 250 ms, A = 75 ms (one ADC sample).

| Address | Name | Tick | Reload = time | On expiry or while running |
|---|---|---|---|---|
| 0x39452 | `g_pa_temp_timer` | A | 133 = 10 s | TX ends, HEAT popup |
| 0x39504/05 | `g_sql_settle_a/b` | 25 ms | 8 = 200 ms | S-meter squelch state changes |
| 0x3950B | `g_soft_tick_div` | W | 10 = 500 ms | toggles the display blink phase 0x3979C bit4 |
| 0x3950D | `g_step_blink_hold_timer` | U | 16 = 0.8 s, 10 = 0.5 s | edited digits blink again |
| 0x3950E | `g_ui_event_div` | U | 5 = 250 ms | runs `tick_8hz` |
| 0x39511 | `g_tx_end_restore_timer` | S | 5 = 62.5 ms | RX busy handling resumes |
| 0x39512 | `g_vox_blank_timer` | S | 80 = 1 s, 60 = 750 ms, 10 = 125 ms | VOX allowed again |
| 0x39513 | `g_wait_timer` | W | 1-60 = 50 ms-3 s, 200 = 10 s | blocking loop ends |
| 0x39515 | `g_tone_end_timer` | U | 40 = 2 s, 2 = 100 ms | audio unmuted |
| 0x39516 | `g_dtmf_tx_timer` | U | 100 = 5 s, 40 = 2 s, 39 = 1.95 s | PTT poll resumes, TX can end |
| 0x3951A | `g_rx_resume_timer` | U | 10/20/40 = 0.5/1/2 s | scope or PMG sampling resumes |
| 0x3951B | `g_undo_timer` | U | 100 = 5 s | `ui_save_undo_on_main` |
| 0x3951F | `g_opening_timer` | U | 60 = 3 s | opening screen ends, VOX blanked 1 s |
| 0x3952E | `g_main_band_redraw_timer` | U | 40 = 2 s | redraw only |
| 0x3952F | `g_busy_hold_timer` | U | 10 = 500 ms | TX start continues |
| 0x3953B | `g_beep_hold_timer` | S | 100 = 1.25 s | speaker unmuted |
| 0x39549 | `g_pmg_monitor_timer` | S | 5 = 62.5 ms | next PMG step |
| 0x39550 | `g_lock_popup_delay` | U | 3 = 150 ms | LOCK or UNLOCK popup |
| 0x39553 | `g_bt_wait_timer` | U | 4 = 200 ms | next Bluetooth state |
| 0x39555 | `g_tx_fan_delay_timer` | U | 100 = 5 s | fan on |
| 0x39558 | `g_scope_blink_cnt` | U | 30 = 1.5 s | scope marker 1 s on, 0.5 s off |
| 0x3956D | `g_bt_boot_timer` | Q | 4 = 1 s | Bluetooth start continues |
| 0x3056F/7F | `g_ui_act_tmr_a/b` | U | 60 = 3 s | scan-hold flags cleared, redraw |
| 0x30586/96 | `g_home_hold_tmr_a/b` | U | 100 = 5 s | scan resumes from Home |
| 0x30589/99 | `g_bell_tmr_a/b` | U | 60 = 3 s | bell flag cleared |
| 0x3058D/9D | `g_wx_alert_tmr_a/b` | U | 100 = 5 s | weather channels are checked during a scan |
| 0x30593/A3 | `g_hold16_tmr_a/b` | U | 16 = 0.8 s | redraw only |
| 0x30598 | `g_tone_dec_tmr_b` | U | 20 = 1 s, 10 = 500 ms | tone decoder reset or tone change |

**Dead or write-only.** Never decremented: 0x39517 `g_dtmf_autodial_timer` (a flag), 0x39518 `g_ui_activity_timer` (only cleared). No reader found: 0x39507, 0x39509, 0x39538, 0x3953C, 0x395C4, 0x393FE, 0x397AC, 0x397CA. No writer found: 0x39743, 0x397B7 bit2. Neither set nor read: 0x397B8 bit3.

## 3. Renames

| Address | Old | New | Reason | Other files with the old name |
|---|---|---|---|---|
| 0x30558 | `g_tone_gen_a` | `g_dcs_state_a` | only the DCS branches use it | `docs/notes/main_types.md` |
| 0x3055E | `g_tone_gen_b` | `g_dcs_state_b` | as band A | `docs/notes/main_types.md` |
| 0x3056D | `g_smeter_hold_a` | `g_smeter_shown_a` | animated display value | `docs/notes/main_types.md` |
| 0x3056E | `g_smeter_disp_a` | `g_smeter_target_a` | target level | `docs/notes/main_types.md` |
| 0x3057D | `g_smeter_hold_b` | `g_smeter_shown_b` | as band A | `docs/notes/main_types.md` |
| 0x3057E | `g_smeter_disp_b` | `g_smeter_target_b` | as band A | `docs/notes/main_types.md` |
| 0x30586 | `g_rx_poll_tmr_a` | `g_home_hold_tmr_a` | tested only on the Home record | none |
| 0x3058D | `g_scan_step_tmr_a` | `g_wx_alert_tmr_a` | paces the weather-channel check | none |
| 0x30596 | `g_rx_poll_tmr_b` | `g_home_hold_tmr_b` | as band A | none |
| 0x3059D | `g_scan_step_tmr_b` | `g_wx_alert_tmr_b` | as band A | none |
| 0x393CA | `g_undo_commit_arg` | `g_undo_base_393ca` | address is only a base register | none |
| 0x393E1 | `g_tone_gen_cfg` | `g_tone_dac0_sample` | shifted into DA_DADR0 | none |
| 0x393E2 | `g_tone_on_cfg` | `g_tone_dac1_sample` | shifted into DA_DADR1 | none |
| 0x39740 | `g_tpu3_cnt` | `g_dcs_rx_sample_div` | divides 60 us ticks for DCS sampling | none |
| 0x39818 | `g_scan_start_ch_a` | `g_wx_scan_start_ch_a` | start point of a weather-channel round | `docs/notes/main_types.md` |
| 0x3985C | `g_tpu3_tone_state` | `g_dcs_toc_state` | DCS turn-off pattern detector | none |
| 0x39868 | `g_tone_period_a` | `g_tone_min_period_a` | holds 3P/4, not P | `docs/notes/main_types.md` |
| 0x39878 | `g_tone_period_b` | `g_tone_min_period_b` | as band A | `docs/notes/main_types.md` |
| 0x3940B | `g_menu_open_item` | `g_menu_item_top` | first visible item, not the open one | `docs/notes/main_types.md` |
| 0x3950D | `g_step_accel_timer` | `g_step_blink_hold_timer` | stops digit blinking, no acceleration use | none |
| 0x39512 | `g_tx_ui_timer` | `g_vox_blank_timer` | suppresses VOX | `docs/notes/open_OC.md` |
| 0x3951F | `g_audio_hold_timer` | `g_opening_timer` | opening screen time | none |
| 0x3952E | `g_vg_announce_timer` | `g_main_band_redraw_timer` | only redraws | none |
| 0x39550 | `g_pwrkey_timer2` | `g_lock_popup_delay` | delays the LOCK popup | none |
| 0x39555 | `g_tx_mod_timer` | `g_tx_fan_delay_timer` | fan start delay | none |
| 0x39558 | `g_scope_sweep_pos` | `g_scope_blink_cnt` | blink counter | none |

Struct field names in `main_types.spec` keep the old wording until the edits in section 5 are applied.

## 4. Corrections with evidence

- **`g_activity_flags` 0x397A9 bit1 is MUTE, not RX busy.** Its only writers toggle it on key 0x29 (fff9b0f2, fff9b64c) and show the MUTE popup; `audio_eval_rx_gates` fff95354 mutes on it. Bits 4 and 5 are tested and cleared but never set.
- **`g_tx_misc_flags` 0x397BB bit3 is "TX started by VOX", not "transmitting".** `tx_start` clears it at fff899be and sets it at fff899f7 only when VOX is on and the VOX state bits hold. `g_link_tx_flags` 0x397A6 bit7 is the opposite (set fff899c2, cleared fff899fb), and tells SUB to stop VOX detection.
- **`g_tx_band_flags` 0x397A8 bit5 is "keyed by the external PTT line".** It copies `g_mic_hold_flags` bit3 (fff899ac-b6), which `ptt_ext_press` sets from PORT7.5 low.
- **`g_key_state_flags` 0x3983C bit7 is LOCK.** `pwrkey_poll` toggles it on a short press (fff920f7, fff9210c) and shows the LOCK or UNLOCK popup. `g_key_lock_flags` 0x397FD selects what LOCK blocks: bit0 keys, bit1 dial (fffa257b). The ROM default is 3 in all three default images.
- **`g_tone_search_flags` 0x397B5 bit6 is band B's "search running"**, bit7 band A's (fffb3972, fffb3977). Neither is a pending result.
- **0x30558/0x3055E are the DCS state**, not a general tone generator. 31 steps x 240 us = 7.44 ms per bit = 134.4 bit/s.
- **CTCSS minimum-period check does nothing (firmware bug).** `tone_dec_set_ctcss_window` stores 3P/4 at 0x39868/78. `tone_dec_ctcss_a` loads it as a word to 0xC[SP] (fffb642c) but compares with the byte 0x9[SP] (fffb6433), which is not written before that point. `tone_dec_ctcss_b` does the same (fffb65ad, fffb65b4). The instruction bytes were checked in the ROM. Effect on the user: see open_OL.md, question 24.
- **`g_disp_misc_flags` 0x397C2 bit5 is "the step wrapped at a band edge"**, not a direction (fff88fb3).

## 5. Proposed edits

39 edits, format `file | old | new`; ⏎ marks a line break in the old text and `\|` stands for a plain `|`. Each old text occurs exactly once in its file. Enum members and struct fields are used by name only in `main_types.spec`, so renaming them there is enough. No retype is proposed.

| File | Old | New |
|---|---|---|
| `annotations/main/main_types.spec` | ``BAND_FLAG2_SCAN_MEM     0x20 I  memory scan (set by memory-scan start, cleared by VFO/WX scan start)`` | ``BAND_FLAG2_SCAN_WX_CHK  0x20 C  the running scan also checks the WX channels every 5 s (set at scan start when WX ALERT is on and not all WX channels are skipped)`` |
| `annotations/main/main_types.spec` | ``KEYST_ISR_2             0x02 ?  isr_tpu3_tgi3a`` | ``KEYST_DCS_RX_INV        0x02 C  invert DCS receive polarity (isr_tpu3_tgi3a fffb5cd7); no writer except EE load`` |
| `annotations/main/main_types.spec` | ``KEYST_TONE_4            0x04 ?  tone_setup_band, isr_tpu3_tgi3a`` | ``KEYST_DCS_TX_INV        0x04 C  invert DCS transmit polarity (tone_setup_band fffb535d, isr_tpu3_tgi3a fffb5943); no writer except EE load`` |
| `annotations/main/main_types.spec` | ``KEYST_PWRKEY            0x80 I  power key latched (pwrkey_poll); cleared by key_check_reset_code`` | ``KEYST_LOCK              0x80 C  LOCK on: a short power-key press toggles it (pwrkey_poll); cleared by key_check_reset_code`` |
| `annotations/main/main_types.spec` | ``ACT_RX_BUSY_2           0x02 I  RX busy / PMG monitor hold (band*_task_rx_busy, pmg_monitor_*)`` | ``ACT_MUTE                0x02 C  MUTE on: key 0x29 toggles it (key_short_dispatch fff9b0f2); audio_eval_rx_gates mutes`` |
| `annotations/main/main_types.spec` | ``TSR_PENDING             0x40 I  tone search started / result pending commit (tone_search_start sets, ptt_commit_pending_channel clears)`` | ``TSR_RUN_B               0x40 C  tone search running on band B (tone_search_start sets, ptt_commit_pending_channel clears)`` |
| `annotations/main/main_types.spec` | ``TSR_ACTIVE              0x80 I  tone search running (tone_search_start sets; tested by rx poll, menu exit)`` | ``TSR_RUN_A               0x80 C  tone search running on band A (tone_search_start sets, ptt_commit_pending_channel clears)`` |
| `annotations/main/main_types.spec` | ``TXM_TX_ACTIVE           0x08 I  transmitting (tx_start sets; tx_inhibit_reject / ptt change clear; band TX tasks)`` | ``TXM_VOX_TX              0x08 C  TX was started by VOX (tx_start fff899f7; audio_path_tx then selects the VOX mic)`` |
| `annotations/main/main_types.spec` | ``DSF_SCOPE_10            0x10 ?  scope_start_mem; dial_on_rotate`` | ``DSF_SCOPE_ALL_FIT       0x10 C  all memory channels fit the scope (scope_start_mem); dial A is then ignored`` |
| `annotations/main/main_types.spec` | ``DSF_DIAL_TURNED         0x20 I  dial turned during step (dial_on_rotate sets; key/mem step clear)`` | ``DSF_DIAL_A              0x20 C  the last step came from dial A (dial_on_rotate); key and memory steps clear it`` |
| `annotations/main/main_types.spec` | ``DSF_SWEEP_RESTART       0x40 I  scope sweep restart pending (scope_restart_sweep, timers_countdown_40hz)`` | ``DSF_SCOPE_BLINK_ON      0x40 C  scope marker visible: 1 s on, 0.5 s off (timers_countdown_40hz, disp_build_frame_b_scope)`` |
| `annotations/main/main_types.spec` | ``smeter_hold    I  value from txrx_set_level`` | ``smeter_shown   C  displayed level, moves toward smeter_target`` |
| `annotations/main/main_types.spec` | ``smeter_disp    I  value shown (disp_build_frame_a_meters)`` | ``smeter_target  C  target level, 0 when squelched`` |
| `annotations/main/main_types.spec` | ``rx_poll_tmr     I  RX poll timer 100`` | ``home_hold_tmr   C  Home hold in dual receive, 100 x 50 ms`` |
| `annotations/main/main_types.spec` | ``scan_step_tmr   I  scan step timer 100`` | ``wx_alert_tmr    C  WX-alert check interval while scanning, 100 x 50 ms`` |
| `annotations/main/main_types.spec` | ``0x08 ushort period       I  nominal period`` | ``0x08 ushort min_period   C  3/4 of the nominal period; the compare that should use it does not`` |
| `annotations/main/main_types.spec` | ``scan_start_ch    I  channel saved at scan step`` | ``wx_scan_start_ch C  WX channel at the start of a WX-alert check`` |
| `annotations/main/functions.tsv` | ``timers_tick_40hz`` | ``timers_tick_20hz`` |
| `annotations/main/functions.tsv` | ``timers_countdown_40hz`` | ``timers_countdown_20hz`` |
| `annotations/main/functions.tsv` | ``tick_8hz`` | ``tick_4hz`` |
| `annotations/main/main_vMB.tsv` | ``this[g_soft_tick_div2 0..5] (poll request bits for io_poll_inputs)`` | ``this[g_soft_tick_div2 0..5], one step per 12.5 ms (poll request bits for io_poll_inputs)`` |
| `docs/notes/main_rB.md` | ``UI event tick (40 Hz / 8 Hz)`` | ``UI event tick (20 Hz / 4 Hz)`` |
| `docs/notes/open_OC.md` | ``200 (`#-0x38`) when VOX is OFF, MAIN is in TX (0x397A6.7) or `g_tx_ui_timer`;`` | ``200 (`#-0x38`) when VOX is OFF, MAIN is in a TX not started by VOX (0x397A6.7) or `g_vox_blank_timer` runs;`` |
| `annotations/main/main_timers_popup.tsv` | ``Most timers are counted down by timers_countdown_40hz or tick_soft_timers.`` | ``Most timers are counted down by timers_countdown_40hz (50 ms tick, really 20 Hz) or tick_soft_timers (12.5 ms).`` |
| `docs/notes/main_types.md` | ``\| 397A6 \| `g_link_tx_flags` \| – \| 7 TX state for SUB, 2 SCI1 text TX pending \|`` | ``\| 397A6 \| `g_link_tx_flags` \| 7 TX not started by VOX (SUB VOX off), 2 SCI1 text TX pending (no setter) \| \|`` |
| `docs/notes/main_types.md` | ``\| 397A8 \| `g_tx_band_flags` \| – \| 5 TX on the other (swapped) band \|`` | ``\| 397A8 \| `g_tx_band_flags` \| 5 TX keyed by the external PTT line PORT7.5 \| \|`` |
| `docs/notes/main_types.md` | ``\| 397A9 \| `g_activity_flags` \| 6 power-on key combo \| 1 RX busy, 4/5 UI activity A/B, 7 link frame due \|`` | ``\| 397A9 \| `g_activity_flags` \| 1 MUTE (key 0x29), 4/5 UI activity A/B (never set), 6 power-on key combo, 7 link frame due \| \|`` |
| `docs/notes/main_types.md` | ``\| 397AC \| `g_ptt_ext_flags` \| – \| 0 TX-end restore, 2–3 ext PTT (?) \|`` | ``\| 397AC \| `g_ptt_ext_flags` \| write-only: 0 set during the TX-end retune, 2–3 only cleared \| \|`` |
| `docs/notes/main_types.md` | ``\| 397B5 \| `g_tone_search_flags` \| – \| 7 tone search running, 6 result pending \|`` | ``\| 397B5 \| `g_tone_search_flags` \| tone search running: 7 band A, 6 band B \| \|`` |
| `docs/notes/main_types.md` | ``\| 397BB \| `g_tx_misc_flags` \| – \| 0/1 VOL/SQL bar shown B/A, 3 transmitting, 6/7 BT state \|`` | ``\| 397BB \| `g_tx_misc_flags` \| 0/1 VOL/SQL bar shown B/A, 3 TX started by VOX, 6 BT 200 ms settle, 7 BT unit answered \| \|`` |
| `docs/notes/main_types.md` | ```g_menu_open_item` 3940B`` | ```g_menu_item_top` 3940B`` |
| `docs/notes/main_types.md` | ``Mostly 40 Hz / soft-timer countdowns`` | ``Mostly 50 ms (`timers_countdown_40hz`, really 20 Hz) or 12.5 ms (`tick_soft_timers`) countdowns`` |
| `docs/notes/main_types.md` | ``- S-meter latest / shown values `g_smeter_hold_*`, `g_smeter_disp_*`.`` | ``- S-meter shown / target values `g_smeter_shown_*`, `g_smeter_target_*`.`` |
| `docs/notes/main_types.md` | ``- RX poll, bell, scan-step and hold timers.`` | ``- Home hold, bell, WX-alert check and redraw timers.`` |
| `docs/notes/main_types.md` | ``- Tone generator state `g_tone_gen_a/_b``` | ``- DCS transmit and receive state `g_dcs_state_a/_b``` |
| `docs/notes/main_types.md` | ``TX tone level now/next (the 40 Hz tick⏎shifts the next value in), tone generator config and the screen layout id (all I).`` | ``TX tone level now/next (swapped every 500 ms in two-tone TX), next D/A samples `g_tone_dac0_sample` / `g_tone_dac1_sample` and the key layout index (C).`` |
| `docs/notes/main_types.md` | ``Inferred: `g_wx_ch_a/_b` (C5/D5) and `g_scan_start_ch_a` (C6). EE 0xAB `g_key_lock_flags` bit 0 is tested by every key⏎handler together with `g_key_state_flags` bit 7, so it may be the key lock (I).`` | ```g_wx_ch_a/_b` (C5/D5) and `g_wx_scan_start_ch_a` (C6) are C. EE 0xAB `g_key_lock_flags` selects what LOCK (`g_key_state_flags` bit 7) disables: bit 0 keys, bit 1 dial (C).`` |
| `docs/notes/main_types.md` | ```g_tone_period_a/_b` (0x39868 / 0x39878) are the nominal periods (I).`` | ```g_tone_min_period_a/_b` (0x39868 / 0x39878) hold 3/4 of the nominal period, but the compare that should use them reads another stack byte (C).`` |
| `docs/open-questions.md` | ``Treat the `I` names as hypotheses.⏎- **Approach:** pick one subsystem at a time.`` | ``Treat the `I` names as hypotheses. The MAIN state variables of `main_timers_popup.tsv`, `main_band_evt.tsv`, `main_ui_flags.tsv` and `main_state_flags.tsv` are done (137 rows, `notes/open_QT.md`).⏎- **Approach:** pick one subsystem at a time.`` |

If the three function renames are accepted, also replace the old names wherever they occur in `annotations/main/main_rB.tsv`, `main_vMA.tsv`, `main_types.spec`, the four tables of this work list, `docs/notes/main_rB.md` and `docs/notes/main_vMA.md`. The new names are free in `functions.tsv` and the tables. No chapter in `docs/writeup/` gives the wrong rates.

## 6. New open items

1. `BAND_FLAG2_SCAN_MEM` (flags2 bit5) looks misnamed: it is set at scan start when WX ALERT is on and not all weather channels are skipped, and `scan_tick_vfo` / `scan_tick_mem` test it with bit6 before visiting the weather channels. All its users should be rechecked before the rename.
2. `g_pb6_state`: PORTB.6 mutes the front speaker when FRONT SP MUTE is on. Whether it is an external-speaker jack needs the schematic.
3. PORT7.5 (external PTT): which connector it belongs to needs the schematic.
4. `g_tick_adj_flags` 0x3979A bit2 and `g_link_tx_flags` 0x397A6 bit2 are tested and cleared, but no setter was found. Either dead code or a write through a pointer passed between functions.
5. The DCS polarity bits (0x3983C bits 1 and 2) have no menu writer in this image. They may be set only by a programming tool.
