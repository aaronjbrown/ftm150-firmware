# MAIN data types: records, working state and the state-block flag bytes

*Source: MAIN data types (`annotations/main/main_types.spec`). Dated 2026-11-15. Cleaned copy of the workspace findings file.*

2026-11-14. The author defined the first types by hand in the GUI (`ftm150_be`). They were then reviewed against
the notes in this directory and the decompiled code, then continued. The single source is
`annotations/main/main_types.spec`, applied by `ghidra_scripts/FTM150ApplyTypes.java` (`docs/workflow.md`). Confidence: **C** confirmed
from code or menu handlers, **I** inferred, **?** bit seen but not understood.

## 1. Review of the first draft

| Item | Finding | Fixed to |
|---|---|---|
| `g_special_rec_a/_b` 0x30238/48 | `wx_load_channel` writes the WX channel (ROM `fff85b90`) here and sets flags1 bit 3, and `band_get_cur_rec_ptr` selects it when flags1 bit 3 is set. It is the **WX record**. | `g_wx_rec_a/_b` |
| `g_wx_rec_a/_b` 0x30278/88 | Filled by `scope_setup`, `pmg_monitor_load` and `ee_read_mem_record_cur`, and selected when flags4 bit 0 is set. It is a **scratch record** shared by the scope, PMG monitor and memory reads. | `g_aux_rec_a/_b` |
| `BAND_FLAG1_SPECIAL_REC` 0x08 | WX channel mode (`wx_mode_toggle`) | `BAND_FLAG1_WX_MODE` |
| `BAND_FLAG4_WX_REC` 0x01 | Set by `scope_setup` and `pmg_mode_enter`, cleared by `scope_exit` and `pmg_mode_exit`. The older names-table note "bit0 PMS mode" was also wrong: PMS uses bits 3 and 4. | `BAND_FLAG4_AUX_REC` |
| `sql_type_t` | `SQL_REV_TONE` was 0x40 and `SQL_DCS_TSQL` 0x80 (the same value as `TONE_DCS`), and DCS was missing. The order is confirmed by the word table `fff853e6` = `0000 0040 4040 0800 2020 0400 8080 0020 2040 4020 0200 0100`. | REV_TONE 0x30, DCS 0x40, DCS_TSQL 0x90 |
| `g_band_upper_freq_lut` fff82390 | Typed as six `vfo_record_t` instead of the 37-entry BCD table | `bcd_freq_t[37]` |
| `vfo_record_t +0xE` `padding?` | Only ever copied with the record, never read | `reserved_e` |
| Everything else | `bcd_freq_t`, `chan_flags0_t`, `chan_mode_flags_t`, `tune_step_t`, `tx_power_t`, `vfo_band_t`, `sql_mode_word_t`, `pmg_entry_t`/`pmg_link_t`, `name_layout_t` and the `vfo_working_t` layout all match `settings_memory_map.md` §3 and `main_rA.md`. | kept; masks and comments added |

The names tables had `byte`/`byte[n]` type columns for addresses you had since typed in the GUI: the `vfo_record_t`
slots, `g_mem_used_cache`, `g_sys_flags`, `g_ee_ctl_flags`, `g_prev_freq_a`, `g_band_ofs` and the two LUTs. A re-run of
`FTM150ApplyNames` would have tried to put the bytes back. Those columns now carry your types. The rows for
fields inside `vfo_working_t` (`g_bs_freq_a` …) and `g_dial_step_lo` now have an empty type.

`main_core.tsv` now matches the GUI pointer tables (updated 2026-11-14). The rows carry the element type (`pointer`, or
`undefined *` for the section table) instead of `dword[n]`. The vector tables use the analyzer's per-entry labels (`int_vect_000`,
`exc_vect_00`), and `image_reset_ptr` (FFFF9FF4) and `image_checksum` (FFFF9FF8) have rows. The old comment put the
reset vector at FFFF9FFC, which is past the end of the image. fff858fc keeps the TSV name `g_task_band0_tbl` to pair with
`g_task_band1_tbl`, and ApplyNames keeps your GUI label `ptr_table_FFF858FC` there.

**Convention (2026-11-14).** Every flag enum has an explicit zero member (`<ENUM>_NONE = 0`). Without one, Ghidra prints a
test such as `(x & BIT) != 0` as `!= ~(every member)` once the enum names all eight bits. The decompiled output had
dozens of these.

## 2. Record and working-state types

`vfo_record_t` (16 bytes, all slots: memory A0:0x800 + 16·n, VFO, Home, resume, WX, aux, PMG inline):

| Off | Type | Field | Contents |
|---|---|---|---|
| +0 | `chan_flags0_t` | band_chan_flags | `CHAN_BAND_MASK` 0x07, `CHAN_MGRP` 0x08, `PMG_LINK_MEM` 0x10, `CHAN_SCAN_SKIP` 0x20, `CHAN_USED` 0x80 |
| +1 | `chan_mode_flags_t` | mode_shift_flags | SHIFT_PLUS 0x01, SHIFT_ON 0x02, SPLIT 0x04, REVERSE 0x08 (I), AM 0x10, NARROW 0x20, ADMS_EDIT 0x40 (I); `MODE_TX_ACTIVE` 0x80 exists only in the working copy |
| +2 | `bcd_freq_t` | rx_freq | |
| +5 | `sql_type_t` | sql_step | high nibble `SQL_*` 0x00–0xA0 (`SQL_TYPE_MASK`), low nibble `tune_step_t` (`SQL_STEP_MASK`) |
| +6 | `bcd_freq_t` | tx_freq | split only |
| +9 | `tx_power_t` | tone_txpwr | `CTCSS_IDX_MASK` 0x3F; `TX_PWR_MED` 0x40, `TX_PWR_LOW` 0x80 (`TX_PWR_MASK`) |
| +0xA | `dcs_clk_t` | dcs_clk_shift | `DCS_IDX_MASK` 0x7F, `DCS_CLOCK_SHIFT` 0x80 |
| +0xB | `pr_disp_t` | pr_freq_disp | `PR_FREQ_MASK` 0x1F, `DISP_NAME` 0x80 |
| +0xC | ushort | rpt_offset_50khz | BE, 0–1999 |
| +0xE | ushort | reserved_e | 0 (I) |

`vfo_working_t` (A 0x304F8, B 0x30508) uses the same enums for +0 and +4..+7. New in the working copy:

- `work_ui_flags_t` (+0xB): `WK_RX_INHIBIT` 0x02 (I) and `WK_HOME_REC` 0x80 (C). With `WK_HOME_REC` set,
  `band_get_cur_rec_ptr` returns the Home record; `txrx_ptt_home_transition` sets it on PTT during dual watch.
  Bits 2 and 4 are cleared together when a dual-watch scan stops (?).
- `work_hold_flags_t` (+0xC): `WK_HOLD` 0x01, dual receive held on the Home channel (C).

`band_get_cur_rec_ptr` picks the record in this order: `BAND_FLAG4_AUX_REC` → `g_aux_rec`; else `WK_HOME_REC` →
`g_home_rec`; else `BAND_FLAG1_WX_MODE` → `g_wx_rec`; else mode 0 = VFO slot, 2 = Home, other = `g_mem_rec`. **C**

## 3. State-block flag bytes (EE A0:0xE0–0xFF, RAM 0x39832–0x39851)

EE 0xE0–0xE7 and 0xF0–0xF7 are **per-band pairs**: band A at 0x39832 + n, band B at 0x39842 + n, and the code
indexes them with `g_band_ofs` (0 or 0x10). 0xEC/0xFC (band skip) and 0xEE/0xFE (rear speaker) are pairs too.
**0xE8–0xEB and 0xF8–0xFB are not pairs.** Each of those is its own global byte, with no common bit layout.

| EE | RAM | Name | Type | Bits |
|---|---|---|---|---|
| E0/F0 | 39832/42 | `g_pmg_prev_mode_a/_b` | byte | mode before PMG mode |
| E1/F1 | 39833/43 | `g_band_flags1_a/_b` | `band_flags1_t` | 3 WX mode (C). 6 cross-band repeat, band-B byte only (C: `rx_a_on_busy`/`rx_b_on_busy` key the other band; toggled by `boot_key_toggle_xband_rpt`; see open_OF.md) |
| E2/F2 | 39834/44 | `g_band_flags2_a/_b` | `band_flags2_t` | 0 PRIORITY REVERT (C), 1 dual watch with Home (I), 2 scan running (C), 3 direction down (C: set when the dial step is negative), 4 saved MEM_RECALL during the scope (I), 5 memory scan (I), 6 WX ALERT (C), 7 DUAL RECEIVE on (C) |
| E3/F3 | 39835/45 | `g_band_flags3_a/_b` | `band_flags3_t` | 0 SQL EXPANSION, 3 AUTO step, 4 AUTO RX mode, 5 M-GRP mode, 7 PMG mode (all C). 6 memory band-select mode (I) |
| E4/F4 | 39836/46 | `g_band_flags4_a/_b` | `band_flags4_t` | 0 aux record active (C), 2 RPT ARS (C), 3 PMS limits (I), 4 memory recall saved to EE 0x80 (C), 5 ? (`scan_key_start`), 6 scope over memories (I) |
| E5/F5 | 39837/47 | `g_scope_flags_a/_b` | `scope_flags_t` | 5 BAND SCOPE menu (C; polarity I), 6 saved DUAL_RX (I), 2 saved for PMG (I) |
| E6/F6 | 39838/48 | `g_saved_flags1_a/_b` | byte | flags1 saved on scope entry |
| E7/F7 | 39839/49 | `g_mem_band_a/_b` | `vfo_band_t` | VFO band that memory band-select steps through (I) |
| E8 | 3983A | `g_audio_cfg_flags` | `audio_cfg_flags_t` | 3 DATA SPEED 9600 (C), 6 FRONT SP MUTE (C), 7 band-A ATT (I: long-press toggle with PORTA.2 and gain cal `g_ee_block2[0x30]`), 5 ? |
| E9 | 3983B | `g_main_band_flags` | `main_band_flags_t` | 0–1 SUBBAND MUTE (C), 3 BT connected (I), 5 saved main band (I), 6 main band (C), 7 set at boot / cleared on normal power-off (C) |
| EA | 3983C | `g_key_state_flags` | `key_state_flags_t` | 4 PTT swapped to the other band (I), 7 power key latched (I), 0 audio hold (I), 1/2 ? |
| EB | 3983D | `g_vm_beep_flags` | `vm_beep_flags_t` | 2 VM RX MUTE (inverted: 1 = OFF), 3 BEEP on, 6 VM language (C); 1/5 ? |
| EC/FC | 3983E/4E | `g_band_skip_a/_b` | byte | BAND SKIP mask |
| EE/FE | 39840/50 | `g_rear_sp_out_a/_b` | byte | REAR SP OUT 0–10, the same value written to both |
| F8 | 3984A | `g_memlist_flags` | `memlist_flags_t` | 6 MEMORY LIST MODE (C), 0 band-B ATT (I), 1/7 ? |
| F9 | 3984B | `g_bt_dial_flags` | `bt_dial_flags_t` | 0/1 Bluetooth (C), 2 AUTO DIALER (C), 3 SUB BAND (C; 1 = OFF), 7 PC probe seen (C; cleared only by a reset to defaults or an EEPROM image) |
| FA | 3984C | `g_sub_band_saved` | `bt_dial_flags_t` | bit 3 = SUB BAND saved during the scope (I) |
| FB | 3984D | `g_misc_flags_fb` | `misc_flags_fb_t` | 0 VM LAST 30 s (C), 1 PMG active (I), 3 scope active (I), 4 BEEP level 2 (C), 6 SETUP opens at the category screen (C), 2 PMG AUTO MODE (C) |
| FF | 39851 | `g_state_magic` | byte | 0xAA / 0x55 |

EE 0xED, 0xEF and 0xFD (0x3983F, 0x39841, 0x3984F) have no MAIN references.

`sys_flags_t` (0x393CC) and `ee_ctl_flags_t` (0x39797) now list every documented bit (`SYS_STATE_DIRTY`,
`SYS_EE_BUSY`, `SYS_REDRAW`, `SYS_BOOT_REASON_MASK`, `EE_FLAG_PWRFAIL`, …).

## 4. Open

- The `?` bits above, and the polarity of SUB BAND and BAND SCOPE.
- The ATT reading of 0x3983A.7 / 0x3984A.0: check the key that `key_long_dispatch` maps to it.
- `scan_flag_stop_a` saves the VFO record only when flags2 bits 6 (WX ALERT) and 5 and flags1 bit 3 (WX) are all set.
  So bit 5 may mean "scan of WX/alert channels" rather than memory scan.
- The `?` bits in §5.

## 5. RAM-only UI/TX flag bytes (0x397A1–0x397C3, 0x393CD) and the layout words (0x39852–0x3985A)

Added 2026-11-14 (`annotations/main/main_ui_flags.tsv`, enums at the end of `annotations/main/main_types.spec`). These bytes are not in
the EEPROM mirror, which starts at 0x397D2. Most are a collection of unrelated bits, so each byte is named after its
main user and confidence is given per bit. Bytes in the range that already had names (`g_ptt_flags` 397A2,
`g_data_band_flags` 397A3, `g_vu_flags` 397A7, `g_bk_flags` 397AE, `g_name_edit_flags` 397BC) are unchanged.

| RAM | Name | Confirmed bits | Inferred / unclear |
|---|---|---|---|
| 393CD | `g_ui_misc_flags` | – | 0 digit held in direct entry, 1 adjust alternate value, 2/3 memory search free/used |
| 397A1 | `g_edit_mode_flags` | 1 direct entry running, 6 memory/Home edit running | 2 delayed tone, 4 all DTMF empty, 7 DTMF menu, 3 ? |
| 397A4 | `g_ui_flags_a4` | 3 voice unit speaking, 5 **band B MONITOR** latch, 6 confirm/progress dialog | 2 SQL read, 4 speaker muted, 0/1 reset code |
| 397A5 | `g_ui_flags_a5` | 1 LOCK/UNLOCK/MUTE popup, 2 backup/clone aborted, 5 **band A MONITOR** latch | 3 ? |
| 397A6 | `g_link_tx_flags` | 7 TX not started by VOX (SUB VOX off), 2 SCI1 text TX pending (no setter) | |
| 397A8 | `g_tx_band_flags` | 5 TX keyed by the external PTT line PORT7.5 | |
| 397A9 | `g_activity_flags` | 1 MUTE (key 0x29), 4/5 UI activity A/B (never set), 6 power-on key combo, 7 link frame due | |
| 397AA | `g_io_line_flags` | – | 5 voice-unit ready line, 4 P87 debounce |
| 397AC | `g_ptt_ext_flags` | write-only: 0 set during the TX-end retune, 2–3 only cleared | |
| 397AD | `g_menu_disp_flags` | – | 1/2 BT "Not Connected" / "No Device" line, 3 shutdown in progress, 6 value line, 7 ENTER |
| 397AF | `g_io_event_flags` | – | 0 SCI6 byte received, 2 power-on key, 5 ? |
| 397B1 | `g_memw_flags` | – | 0 write to next free channel |
| 397B2 | `g_popup_flags` | 6 short popup active (message 0x39560, timer 0x39552) | |
| 397B3 | `g_bk_mic_flags` | 5 backup/clone group running | 2 mic key hold, 3 input poll due |
| 397B4 | `g_confirm_flags` | – | 4 confirm choice (dial toggles), 7 ? |
| 397B5 | `g_tone_search_flags` | tone search running: 7 band A, 6 band B | |
| 397B6 | `g_dest_strap_flags` | 5 hardware destination strap, 4 copy of `g_dest_code` bit 7 | |
| 397B7 / 397B8 | `g_dial_evt_flags` / `g_pccmd_flags` | – | one bit each, single user |
| 397BB | `g_tx_misc_flags` | 0/1 VOL/SQL bar shown B/A, 3 TX started by VOX, 6 BT 200 ms settle, 7 BT unit answered | |
| 397BE | `g_rf_cal_flags` | – | 1 adjust/PC override of PLL/TX power, 4 RX retune scheduled, 5 dial event |
| 397BF | `g_list_bt_flags` | – | 3 BT record came from a search, 4 sweep restart, 5 opened from memory list |
| 397C0 | `g_power_req_flags` | – | 3 power-off/reset requested, 5 PMG register key |
| 397C2 | `g_disp_misc_flags` | – | 7 PC mode, 1 beep hold, 3 scope cursor, 5 step direction copy, 6 frame toggle |
| 397C3 | `g_dial_scope_flags` | – | 0 PTT-swap key, 1 mic P-key, 2 scope over memories, 5 dial turned, 6 sweep restart, 7 band init |

MONITOR: the keys with codes 0x18 (band A) and 0x19 (band B) in `key_short_dispatch` toggle 0x397A5.5 / 0x397A4.5 and load
`g_sql_hold_a/_b` = 60. Entering a menu or the memory list clears both bits. **C**

Name-layout words (`name_layout_t`, settings_memory_map.md §3.3), all **C** except the last:

| RAM | Name | Source |
|---|---|---|
| 39852 / 39854 | `g_mem_layout_a/_b` | layout of the band's memory channel, EE 0x4CB0 + 2n (`ee_access_band_mem_layout`; it follows PMG links, and an inline PMG entry reads as 0xFFFF) |
| 39856 / 39858 | `g_home_layout_a/_b` | Home-channel name layout, EE 0x4D0/0x4E0 + 2·vfo_band (`home_copy_from_memop`, `home_load_defaults`) |
| 3985A | `g_edit_layout` | layout of the name being written from the memory list (`memw_init_edit_from_current`, `mem_write_from_current`), **I** |

## 6. 0x39796–0x3979F, 0x397CC and the 0x39400–0x395FF menu / meter / timer / popup area

Added 2026-11-14 (`annotations/main/main_timers_popup.tsv`, 7 enums in `annotations/main/main_types.spec`). These are 70 labels covering
87 previously unlabelled variables; the reset-code buffer and meter tables are arrays. All are RAM only.

**Flag bytes.** Each one collects unrelated bits, so the evidence is the set/clear pairs; most bits are only ever
tested as part of a whole-byte mask.

| RAM | Name | Confirmed | Inferred |
|---|---|---|---|
| 39796 | `g_rf_audio_flags` | 3 RX-chain mapping: band A uses RX1 when set (`meter_build_tables`, `data_rx_select`) | 0 audio muted, 6/7 tone generator phase |
| 39798 | `g_snd_key_flags` | 4 beep playing | 1 TX modulation, 2 entry freq pending, 3 key from band-B side, 5 SCI6 RX, 7 mic key held |
| 39799 | `g_adj_tx_flags` | – | 3 adjust item needs TX, 7 PTT aborted |
| 3979A | `g_tick_adj_flags` | – | 5 audio tick due, 6 adjust redraw |
| 3979B | `g_tx_key_flags` | 7 TX time-out expired (`txrx_tot_expire`) | 3 MONI tone, 4/5 monitor toggle, 6 soft reset |
| 3979C | `g_ui_mode_flags2` | 1 direct entry running | 0 SCI6 RX, 2 action list open, 4/5 ticks, 6 link TX |
| 3979D | `g_tick_flags` | 2 SCI1 TX done (`sci1_txi_isr`) | 0 main running, 1 popup drawn, 4/5 soft-timer ticks, 6/7 mic key scan phase |
| 3979E | `g_vfo_step_flags` | – | 7 band step direction |
| 3979F | `g_dial_flags` | 3 last step was down (read by 77 functions) | 0 tone-freq menu edit, 5 RX busy event |
| 397CC | `g_sys_state_flags` | 0/1 clone RX/TX, 6 destination invalid (`dest_code_to_region`) | 2 special mode (reset code), 3 power-on key, 4 PC probe, 5 ? |

**0x39400–0x3947B.**
- Menu list state: `g_menu_item_top` 3940B, `g_menu_open_category` 39411, `g_menu_list_top` 39412,
  `g_menu_list_row` 39418, and `g_menu_item_attr` 39426, which is byte 0 of the ROM table `g_menu_item_desc_tbl`
  (fff82aef, 5 bytes per item).
- Supply-voltage poll: `g_volt_poll_div` 3943A (mod 8) and `g_supply_level_prev` 3943C (hysteresis).
- PB6 input debounce: `g_pb6_state`/`_raw`/`_debounce` 3943E–40. Together with FRONT SP MUTE it mutes the front
  speaker, so it may be an external-speaker detect (I).
- `g_adj_ref_state` 39443 (I).
- `g_reset_code_buf` 39444, `byte[7]`: the last 7 keys, compared with the code tables in ROM at fff8086d and
  fff80854. **C**
- `g_dial_step_mult` 3944B. **C**
- `g_pa_temp_timer` 39452 (I).
- S-meter threshold tables, `byte[10]` each: `g_meter_thr_a_lo` 39454, `g_meter_thr_a` 3945E, `g_meter_thr_b_lo` 39468 and
  `g_meter_thr_b` 39472. `meter_build_tables` builds them in 9 even steps between the calibration points. **C**

**0x39504–0x395C4.** Mostly 50 ms (`timers_countdown_20hz`) or 12.5 ms (`tick_soft_timers`) countdowns (`g_*_timer`, `g_*_div`), named after the code that loads
them. They're mostly **I**. The popup and dialog group is **C**:
- `g_popup_msg` 39560: the message id, for example 0x5E LOCK, 0x57/0x58 dual watch, 0x5D memory write.
- `g_popup_arg` 39561.
- `g_popup_msg_timer` 39552 (0x1E), used with `g_popup_flags` bit 6.
- `g_popup_key_timer` 3954F (0x28), used with `g_ui_flags_a5` bit 1.
- `g_dialog_msg` / `g_dialog_msg2` 3955E/F: full-screen dialog text ids (backup, delete, FVS clear, SD format).
- `g_pc_sql_level_a/_b` 39566/7 and `g_pc_vol_a/_b` 39568/9: values set by PC command 0x3C.

## 7. Per-band blocks 0x30558–0x305A3, event bitmaps and state-block settings

Added 2026-11-14 (`annotations/main/main_band_evt.tsv`, 3 enums). This is 76 labels covering 89 previously unlabelled variables.

**Event bitmaps (C).** A producer sets one bit and a dispatcher consumes the highest set bit first:

| RAM | Name | Consumer | Bits 7 → 0 |
|---|---|---|---|
| 393FB | `g_key_evt_flags` | `ui_evt_poll` | bands reload, PTT, press A, press B, hold A, hold B, dial A, dial B |
| 393FC | `g_band_evt_flags` | `evt_band_dispatch` (when 0 → `evt_pmg_dispatch`) | dual receive resume A, B; Home busy A, B; look at Home A, B; dial A, B (`evt_dial_dispatch`) |
| 393FD | `g_pmg_evt_flags` | `evt_pmg_dispatch` | 393FD dial handler, sweep A, sweep B, –, refresh A, refresh B, select B, select A |

**Per-band blocks.** 0x30564–0x30573 / 0x30574–0x30583 and 0x30584–0x30593 / 0x30594–0x305A3 are A/B pairs
(B = A + 0x10). The earlier names already followed this layout (`g_band_lim_*`, `g_rx_timer_*`, `g_scan_resume_*`, …).
New entries:
- S-meter shown / target values `g_smeter_shown_*`, `g_smeter_target_*`.
- UI activity timer, and the VFO-band "record saved" mask `g_vfo_saved_mask_*` (bit n = VFO band n).
- Home hold, bell, WX-alert check and redraw timers.
- Scope window **`g_scope_first_ch_*` / `g_scope_last_ch_*`** (C), and `g_scope_cur_ch_b`.
- **`g_prev_freq_b`** (`bcd_freq_t`, C).
- DCS transmit and receive state `g_dcs_state_a/_b` (`byte[6]` at 0x30558 / 0x3055E).

**0x393xx.** Adjust value 2 (C). Entry key and key function codes per side, TX tone level now/next (swapped every 500 ms in two-tone TX), next D/A samples `g_tone_dac0_sample` / `g_tone_dac1_sample` and the key layout index (C).

**Scope / PMG cursor 0x39744–0x39749 (I).**
- `g_scope_next_ch` comes from `g_scope_ch_tbl`.
- `g_scope_sel_ch` is the selected channel.
- `g_scope_pending_mask`: bit n means channel first + n has not been measured yet.
- `g_scope_saved_mode`.

**State-block settings (C, from the menu map).**

| EE | Name | Setting |
|---|---|---|
| A6 | `g_data_band` | DATA BAND |
| A9 | `g_vm_volume` | VOICE MEMORY VOLUME |
| AA | `g_tot_setting` | TOT |
| AE | `g_vm_announce` | VOICE MEMORY ANNOUNCE |
| B3 | `g_vox_mic` | VOX MIC |
| B6 | `g_vox_level` | VOX |
| B7 | `g_vox_delay` | VOX DELAY |
| BB | `g_lcd_contrast` | LCD CONTRAST |
| BC | `g_backlight_color` | BACKLIGHT COLOR |
| CA / DA | `g_prev_mode_a/_b` | previous mode |
| CB | `g_dual_rx_interval_a` | DUAL RX INTERVAL |
| CC / CD | `g_wx_skip_hi/_lo` | WX skip bitmap |

`g_wx_ch_a/_b` (C5/D5) and `g_wx_scan_start_ch_a` (C6) are C. EE 0xAB `g_key_lock_flags` selects what LOCK (`g_key_state_flags` bit 7) disables: bit 0 keys, bit 1 dial (C).

**Tone decoder.** The band-B CTCSS window words at 0x39870–0x39876 mirror band A's at 0x39860–0x39866, and
`g_tone_min_period_a/_b` (0x39868 / 0x39878) hold 3/4 of the nominal period, but the compare that should use them reads another stack byte (C).

**Resolved: WX skip bitmap and a firmware off-by-one (C).** The bitmap is two bytes: **0x3981F = channels 0–7** and
0x3981E = channels 8–15. Only 10 WX channels exist; ROM `fff85b90` holds 10 × {mode byte, `bcd_freq_t`}, from 162.550
to 163.275 MHz. `wx_ch_is_skipped` (fff8f716) and `memlist_wx_pick` (fff9f84d) read those two bytes. `wx_load_channel`
(fffa635d) reads `MOV.B 0x9695[R6]` with R6 = 0x3018B, which is **0x39820**, for channels 0–7. That is one byte past
the bitmap, and it is the high byte of the big-endian `g_pmg_idx_a`. Because PMG indexes are 0–4, that byte is 0.
- **Effect.** The WX record never gets `CHAN_SCAN_SKIP` for WX channels 1–8. `disp_band_a_memory` takes the SKIP
  icon (link status byte 0x19 bit 5) from that record, so a skipped channel among 1–8 shows no SKIP indicator.
- **Scanning is not affected.** `wx_step_channel` / `wx_select_or_next` use `wx_ch_is_skipped`.
- Channels 9–10 (0x3981E) are correct. If `g_pmg_idx_a` were ever 0xFFFF, channels 1–8 would all show SKIP instead (I).

## 8. Documented record structs (2026-11-14)

Defined in `annotations/main/main_types.spec`, applied with `retype` lines; labels in `annotations/main/main_structs.tsv` and the topic tables.
Labels that fall inside a struct stay in the project, but the decompiler now prints the field path, for example
`g_state_block.flags_a.flags4 & BAND_FLAG4_AUX_REC` and `(&g_state_block.flags_a.flags2)[g_band_ofs]`.

| Struct | Size | Instances | Notes |
|---|---|---|---|
| `band_rt_t` | 16 | `g_band_rt_a/_b` 0x30564/74 | band limits, task state, S-meter, timers, VFO-saved mask |
| `band_scan_t` | 16 | `g_band_scan_a/_b` 0x30584/94 | scan timers, scope window, signed dial steps, `prev_freq` |
| `tone_dec_t` | 16 | `g_tone_dec_a/_b` 0x39860/70 | CTCSS windows, period, match counter, bit history |
| `ee_state_block_t` | 96 | `g_state_block` 0x397F2 | EE 0xA0–0xFF, with `band_ee_t band_a/band_b` (0xC0/0xD0) and `band_flags_ee_t flags_a/flags_b` (0xE0/0xF0). The global bytes 0xE8–0xEB and 0xF8–0xFB are separate fields; 0xCC/0xCD differ per band (`misc_c`/`misc_d`); unknown bytes are `ee_XX` |
| `vfo_record_t` (existing) | 16 | resume records 0x397D2/E2, `g_mem_edit_rec`, ROM defaults | see below |
| `pmg_entry_t[5]` (existing) | 80 | `g_pmg_list` 0x304A8 | |
| `wx_chan_t` | 4 | `g_wx_chan_tbl[10]` ROM fff85b90 | mode byte + `bcd_freq_t` |
| `bt_dev_t` | 28 | `g_bt_dev_list[8]` 0x303C8, `g_bt_evt_dev` 0x3816A | 16-char name, 12 hex-char address |
| `bk_header_t` | 128 | type only | The backup header sits in `g_bk_group_buf` (0x33800, 512 B, reused for data). The clone header is at +2 inside `g_sci1_tx_buf` (0x37C2E, 131 B), and `g_clone_header` is a label there. Neither buffer is retyped |

**ROM default records (C).** fff82140–fff8238F is a run of `vfo_record_t`, which auto-analysis had typed as pointers:
- `g_vfo_def_air` (fff82140).
- `g_vfo_def_144_by_region[16]` (fff82150). Entry [0] is also the default memory record used by `mem_clear_all`.
- `g_vfo_def_band2` (fff82250).
- `g_vfo_def_430_by_region[16]` (fff82260).
- `g_vfo_def_850` (fff82360).
- Your `g_vfo_def_band2_reg_lo/hi`.

`g_vfo_default_ptr_tbl` (fff85be0) is `vfo_record_t*[5]`, one pointer per VFO band. `home_load_defaults` adds
`(region & 0xF) * 0x10` for bands 1 and 3, so those two tables are indexed by region nibble.

**Beep table correction.** `snd_beep_play` reads `fff85bf4 + 4·id − 4`, so `g_beep_seq_ptrs` starts at **fff85bf4**
(53 entries, ids 1–0x35). fff85bf0 is `g_vfo_default_ptr_tbl[4]`. The decompiler folds the −4 and prints
`g_vfo_default_ptr_tbl[id + 4]` in `snd_beep_play`; that is the same address, not the VFO table.

**Not made into structs.** DTMF memories (16 digit codes) and channel names (`char[16]`) are plain arrays, and wrapping
them in a struct would only add `.text` to every access. The RAM DTMF copies at 0x3881B also overlap your
`g_vfo_cur_band` label, a buffer that several functions share. The ROM region default images are full 96-byte `ee_state_block_t` at fff81f40/fa0/2000: the code loads that base and
copies from +1, skipping the region byte. Work list MB corrected this; the earlier "95 bytes at fff81f41" note was wrong.

**Table hygiene done in the same run.** Rows inside the new structs and six older rows inside larger arrays
(`g_link_rx_frame`, `g_bk_index`, `g_settings_blk`, `g_bt_evt_dev`, your `freq_entry_t`) now have an empty type.
`FTM150CheckTypes.java` reports **595/595 typed rows match the project**.
