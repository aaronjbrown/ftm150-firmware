# FTM-150 MAIN: program data types, applied by ghidra_scripts/FTM150ApplyTypes.java (ftm150_be).
#
# Started by hand in the GUI (2026-11-14: bcd_freq_t, vfo_record_t, vfo_working_t, the flag enums, ...);
# reviewed against the evidence notes and continued the same day. See docs/notes/main_types.md.
#
# Syntax (whitespace separated; text after the fixed columns is the comment):
#   enum   <name> <size>  <description...>
#     <MEMBER> <value> <C|I|?> <comment...>
#   struct <name> <size>  <description...>
#     <offset> <type> <field> <C|I|?> <comment...>       (type: any name DataTypeParser resolves)
#   relabel <addr> <expected current name> <new name>    (forced, stays USER_DEFINED)
#   retype  <addr> <type> <bytes to clear first>
#   delabel <addr> <name>                                 (remove a misplaced label)
# Types not listed here (vreg32_t, lcd_cell_t, pmg_entry_t, ...) are left untouched.
# Bit masks inside an enum are named *_MASK; single bits are named for the set state.

# ---------------------------------------------------------------- channel / VFO record (16 bytes)
enum chan_flags0_t 1  Record +0: used / VFO band / M-GRP / skip (settings_memory_map.md 3.1)
  CHAN_BAND_MASK    0x07 C  bits 0-2 = VFO band 0-4 (vfo_band_t)
  CHAN_MGRP         0x08 C  memory-group member (scanned when band_flags3 MGRP_MODE)
  PMG_LINK_MEM      0x10 C  PMG entry only: entry links to memory channel (pmg_link_t.mem_idx)
  CHAN_SCAN_SKIP    0x20 C  SCAN = NO
  CHAN_USED         0x80 C  channel present; cached per channel in g_mem_used_cache
  CHAN_FLAGS0_NONE        0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum chan_mode_flags_t 1  Record +1 / working +0: shift, split, AM/NARROW
  MODE_SHIFT_PLUS   0x01 C  shift direction 1 = +, 0 = -
  MODE_SHIFT_ON     0x02 C  repeater shift on
  MODE_SPLIT        0x04 C  odd split, TX frequency in +6..+8
  MODE_REVERSE      0x08 I  reverse active (cleared on store, & 0xF7)
  MODE_AM           0x10 C  RX MODE AM (fffb23c8)
  MODE_NARROW       0x20 C  FM BANDWIDTH narrow (fffb237a)
  MODE_ADMS_EDIT    0x40 I  ADMS-17 edit mark, no MAIN reader
  MODE_TX_ACTIVE    0x80 C  working copy only: transmitting (tx_start); masked off when loading a record
  CHAN_MODE_FLAGS_NONE    0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum sql_type_t 1  Record +5 / working +4: high nibble = squelch type 0-10 (index into g_sql_mode_word_tbl), low nibble = tune_step_t
  SQL_OFF           0x00 C
  SQL_TONE_ENC      0x10 C
  SQL_TONE_SQL      0x20 C
  SQL_REV_TONE      0x30 C  was 0x40 in the first draft
  SQL_DCS           0x40 C  added (type 4)
  SQL_PR_FREQ       0x50 C
  SQL_PAGER         0x60 C
  SQL_DCS_ENC       0x70 C  needs SQL EXPANSION
  SQL_TONE_DCS      0x80 C  needs SQL EXPANSION
  SQL_DCS_TSQL      0x90 C  needs SQL EXPANSION; was 0x80 (clashed with TONE_DCS)
  SQL_JR_FREQ       0xA0 C  only offered when region nibble >= 0xD (fffb34ce)
  SQL_STEP_MASK     0x0F C  low nibble = tune_step_t
  SQL_TYPE_MASK     0xF0 C

enum tune_step_t 1  Low nibble of record +5 (labels fff846be); STEP AUTO is band_flags3 AUTO_STEP
  STEP_5K           0x0 C
  STEP_6_25K        0x1 C
  STEP_8_33K        0x2 C
  STEP_10K          0x3 C
  STEP_12_5K        0x4 C
  STEP_15K          0x5 C
  STEP_20K          0x6 C
  STEP_25K          0x7 C
  STEP_50K          0x8 C
  STEP_100K         0x9 C
  STEP_AUTO_SHOWN   0xA C  menu index shown for AUTO; never stored in the record

enum tx_power_t 1  Record +9 / working +5: bits 6-7 TX power, bits 0-5 CTCSS tone index 0-49 (ROM fff83f33)
  TX_PWR_HIGH       0x00 C
  TX_PWR_MED        0x40 C
  TX_PWR_LOW        0x80 C
  TX_PWR_MASK       0xC0 C
  CTCSS_IDX_MASK    0x3F C  default 12 = 100.0 Hz

enum dcs_clk_t 1  Record +0xA / working +6: bits 0-6 DCS code index 0-103 (ROM fff83d27), bit 7 clock shift
  DCS_IDX_MASK      0x7F C  D023..D754 (list fff83d8f)
  DCS_CLOCK_SHIFT   0x80 C  menu CLOCK TYPE (fffb2e6d)
  DCS_CLK_NONE            0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum pr_disp_t 1  Record +0xB / working +7: PR FREQUENCY and memory display mode
  PR_FREQ_MASK      0x1F C  user CTCSS in 100 Hz units, 3-30 (fffb3ad2)
  DISP_NAME         0x80 C  memory display mode: 1 = name, 0 = frequency
  PR_DISP_NONE            0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum vfo_band_t 1  VFO band index (freq_get_vfo_band, rx edges g_band_*_freq_lut[32+band])
  BAND_AIR          0 C  108-137 MHz
  BAND_144          1 C  137-174 MHz
  BAND_220          2 C  174-400 MHz (general; incl. 222)
  BAND_430          3 C  400-550 MHz
  BAND_850          4 C  550-999 MHz

struct bcd_freq_t 3  3-byte BCD frequency; freq_bcd_cmp compares lo nibble, [1], [2], then the whole [0]
  0x00 byte mhz100_subkhz C  lo nibble 100 MHz digit; hi nibble sub-10 kHz code (0,2,3,4,5,6,8,A,B,C,D,E = +0..+8.75 kHz; g_subkhz_encode_lut)
  0x01 byte mhz10_1       C  10 MHz / 1 MHz digits
  0x02 byte khz100_10     C  100 kHz / 10 kHz digits

struct vfo_record_t 16  16-byte channel record: memory (A0:0x800+16n), VFO/Home/resume slots, PMG inline entries
  0x00 chan_flags0_t     band_chan_flags  C
  0x01 chan_mode_flags_t mode_shift_flags C  bit 7 unused in the record
  0x02 bcd_freq_t        rx_freq          C
  0x05 sql_type_t        sql_step         C  hi nibble sql type, lo nibble tune_step_t
  0x06 bcd_freq_t        tx_freq          C  split TX frequency (MODE_SPLIT)
  0x09 tx_power_t        tone_txpwr       C  CTCSS index + TX power
  0x0A dcs_clk_t         dcs_clk_shift    C
  0x0B pr_disp_t         pr_freq_disp     C
  0x0C ushort            rpt_offset_50khz C  BE, 0-1999 (0.00-99.95 MHz); mem_offset_to/from_bcd
  0x0E ushort            reserved_e       I  0 in all defaults and captures; only ever copied

enum work_ui_flags_t 1  vfo_working_t +0xB
  WK_STEP_10CH      0x01 C  memory step of 10 channels (dial_fast_step_toggle)
  WK_RX_INHIBIT     0x02 I  band_eval_rx_inhibit
  WK_STEP_5MHZ      0x04 C  5 MHz dial step (vfo_calc_dial_step: multiplier x 5; disp_freq_digits blanks the kHz digits); set only by the uncalled dial_step_5mhz_toggle fffa2bc8, so never set in V01.03
  WK_STEP_1MHZ      0x10 C  1 MHz dial step (dial_fast_step_toggle, vfo_calc_dial_step)
  WK_NO_MEMORY      0x40 C  no usable memory (set in mem_band_step, shown by disp_put_mem_empty)
  WK_HOME_REC       0x80 C  current record is the Home record (band_get_cur_rec_ptr; set on PTT in dual watch)
  WORK_UI_FLAGS_NONE      0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum work_hold_flags_t 1  vfo_working_t +0xC
  WK_HOLD           0x01 C  dual receive held on the Home channel (evt_dual_rx_home_busy_*, txrx_ptt_home_transition); not set by a scan
  WORK_HOLD_FLAGS_NONE    0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

struct vfo_working_t 16  Per-band working state (A 0x304f8, B 0x30508), built from the current record by band_load_cur_record
  0x00 chan_mode_flags_t   mode_shift_flags C  record +1, bit 7 = MODE_TX_ACTIVE
  0x01 bcd_freq_t          rx_freq          C  current (tuned) frequency
  0x04 sql_type_t          sql_step         C  record +5
  0x05 tx_power_t          tone_txpwr       C  record +9
  0x06 dcs_clk_t           dcs_clk_shift    C  record +0xA
  0x07 pr_disp_t           pr_freq_disp     C  record +0xB
  0x08 vfo_band_t          vfo_band         C  freq_get_vfo_band
  0x09 vfo_band_t          prev_vfo_band    C  vfo_save_prev_freq
  0x0A byte                rf_hw_state      I  jump/RF class
  0x0B work_ui_flags_t     ui_mode_flags    I
  0x0C work_hold_flags_t   sql_scope_flags  I
  0x0D byte                status_flags_d   I  runtime flags (bit 6 rx_a_on_busy sets it, rx_a_idle_tick clears it)
  0x0E sql_mode_word_t     sql_mode_word    C  g_sql_mode_word_tbl[type]; 0x2040/0x4020 swapped by reverse

# ---------------------------------------------------------------- operating-state block flags (EE A0:0xE0-0xFF, RAM 0x39832-0x39851)
# Per-band pairs: band A at EE 0xE0+n (0x39832+n), band B at EE 0xF0+n (0x39842+n), indexed with g_band_ofs (0/0x10).
# 0xE8-0xEB and 0xF8-0xFB are NOT A/B pairs: each is a separate global byte.

enum band_flags1_t 1  EE 0xE1/0xF1 (g_band_flags1_a/_b)
  BAND_FLAG1_WX_MODE      0x08 C  WX channel mode (wx_mode_toggle, wx_load_channel): current record = g_wx_rec; VFO limits forced to band 1
  BAND_FLAG1_XBAND_RPT    0x40 C  band B byte only (0x39843): cross-band repeat; a signal on one band keys the other (rx_a/b_on_busy -> tx_start). Toggled by F+PMG at power-on (boot_key_toggle_xband_rpt)
  BAND_FLAGS1_NONE        0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum band_flags2_t 1  EE 0xE2/0xF2 (g_band_flags2_a/_b)
  BAND_FLAG2_PRIO_REVERT  0x01 C  PRIORITY REVERT menu (fffb3c99)
  BAND_FLAG2_DW_HOME      0x02 I  tested by evt_dual_rx_home_busy_* (set: end dual receive and stay on Home) and txrx_ptt_home_transition; no setter found, ROM default 0
  BAND_FLAG2_SCAN         0x04 C  scan running (scan_vfo/wx_begin, key_*_scan_hold set; scan end / stop clear)
  BAND_FLAG2_DIR_DOWN     0x08 C  scan/step direction: set when the dial step is negative (vfo_step_band_*, dial_*_step, tone_search)
  BAND_FLAG2_SAVED_RECALL 0x10 C  copy of band_flags4 MEM_RECALL saved while the band scope runs
  BAND_FLAG2_SCAN_WX_CHK  0x20 C  the running scan also checks the WX channels every 5 s (set at scan start when WX ALERT is on and not all WX channels are skipped)
  BAND_FLAG2_WX_ALERT     0x40 C  WX ALERT menu, both bands (fffb3bae)
  BAND_FLAG2_DUAL_RX      0x80 C  DUAL RECEIVE (dual watch) on: dual_rx_start/stop from menu_dual_rx_mode_change
  BAND_FLAGS2_NONE        0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum band_flags3_t 1  EE 0xE3/0xF3 (g_band_flags3_a/_b)
  BAND_FLAG3_SQL_EXP      0x01 C  SQL EXPANSION, both bands (fffb3985)
  BAND_FLAG3_AUTO_STEP    0x08 C  STEP = AUTO in VFO (fffb2d46)
  BAND_FLAG3_AUTO_RXMODE  0x10 C  RX MODE = AUTO in VFO (fffb23c8)
  BAND_FLAG3_MGRP_MODE    0x20 C  memory-group mode: memory step/scan only M-GRP channels (mem_toggle_mg)
  BAND_FLAG3_MEM_BAND     0x40 I  memory band-select mode: step only channels of g_mem_band (mem_band_step)
  BAND_FLAG3_PMG_MODE     0x80 C  PMG mode (pmg_mode_enter/toggle)
  BAND_FLAGS3_NONE        0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum band_flags4_t 1  EE 0xE4/0xF4 (g_band_flags4_a/_b)
  BAND_FLAG4_AUX_REC      0x01 C  current record = g_aux_rec (scratch): set by scope_setup and pmg_mode_enter, cleared by scope_exit/pmg_mode_exit. Was BAND_FLAG4_WX_REC
  BAND_FLAG4_RPT_ARS      0x04 C  RPT ARS (fffb2a07)
  BAND_FLAG4_PMS_LIMITS   0x08 I  band limits come from a PMS L/U pair (pms_load_limits_from_mem sets 0x18; vfo_load_band_limits clears)
  BAND_FLAG4_MEM_RECALL   0x10 C  memory channel tuned like a VFO between PMS limits; set together with PMS_LIMITS by pms_load_limits_from_mem fff888bc
  BAND_FLAG4_SCAN_KEY_20  0x20 ?  tested only by scan_key_start
  BAND_FLAG4_SCOPE_MEM    0x40 I  band scope spans memory channels (scope_setup_mem_range sets, _vfo_range clears)
  BAND_FLAGS4_NONE        0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum scope_flags_t 1  EE 0xE5/0xF5 (g_scope_flags_a/_b)
  SCOPE_SAVED_PMG         0x04 I  pmg_mode_enter saves state here, pmg_mode_exit restores
  SCOPE_BAND_SCOPE        0x20 C  BAND SCOPE menu, per band (fffb1e58); polarity I
  SCOPE_SAVED_DUAL_RX     0x40 C  band_flags2 DUAL_RX saved while the scope runs (scope_save/restore_band_state)
  SCOPE_FLAGS_NONE        0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum audio_cfg_flags_t 1  EE 0xE8 (g_audio_cfg_flags)
  AUDIO_DATA_9600         0x08 C  DATA SPEED 9600 bps (fffb3d8d)
  AUDIO_CFG_BIT5          0x20 ?  cleared by settings_factory_init
  AUDIO_FRONT_SP_MUTE     0x40 C  FRONT SP MUTE (fffb2f41)
  AUDIO_ATT_A             0x80 C  receive setting AUTO, both bands (long press of the S-DX key); not an attenuator
  AUDIO_CFG_FLAGS_NONE    0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum main_band_flags_t 1  EE 0xE9 (g_main_band_flags)
  MAINB_SUBBAND_MUTE_MASK 0x03 C  SUBBAND MUTE, both bits together (fffb24d2)
  MAINB_BT_CONNECTED      0x08 I  set by bt_connected / bt_st4_search, cleared by bt_clear_list_wait / menu
  MAINB_SAVED_MAIN        0x20 I  main-band bit saved while cross-band repeat is on
  MAINB_MAIN_BAND         0x40 C  which band is the main band
  MAINB_POWERED           0x80 C  set at boot (main), cleared on normal power-off (pwr_off_sequence)
  MAIN_BAND_FLAGS_NONE    0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum key_state_flags_t 1  EE 0xEA (g_key_state_flags)
  KEYST_AUDIO_HOLD        0x01 I  audio_activity_hold, snd_init_step_timer
  KEYST_DCS_RX_INV        0x02 C  invert DCS receive polarity (isr_tpu3_tgi3a fffb5cd7); no writer except EE load
  KEYST_DCS_TX_INV        0x04 C  invert DCS transmit polarity (tone_setup_band fffb535d, isr_tpu3_tgi3a fffb5943); no writer except EE load
  KEYST_PTT_SWAPPED       0x10 C  PTT moved to the other band (key_fn_swap_ptt, ptt_ext_press; cleared by txrx_ptt_swap_cancel, link_tick)
  KEYST_LOCK              0x80 C  LOCK on: a short power-key press toggles it (pwrkey_poll); cleared by key_check_reset_code
  KEY_STATE_FLAGS_NONE    0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum vm_beep_flags_t 1  EE 0xEB (g_vm_beep_flags)
  VMB_DTMF_2              0x02 ?  dtmf_key_handler
  VMB_VM_RX_MUTE          0x04 C  VOICE MEMORY > RX MUTE, INVERTED: set = RX MUTE OFF, clear = ON (default; RX audio muted while the voice unit plays) (fffb457e, menu_scr_voice_memory, audio_eval_rx_gates)
  VMB_BEEP_ON             0x08 C  BEEP on (with g_misc_flags_fb BEEP_LEVEL2)
  VMB_RX_POLL_20          0x20 ?  band0/1_task_rx_poll
  VMB_VM_LANG_JP          0x40 C  VOICE MEMORY > LANGUAGE 1 = JAPANESE (order I)
  VM_BEEP_FLAGS_NONE      0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum memlist_flags_t 1  EE 0xF8 (g_memlist_flags)
  MEML_ATT_B              0x01 C  S-DX on, both bands: PORTA.2 high, second RF bias and calibration set
  MEML_AUDIO_2            0x02 ?  audio_path_rx/tx
  MEML_LIST_MODE          0x40 C  MEMORY LIST MODE (fffb2629)
  MEML_KEY_80             0x80 C  receive setting ASP, needs PORTB.7 low
  MEMLIST_FLAGS_NONE      0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum bt_dial_flags_t 1  EE 0xF9 (g_bt_dial_flags)
  BTD_BT_SUB2             0x01 C  Bluetooth menu sub-item 2 toggle (menu_chg_bluetooth)
  BTD_BT_ON               0x02 C  Bluetooth on (menu_chg_bluetooth)
  BTD_AUTO_DIALER         0x04 C  AUTO DIALER (fffb22be)
  BTD_SUB_BAND            0x08 C  SUB BAND, 1 = OFF, 0 = ON (sub_band_set_off/on; menu_scr_sub_band fffb90fd)
  BTD_PC_PROBED           0x80 I  set by pccmd_probe_at_boot
  BT_DIAL_FLAGS_NONE      0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum misc_flags_fb_t 1  EE 0xFB (g_misc_flags_fb)
  MISC_VM_LAST30          0x01 C  VOICE MEMORY > PLAY/REC: 1 = LAST 30 s, 0 = FREE 5 min
  MISC_PMG_ACTIVE         0x02 C  PMG mode on either band (pmg_mode_enter/exit; evt_pmg_*)
  MISC_PMG_AUTO           0x04 C  PMG: 1 = AUTO MODE, 0 = MANUAL MODE (popups 0x53/0x54, scope_key_long fff9d3a6; tested by evt_pmg_select_a/b)
  MISC_SCOPE_ACTIVE       0x08 I  band scope running (scope_setup sets, scope_exit clears); blocks boot_key_toggle_xband_rpt
  MISC_BEEP_LEVEL2        0x10 C  BEEP level 2 (with vm_beep_flags BEEP_ON)
  MISC_MENU_CAT_SCREEN    0x40 C  SETUP opens at and returns to the category screen (menu_enter_setmode, menu_key_back); toggled by F+BAND at power-on (boot_key_toggle_menu_cat_screen)
  MISC_FLAGS_FB_NONE      0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

# ---------------------------------------------------------------- other flag bytes the first draft started
enum sys_flags_t 1  0x393cc g_sys_flags
  SYS_BOOT_REASON_MASK    0x03 C  boot from deep standby / software reset (DPSBKR0)
  SYS_TASK_DUE_4          0x04 I  band task due (isr_tpu2_tgi2a)
  SYS_TASK_DUE_8          0x08 I  band task due (isr_tpu2_tgi2a)
  SYS_REDRAW              0x10 C  redraw request
  SYS_FLAG_BAND_A         0x20 C  band A selected (current band)
  SYS_EE_BUSY             0x40 C  EEPROM bus busy
  SYS_STATE_DIRTY         0x80 C  state block dirty (cleared only by the save fff982d6)
  SYS_FLAGS_NONE          0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum ee_ctl_flags_t 1  0x39797 g_ee_ctl_flags
  EE_FLAG_WRITE           0x04 C  transfer direction 1 = write
  EE_FLAG_PWRFAIL         0x08 C  power-fail pending (ISR fff8fd7a, ee_stop_finish)
  EE_CTL_FLAGS_NONE       0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

# ---------------------------------------------------------------- fixes to the first draft
relabel 00030278 g_wx_rec_a      g_aux_rec_a
relabel 00030288 g_wx_rec_b      g_aux_rec_b
relabel 00030238 g_special_rec_a g_wx_rec_a
relabel 00030248 g_special_rec_b g_wx_rec_b
retype  fff82390 bcd_freq_t[37] 111
retype  00039835 band_flags3_t 1
retype  0003983b main_band_flags_t 1

# ---------------------------------------------------------------- RAM-only UI / TX flag bytes 0x397A1-0x397C3 and 0x393CD (2026-11-14)
# Not saved to EEPROM. Most bytes collect unrelated bits; the byte name follows the main user. See docs/notes/main_types.md section 5.
enum ui_misc_flags_t 1  0x393cd g_ui_misc_flags
  UIM_DIGIT_HOLD          0x01 I  digit key held during VFO/memory direct entry (key_*_digit_hold set, key_*_digit clear)
  UIM_ADJ_ALT             0x02 I  adjust/voltage screen shows the alternate value (adj_store_measurement, adj_item6/7, pwr_supply_voltage_poll)
  UIM_SEARCH_FREE         0x04 I  memory search looks for a free slot (mem_search_next_free; mem_clear_all copies SYS_TASK_DUE_8)
  UIM_SEARCH_USED         0x08 ?  memory search for used slots (mem_scan_list_empty); also toggled by snd_beep_play
  UI_MISC_FLAGS_NONE      0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum edit_mode_flags_t 1  0x397a1 g_edit_mode_flags
  EDM_DENT_ACTIVE         0x02 C  direct entry running (dent_start sets; dent_commit_* / dent_key_* clear)
  EDM_TONE_DELAYED        0x04 I  delayed tone start pending (snd_tone_delayed_start sets, snd_beep_stop clears)
  EDM_DTMF_SEQ            0x08 ?  cleared by dtmf_seq_load_start
  EDM_DTMF_EMPTY          0x10 I  all DTMF memories empty (dtmf_check_all_empty)
  EDM_MEDIT_ACTIVE        0x40 C  memory/Home edit running (medit_begin_rx_freq sets; medit_commit_*, memlist_key_back clear)
  EDM_DTMF_MENU           0x80 I  DTMF menu entered (menu_dtmf_on_enter sets, menu_exit clears); tested by band TX tasks
  EDIT_MODE_FLAGS_NONE    0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum ui_flags_a4_t 1  0x397a4 g_ui_flags_a4
  UIA4_RESET_CODE_1       0x01 ?  key_check_reset_code
  UIA4_RESET_CODE_2       0x02 ?  key_check_reset_code; tested by key dispatch
  UIA4_SQL_READ           0x04 I  squelch threshold read in progress (sql_rx1/2_set_read, adj_item7_sql)
  UIA4_VU_SPEAKING        0x08 C  voice unit speaking (vu_cmd80_speak_flagged sets, vu_speech_end clears)
  UIA4_SPK_MUTED          0x10 I  speaker muted (audio_speaker_mute); sent to SUB by link_build_data_frame
  UIA4_MONITOR_B          0x20 C  band B MONITOR latch: key 0x19 toggles, g_sql_hold_b = 60; cleared on menu/memlist entry
  UIA4_DIALOG             0x40 C  full-screen confirm/progress dialog (backup, clone, delete, FVS clear, memory write)
  UI_FLAGS_A4_NONE        0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum ui_flags_a5_t 1  0x397a5 g_ui_flags_a5
  UIA5_POPUP_KEY          0x02 C  LOCK / UNLOCK / MUTE popup shown (disp_popup_lock/unlock/mute; timer 0x3954F)
  UIA5_LINK_ABORT         0x04 C  backup/clone aborted (bk_check_link_abort, clone_abort set; *_start clear)
  UIA5_KEY_8              0x08 ?  set by key_short/long_dispatch, cleared by audio_speaker_mute
  UIA5_MONITOR_A          0x20 C  band A MONITOR latch: key 0x18 toggles, g_sql_hold_a = 60
  UI_FLAGS_A5_NONE        0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum activity_flags_t 1  0x397a9 g_activity_flags
  ACT_MUTE                0x02 C  MUTE on: key 0x29 toggles it (key_short_dispatch fff9b0f2); audio_eval_rx_gates mutes
  ACT_UI_A                0x10 I  band A UI activity (ui_activity_a; cleared by timers_countdown_20hz)
  ACT_UI_B                0x20 I  band B UI activity
  ACT_POWERON_KEY         0x40 C  F+PMG held at power-on (boot_scan_poweron_keys; boot_key_toggle_xband_rpt)
  ACT_LINK_TX_DUE         0x80 I  link frame to SUB due (link_tick sets, link_schedule_tx clears)
  ACTIVITY_FLAGS_NONE     0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum ui_flags_ad_t 1  0x397ad g_menu_disp_flags
  MDF_BT_DISCONNECT       0x02 C  "Not Connected" line (bt_on_connect_fail sets, bt_msg_wait clears)
  MDF_BT_PAIR_TIMEOUT     0x04 C  "No Device" line: Bluetooth search timed out (bt_search_timeout)
  MDF_SHUTDOWN            0x08 I  power-off / reset in progress (pwr_off_sequence, sys_software_reset, key_check_reset_code)
  MDF_VALUE_LINE          0x40 I  menu value line needs drawing (menu_disp_* set, menu_build_screen clears)
  MDF_ENTER               0x80 I  ENTER pressed in a menu item (menu_key_enter sets, menu_on_dial clears)
  UI_FLAGS_AD_NONE        0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum bk_mic_flags_t 1  0x397b3 g_bk_mic_flags
  BKM_MIC_KEY_HOLD        0x04 I  mic key held / TX power or soft-key assign (mic_*_key set)
  BKM_POLL_DUE            0x08 I  input poll due (isr_tpu2_tgi2a sets, io_poll_inputs clears)
  BKM_GROUP_BUSY          0x20 C  backup/clone group transfer running (bk_restore_group, clone_*_poll)
  BK_MIC_FLAGS_NONE       0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum tone_search_flags_t 1  0x397b5 g_tone_search_flags
  TSR_RUN_B               0x40 C  tone search running on band B (tone_search_start sets, ptt_commit_pending_channel clears)
  TSR_RUN_A               0x80 C  tone search running on band A (tone_search_start sets, ptt_commit_pending_channel clears)
  TONE_SEARCH_FLAGS_NONE  0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum tx_misc_flags_t 1  0x397bb g_tx_misc_flags
  TXM_KNOB_B_SHOWN        0x01 I  band B VOL/SQL bar shown (enc_knob_b_vol_sql sets, timers clear)
  TXM_KNOB_A_SHOWN        0x02 I  band A VOL/SQL bar shown
  TXM_VOX_TX              0x08 C  TX was started by VOX (tx_start fff899f7; audio_path_tx then selects the VOX mic)
  TXM_BT_40               0x40 C  link_send_frame asks SUB for the paired list (bt_st0_wait sets, bt_st0_wait2 clears)
  TXM_BT_80               0x80 I  Bluetooth module present; menu_chg_bluetooth and menu_disp_bluetooth refuse or grey the item when clear
  TX_MISC_FLAGS_NONE      0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum rf_cal_flags_t 1  0x397be g_rf_cal_flags
  RFC_ADJ_OVERRIDE        0x02 I  PLL 0 runs on the 45.9 MHz reference (ADC GPIO1 high); set by spur lookup, adjust mode, PC command 0x39
  RFC_SPK_4               0x04 ?  audio_speaker_mute
  RFC_PCCMD_FB            0x08 C  PC command 0xFB: no FM modulation at TX tuning; tested by pll_tune_current_band
  RFC_RX_TUNE_SCHED       0x10 I  TX audio ADC clock and PLL are running (rf_commit_tune_sched_rx)
  RFC_DIAL_EVT            0x20 I  dial/step event pending (dial_evt_*, key_home_*, key_vfo_step clear)
  RF_CAL_FLAGS_NONE       0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum dial_scope_flags_t 1  0x397c3 g_dial_scope_flags
  DSF_PTT_SWAP_KEY        0x01 I  PTT-swap key held (key_fn_swap_ptt sets, _release clears); audio_path_tx
  DSF_MIC_PKEY            0x02 I  mic P-key: front sets, rear clears (mic_*_pkey_function)
  DSF_SCOPE_MEM           0x04 I  scope sweep over memories (scope_start_mem sets; scope_* clear)
  DSF_SCOPE_ALL_FIT       0x10 C  all memory channels fit the scope (scope_start_mem); dial A is then ignored
  DSF_DIAL_A              0x20 C  the last step came from dial A (dial_on_rotate); key and memory steps clear it
  DSF_SCOPE_BLINK_ON      0x40 C  scope marker visible: 1 s on, 0.5 s off (timers_countdown_20hz, disp_build_frame_b_scope)
  DSF_BAND_INIT           0x80 I  set by band_validate_and_init
  DIAL_SCOPE_FLAGS_NONE   0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

# layout words after the state block: typed with the user's name_layout_t (settings_memory_map.md 3.3)
relabel fff858fc ptr_table_FFF858FC g_task_band0_tbl

# ---------------------------------------------------------------- RAM flag bytes 0x39796-0x3979F and 0x397CC (2026-11-14, docs/notes/main_types.md section 6)
enum rf_audio_flags_t 1  0x39796 g_rf_audio_flags
  RFA_AUDIO_MUTED         0x01 I  audio muted (audio_mute_set/clear); set by rf_path_tx_common on TX, cleared by rf_retune_current
  RFA_RX_SWAP             0x08 C  receiver mapping: band A uses RX1 when set, RX2 when clear (meter_build_tables, data_rx_select); set by rx_b_on_busy
  RFA_TONE_40             0x40 ?  tone generator phase (isr_tpu3_tgi3a, tone_setup_band)
  RFA_TONE_80             0x80 ?  tone generator phase (isr_tpu3_tgi3a, tone_setup_band)
  RF_AUDIO_FLAGS_NONE     0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum snd_key_flags_t 1  0x39798 g_snd_key_flags
  SKF_TX_MOD_ON           0x02 I  TX modulation on (tx_mod_state sets, tx_power_drive_off clears)
  SKF_ENTRY_FREQ          0x04 I  frequency set from direct entry, pending record reload (vfo_set_freq_from_entry / band_load_cur_record)
  SKF_KEY_BAND_B          0x08 I  last panel key came from the band-B side (key_evt_*_b set, key_evt_*_a clear)
  SKF_BEEP_PLAYING        0x10 C  beep or tone playing (snd_beep_play sets; snd_beep_stop, dtmf_send_digit clear)
  SKF_SCI6_RX             0x20 I  SCI6 byte received (isr_sci6_rxi sets, timers_countdown_20hz clears)
  SKF_MIC_KEY_HELD        0x80 I  front mic key held (mic_front_key_91 sets; mic key scan/repeat clear)
  SND_KEY_FLAGS_NONE      0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum tx_key_flags_t 1  0x3979b g_tx_key_flags
  TKF_MONI_TONE           0x08 C  DTMF memory playing from the menu (key_fn_moni_or_dtmf sets, snd_beep_stop clears)
  TKF_MONITOR_10          0x10 C  SQL OFF key held (key_fn_toggle_monitor; mic key scan clears on release)
  TKF_MONITOR_20          0x20 C  SQL OFF latched (key_fn_toggle_monitor toggles)
  TKF_SOFT_RESET          0x40 I  set by boot_soft_reset
  TKF_TOT_EXPIRED         0x80 C  TX time-out expired (txrx_tot_expire sets; tx_load_tot_timer and rx tasks clear)
  TX_KEY_FLAGS_NONE       0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum ui_mode_flags2_t 1  0x3979c g_ui_mode_flags2
  UM2_SCI6_RX             0x01 I  set by isr_sci6_rxi
  UM2_DENT_ACTIVE         0x02 C  VFO/memory direct entry running (vfo_direct_entry, mem_direct_entry; cleared on error, menu, PTT)
  UM2_ACTION_LIST         0x04 I  action list / selection open (memlist_open_actions, menu_key_enter, bt_select_paired_dev)
  UM2_TICK_10             0x10 I  toggled by tick_soft_timers
  UM2_TPU2_TICK           0x20 I  set by isr_tpu2_tgi2a, cleared by pwr_off_sequence
  UM2_LINK_TX             0x40 I  set by link_schedule_tx
  UI_MODE_FLAGS2_NONE     0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum tick_flags_t 1  0x3979d g_tick_flags
  TKS_MAIN_RUNNING        0x01 I  set by main, cleared by pwrkey_poll
  TKS_POPUP_DRAWN         0x02 I  popup text drawn (disp_build_popup_text)
  TKS_SCI1_TX_DONE        0x04 C  SCI1 transmit finished (sci1_txi_isr sets, sci1_tx_start clears)
  TKS_TICK_10             0x10 I  soft-timer tick (tick_soft_timers sets, ui_event_tick clears)
  TKS_TICK_20             0x20 I  soft-timer tick (tick_soft_timers sets, ui_event_tick clears)
  TKS_REAR_MIC_PHASE      0x40 I  rear mic key scan phase (mic_rear_key_scan)
  TKS_FRONT_MIC_PHASE     0x80 I  front mic key scan phase (mic_front_key_scan); set at sys_init_and_run
  TICK_FLAGS_NONE         0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum dial_flags_t 1  0x3979f g_dial_flags
  DLF_TONE_FREQ_EDIT      0x01 I  tone/SQL frequency menu edit (menu_tone_sql_freq_on_enter sets; menu exit/back clear)
  DLF_DIR_DOWN            0x08 C  last dial/key step was down (*_down set, *_up clear); read by 77 functions
  DLF_RX_BUSY_EVT         0x20 I  cross-band repeat: a signal is being relayed (rx_a/b_on_busy set, band*_task_rx_busy clear); opens the TX audio gain (mic_gain_apply_setting)
  DIAL_FLAGS_NONE         0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum sys_state_flags_t 1  0x397cc g_sys_state_flags
  SSF_CLONE_RX            0x01 C  cable clone receive running (clone_rx_start sets, clone_stop clears)
  SSF_CLONE_TX            0x02 C  cable clone send running (clone_tx_start)
  SSF_SPECIAL_MODE        0x04 I  set by key_check_reset_code; read by 19 functions (display, rx inhibit, TX end)
  SSF_POWERON_KEY         0x08 I  F+V/M held at power-on (boot_scan_poweron_keys): arms the number codes in key_check_reset_code
  SSF_PC_PROBE            0x10 I  set by pccmd_probe_at_boot; read by TX/RX tasks, ARS, audio (29 functions)
  SSF_INIT_20             0x20 ?  set by sys_init_and_run
  SSF_DEST_INVALID        0x40 C  destination code does not match the ROM (dest_code_to_region)
  SYS_STATE_FLAGS_NONE    0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

# ---------------------------------------------------------------- UI event bitmaps 0x393FB-0x393FD (2026-11-14, docs/notes/main_types.md section 7)
# Producers set a bit; ui_evt_poll / evt_band_dispatch / evt_pmg_dispatch consume them highest bit first.
enum key_evt_flags_t 1  0x393fb g_key_evt_flags (consumer ui_evt_poll)
  KEV_DIAL_B              0x01 C  dial event band B (enc_dial_b_event -> dial_evt_band_b)
  KEV_DIAL_A              0x02 C  dial event band A (enc_dial_a_event -> dial_evt_band_a)
  KEV_HOLD_B              0x04 C  key hold B / rear (mic_key_repeat_tick -> key_evt_hold_b)
  KEV_HOLD_A              0x08 C  key hold A / front (-> key_evt_hold_a)
  KEV_PRESS_B             0x10 C  key press B / rear mic (mic_rear_key_scan, mic_rear_post_key -> key_evt_press_b)
  KEV_PRESS_A             0x20 C  key press A / front mic (-> key_evt_press_a)
  KEV_PTT                 0x40 C  PTT event (txrx_post_ptt_event -> txrx_ptt_event)
  KEV_BANDS_RELOAD        0x80 C  reload both bands (sys_init_and_run -> evt_bands_reload)
  KEY_EVT_FLAGS_NONE      0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum band_evt_flags_t 1  0x393fc g_band_evt_flags (consumer evt_band_dispatch; 0 -> evt_pmg_dispatch)
  BEV_DIAL_B              0x01 C  dial event band B (evt_dial_dispatch)
  BEV_DIAL_A              0x02 C  dial event band A
  BEV_DUAL_RX_CHECK_B     0x04 C  dual receive: look at Home, band B (evt_dual_rx_check_b)
  BEV_DUAL_RX_CHECK_A     0x08 C  dual receive: look at Home, band A (evt_dual_rx_check_a)
  BEV_HOME_BUSY_B         0x10 C  dual receive: Home busy, band B (evt_dual_rx_home_busy_b)
  BEV_HOME_BUSY_A         0x20 C  dual receive: Home busy, band A (evt_dual_rx_home_busy_a)
  BEV_DUAL_RX_RESUME_B    0x40 C  dual receive: back to the working channel, band B (dual_rx_resume_b)
  BEV_DUAL_RX_RESUME_A    0x80 C  dual receive: back to the working channel, band A (dual_rx_resume_a)
  BAND_EVT_FLAGS_NONE     0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

enum pmg_evt_flags_t 1  0x393fd g_pmg_evt_flags (consumer evt_pmg_dispatch)
  PEV_SELECT_A            0x01 C  evt_pmg_select_a
  PEV_SELECT_B            0x02 C  evt_pmg_select_b
  PEV_REFRESH_B           0x04 C  evt_pmg_refresh_b
  PEV_REFRESH_A           0x08 C  evt_pmg_refresh_a
  PEV_SWEEP_B             0x20 C  evt_pmg_sweep_b
  PEV_SWEEP_A             0x40 C  evt_pmg_sweep_a (band0_task_rx_poll sets it at substate 0x14)
  PEV_DIAL_393FD          0x80 C  dial_evt_393fd_handler
  PMG_EVT_FLAGS_NONE      0x00 C  no bit set (named so that Ghidra prints == 0 as this, not as ~(all members))

# ---------------------------------------------------------------- documented record structs (2026-11-14, docs/notes/main_types.md section 8)
struct band_rt_t 16  Per-band runtime block: A 0x30564, B 0x30574 (B = A + 0x10)
  0x00 bcd_freq_t lim_lo         C  lower band edge (g_band_lower_freq_lut or PMS L)
  0x03 bcd_freq_t lim_hi         C  upper band edge (g_band_upper_freq_lut or PMS U)
  0x06 byte       task_state     C  band task state, index into g_task_band0/1_tbl
  0x07 byte       rx_settle_cnt  I  RX settle/poll down-counter
  0x08 byte       smeter         C  S-meter level 0-10 (meter_smeter_poll)
  0x09 byte       smeter_shown   C  displayed level, moves toward smeter_target
  0x0A byte       smeter_target  C  target level, 0 when squelched
  0x0B byte       ui_act_tmr     I  UI activity timer 0x3c
  0x0C byte       rx_timer       I  0x18 after retune
  0x0D byte       tick_cnt       I  down-counter in isr_tpu2_tgi2a
  0x0E byte       vfo_saved_mask I  bit n = VFO band n record saved
  0x0F byte       unused_f       ?  no references

struct band_scan_t 16  Per-band scan / scope block: A 0x30584, B 0x30594
  0x00 byte       scan_resume     I  scan resume value (ROM fff807f1[dual_rx_interval])
  0x01 byte       scan_dwell      I  scan dwell timer (30 on hit)
  0x02 byte       home_hold_tmr   C  Home hold in dual receive, 100 x 50 ms
  0x03 byte       scan_resume_tmr I  20/60/100 by scan resume mode
  0x04 byte       tone_dec_tmr    I  tone decoder timer
  0x05 byte       bell_tmr        I  bell / tone-hit timer 0x3c
  0x06 byte       scope_cur_ch    I  scope current channel (centre 60)
  0x07 byte       tone_hold_tmr   I  tone-detect hold timer
  0x08 char       dial_steps      C  signed dial step count (+1/-1)
  0x09 byte       wx_alert_tmr    C  WX-alert check interval while scanning, 100 x 50 ms
  0x0A byte       scope_first_ch  C  scope window first channel
  0x0B byte       scope_last_ch   C  scope window last channel
  0x0C bcd_freq_t prev_freq       C  previous frequency (vfo_save_prev_freq, vfo_classify_freq_jump)
  0x0F byte       hold16_tmr      I  hold timer 0x10

struct tone_dec_t 16  Per-band CTCSS decoder: A 0x39860, B 0x39870 (tone_dec_set_ctcss_window)
  0x00 ushort win_hi       C  upper limit P + P/100 for the mean of two periods
  0x02 ushort win_wide_hi  C  single-period upper limit P + P/8
  0x04 ushort win_lo       C  lower limit P - P/100 for the mean of two periods
  0x06 ushort win_wide_lo  C  single-period lower limit P - P/8
  0x08 ushort min_period   C  3/4 of the nominal period; the compare that should use it does not
  0x0A ushort match_cnt    C  consecutive-match counter
  0x0C ushort bit_hist     C  in-window bit history (popcount gate)
  0x0E byte   edge_idx     C  edge history index 0-15
  0x0F byte   unused_f     ?

struct wx_chan_t 4  ROM WX channel entry (fff85b90, 10 entries 162.550-163.275 MHz)
  0x00 chan_mode_flags_t mode C  copied to record +1
  0x01 bcd_freq_t        freq C

struct bk_header_t 128  Backup / clone header block (main_backup_content.md section 3, in the ftm150-backup repo; clone copy at 0x37C30)
  0x00 char[7]    magic        C  "AH086$\0" (ROM fff83c7e)
  0x07 byte       pad_7        C  0
  0x08 byte       market_code  C  EE 0x47F, must equal ROM fff807fd
  0x09 byte       variant_code C  EE 0x47D (bit7 kept in g_dest_strap_flags)
  0x0A byte       fw_version   C  ROM fff807f8 = 0x01
  0x0B byte[116]  reserved     C  0
  0x7F byte       sum8         C  sum of bytes 0-6 + [8] + [9] + [10]

struct bt_dev_t 28  Bluetooth paired device (RAM only, 8 at 0x303C8; filled from SUB frames)
  0x00 char[16] name      C
  0x10 char[12] addr_hex  C  12 hex characters

struct band_ee_t 16  State block per-band mode block: band A EE 0xC0 (RAM 0x39812), band B EE 0xD0 (0x39822)
  0x00 byte       mode             C  0 VFO, 1 memory, 2 Home
  0x01 byte       saved_mode       I  mode saved on scope entry
  0x02 ushort     mem_ch           C  memory channel 0-1098
  0x04 vfo_band_t vfo_band         C
  0x05 byte       wx_ch            I  WX channel index
  0x06 byte       wx_scan_start_ch C  WX channel at the start of a WX-alert check
  0x07 byte       dtmf_slot        C  selected DTMF memory 0-8
  0x08 byte       sql_level        C  squelch 0-16
  0x09 byte       scan_resume_mode I  3 -> 60, 4 -> 100, else 20 ticks
  0x0A byte       prev_mode        C  previous mode
  0x0B byte       dual_rx_interval C  DUAL RX INTERVAL 0-6
  0x0C byte       misc_c           C  A: WX skip bitmap ch 8-15; B: FVS track count
  0x0D byte       misc_d           C  A: WX skip bitmap ch 0-7; B: FVS flags
  0x0E ushort     pmg_idx          C  current PMG entry

struct band_flags_ee_t 8  State block per-band flag block: A EE 0xE0 (0x39832), B EE 0xF0 (0x39842)
  0x00 byte          pmg_prev_mode C  mode before PMG mode
  0x01 band_flags1_t flags1        C
  0x02 band_flags2_t flags2        C
  0x03 band_flags3_t flags3        C
  0x04 band_flags4_t flags4        C
  0x05 scope_flags_t scope         I
  0x06 band_flags1_t saved_flags1  I  flags1 saved on scope entry
  0x07 vfo_band_t    mem_band      I  memory band-select filter

struct ee_state_block_t 96  Operating-state block, EE A0:0xA0-0xFF mirrored at RAM 0x397F2 (settings_memory_map.md 2.3)
  0x00 byte              region          C  region/destination: low nibble region index, bit4 flag (EE 0xA0)
  0x01 byte              ee_a1           I
  0x02 byte              ee_a2           I
  0x03 byte              ee_a3           ?
  0x04 byte              apo_setting     C  APO half-hours (EE 0xA4)
  0x05 byte              ee_a5           ?
  0x06 byte              data_band       C  DATA BAND (EE 0xA6)
  0x07 byte              ee_a7           ?
  0x08 byte              ee_a8           ?
  0x09 byte              vm_volume       C  VOICE MEMORY VOLUME (EE 0xA9)
  0x0A byte              tot_setting     C  TOT (EE 0xAA)
  0x0B byte              key_lock_flags  I  EE 0xAB bit0 key lock?
  0x0C byte              ee_ac           ?
  0x0D byte              ee_ad           ?
  0x0E byte              vm_announce     C  VOICE MEMORY ANNOUNCE (EE 0xAE)
  0x0F byte              ee_af           ?
  0x10 byte              vol_a_bt        C  EE 0xB0
  0x11 byte              vol_b_bt        C  EE 0xB1
  0x12 byte              smeter_symbol   C  EE 0xB2
  0x13 byte              vox_mic         C  EE 0xB3 bit7
  0x14 byte              ee_b4           ?
  0x15 byte              ee_b5           ?
  0x16 byte              vox_level       C  EE 0xB6
  0x17 byte              vox_delay       C  EE 0xB7
  0x18 byte              ee_b8           ?
  0x19 byte              vol_a           C  EE 0xB9
  0x1A byte              vol_b           C  EE 0xBA
  0x1B byte              lcd_contrast    C  EE 0xBB
  0x1C byte              backlight_color C  EE 0xBC
  0x1D byte              ee_bd           ?
  0x1E byte              menu_category   C  EE 0xBE
  0x1F byte              softkey_slot    C  EE 0xBF
  0x20 band_ee_t         band_a          C  EE 0xC0-0xCF
  0x30 band_ee_t         band_b          C  EE 0xD0-0xDF
  0x40 band_flags_ee_t   flags_a         C  EE 0xE0-0xE7
  0x48 audio_cfg_flags_t audio_cfg       C  EE 0xE8
  0x49 main_band_flags_t main_band       C  EE 0xE9
  0x4A key_state_flags_t key_state       I  EE 0xEA
  0x4B vm_beep_flags_t   vm_beep         C  EE 0xEB
  0x4C byte              band_skip_a     C  EE 0xEC
  0x4D byte              ee_ed           ?
  0x4E byte              rear_sp_out_a   C  EE 0xEE
  0x4F byte              ee_ef           ?
  0x50 band_flags_ee_t   flags_b         C  EE 0xF0-0xF7
  0x58 memlist_flags_t   memlist         C  EE 0xF8
  0x59 bt_dial_flags_t   bt_dial         C  EE 0xF9
  0x5A bt_dial_flags_t   sub_band_saved  I  EE 0xFA
  0x5B misc_flags_fb_t   misc_fb         C  EE 0xFB
  0x5C byte              band_skip_b     C  EE 0xFC
  0x5D byte              ee_fd           ?
  0x5E byte              rear_sp_out_b   C  EE 0xFE
  0x5F byte              state_magic     C  0xAA valid, 0x55 soft reset pending (EE 0xFF)

# struct retypes (labels inside become field paths; base labels in annotations/main/main_structs.tsv and the topic tables)
retype  00030564 band_rt_t 16
retype  00030574 band_rt_t 16
retype  00030584 band_scan_t 16
retype  00030594 band_scan_t 16
retype  00039860 tone_dec_t 16
retype  00039870 tone_dec_t 16
retype  000397f2 ee_state_block_t 96
retype  000397d2 vfo_record_t 16
retype  000397e2 vfo_record_t 16
retype  000304a8 pmg_entry_t[5] 80
retype  000302b8 vfo_record_t 16
retype  fff85b90 wx_chan_t[10] 40
retype  fff82140 vfo_record_t 16
retype  fff82150 vfo_record_t[16] 256
retype  fff82250 vfo_record_t 16
retype  fff82260 vfo_record_t[16] 256
retype  fff82360 vfo_record_t 16
retype  fff85be0 vfo_record_t*[5] 20
retype  00037c2e byte[131] 131
retype  000303c8 bt_dev_t[8] 224
delabel fff85bf0 g_beep_seq_ptrs
retype  0003816a bt_dev_t 28
