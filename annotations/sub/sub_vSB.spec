# FTM-150 SUB (little-endian): types from var agent SB (RAM 0x8000-0xBFFF). Syntax as in main_types.spec.
# See docs/notes/sub_vSB.md. Layout of sb_disp_p1_t is confirmed from both sides: SUB drawers (afc2+off) and the MAIN
# builders of status frame A (disp_build_frame_a / _status_icons / _meters / disp_tone_icon_a / disp_put_mem_empty,
# g_link_status_src_a[off]).

# ---------------------------------------------------------------- display page 1 (MAIN status frame A) flag bytes
enum sb_disp_icons1_t 1  Page 1 +0x02 status-row icons (MAIN disp_build_status_icons; a2 copy = blink phase)
  SB_ICO1_AUTO_DIALER      0x08 C  bt_dial.AUTO_DIALER (MAIN); SUB icon bitmap ffe39054
  SB_ICO1_APO              0x10 C  APO set (apo_setting != 0); steady while g_apo_timer > 0xB3, then blinks; icon ffe39030
  SB_ICO1_SUBBAND_MUTE     0x20 C  main_band bit0 with SUB BAND off; inverse 'M' icon ffe3d318
  SB_ICO1_KEY_LOCK         0x40 C  key_state bit7; padlock icon ffe3912c
  SB_DISP_ICONS1_NONE      0x00 C  no bit set

enum sb_disp_icons2_t 1  Page 1 +0x03 status-row icons / band selector
  SB_ICO2_MAIN_BAND_MASK   0x03 C  1 = band B is main, 2 = band A is main (MAIN 0x3983B bit6 clear / set, fffa9e91); SUB: (x&3)==1 picks band B data (0xE335..0xE339)
  SB_ICO2_VOX              0x08 C  vox_level != 0; inverse 'V' icon ffe39048
  SB_ICO2_BT               0x20 C  BTD_BT_ON; steady once g_task_main_state > 2; BT rune ffe3900c
  SB_ICO2_SD_READY         0x40 C  MAIN g_link_state >= 3 (follows SUB g_sd_state; blinks in 3/4/7 via frame A2); 'SD' icon ffe39090
  SB_DISP_ICONS2_NONE      0x00 C  no bit set

enum sb_disp_busy_t 1  Page 1 +0x04/+0x05 per-band RX/TX state (MAIN disp_build_frame_a_meters)
  SB_BUSY_TX               0x02 C  transmitting; SUB io_set_outputs_from_link: band A PORT8.0, band B PORT6.4
  SB_BUSY_RX               0x04 C  signal / squelch open; SUB io_set_outputs_from_link: band A PORT8.2, band B PORTC.1
  SB_DISP_BUSY_NONE        0x00 C  no bit set

enum sb_disp_chmode_t 1  Page 1 +0x06/+0x07 channel mode and layout
  SB_CHM_ALT_FREQ          0x01 C  frequency field holds 8-char text (string-form frequency)
  SB_CHM_SMALL_FONT        0x02 C  small/compact digits (0x46 from disp_put_mem_empty)
  SB_CHM_NAME              0x04 C  show the memory name (afe2/b002) instead of the frequency
  SB_CHM_VFO               0x08 C
  SB_CHM_WX                0x10 C  WX channel (MAIN flags1.3)
  SB_CHM_HOME              0x20 C
  SB_CHM_MEMORY            0x40 C  memory; group in group_a/group_b
  SB_CHM_MODE_MASK         0x78 C  bits 3-6
  SB_DISP_CHMODE_NONE      0x00 C  no bit set

enum sb_disp_mod_t 1  Page 1 +0x08/+0x09 modulation and shift
  SB_MOD_MASK              0x07 C  1 FM, 2 AM (SUB modulation box); MAIN tests it before building the tone icon
  SB_MOD_SCAN_DOT          0x08 C  decimal point of the frequency; missing from the blink copy while scanning, so it blinks (MAIN disp_freq_dot)
  SB_MOD_SHIFT_MASK        0x60 C  0x20 -, 0x40 +, 0x60 split
  SB_DISP_MOD_NONE         0x00 C  no bit set

enum sb_disp_meter_t 1  Page 1 +0x0A/+0x0B meter area
  SB_MTR_SQL_LABEL         0x01 C  SQL knob active: box 'SQL', bar = sql_a/b (MAIN ui_flags_a5/a4 bit5)
  SB_MTR_VOL_LABEL         0x02 C  VOL knob active: box 'VOL' (MAIN TXM_KNOB_*_SHOWN)
  SB_MTR_SMETER_SYM_MASK   0x0C C  S-meter symbol 1..3 (EE 0xB2 smeter_symbol)
  SB_MTR_RX_TAG_MASK       0x60 C  31x11 receive tag: 0x60 audio_cfg bit7, 0x20/0x40 memlist ATT_B (bit7 clear/set) (MAIN)
  SB_DISP_METER_NONE       0x00 C  no bit set

enum sb_disp_bandicon_t 1  Page 1 +0x19/+0x1A small per-band icons
  SB_BIC_BELL              0x10 C  BELL RINGER armed: settings_blk[0xE]/[0x1E] set and squelch word & 0xE000; bell icon ffe3906c
  SB_BIC_SKIP_X            0x20 C  'X' icon ffe39024: channel skipped in scan (memory skip flag, or WX mask misc_c/misc_d)
  SB_DISP_BANDICON_NONE    0x00 C  no bit set

struct sb_disp_p1_t 220  Display page 1 = MAIN status frame A (0xDC); SUB copies at 0xAE0A (rx), 0xAFC2 (shadow), 0xB17A (change mask)
  0x00 byte               frame_kind     C  0xF0 splash/adjust, 0xF1 normal screens, 0xF3 menu (equals page 2 byte 0)
  0x01 byte               layout_id      C  F3: menu layout (MAIN ROM fff81c22[..]); F0: 0 blank, 2 all-on, 8 logo, 9 logo+text; F1: 0
  0x02 sb_disp_icons1_t   icons1         C
  0x03 sb_disp_icons2_t   icons2         C
  0x04 sb_disp_busy_t     busy_tx_a      C
  0x05 sb_disp_busy_t     busy_tx_b      C
  0x06 sb_disp_chmode_t   mode_a         C
  0x07 sb_disp_chmode_t   mode_b         C
  0x08 sb_disp_mod_t      mod_a          C
  0x09 sb_disp_mod_t      mod_b          C
  0x0A sb_disp_meter_t    meter_a        C
  0x0B sb_disp_meter_t    meter_b        C  F0/09 splash: 10-char message line 1 starts here
  0x0C byte               group_a        C  memory group 0..9 (M-ALL/M-AIR/M-VHF/M-UHF/OTHER/PMG/PMS/M-GRP...)
  0x0D byte               sql_a          C  squelch bar 0..32 (= sql_level*2)
  0x0E byte               sql_b          C
  0x0F byte               smeter_a       C  0..10 (smoothed smeter_hold)
  0x10 byte               smeter_b       C
  0x11 byte               vol_a          C  0..127
  0x12 byte               vol_b          C
  0x13 char[3]            chnum_a        C  channel number / band chars (disp_put_band_char0..2)
  0x16 char[3]            chnum_b        C  F0/09 splash: message line 2 starts at +0x15
  0x19 sb_disp_bandicon_t icons_a        I
  0x1A sb_disp_bandicon_t icons_b        I
  0x1B byte               sqltype_a      C  squelch type 0..10 (OFF, TN, TSQ, RTN, DCS, PR, PAG, DCS-E, T-DCS, D-TSQ, JR)
  0x1C byte               sqltype_a_hi   I  always 0
  0x1D byte               sqltype_b      C
  0x1E byte               sqltype_b_hi   I  always 0
  0x1F byte               group_b        C
  0x20 char[8]            name_a         C  memory name in ASCII (drawn through the ASCII-to-glyph map; MAIN fills '-' when empty)
  0x28 byte[24]           pad_28         ?
  0x40 char[8]            name_b         C
  0x48 byte[24]           pad_48         ?
  0x60 byte[8]            freq_a         C  6 frequency digits + 2 sub-kHz digits (25/33/50/66/75), or 8 chars when ALT_FREQ
  0x68 byte[4]            pad_68         ?
  0x6C byte[8]            freq_b         C
  0x74 byte[4]            pad_74         ?
  0x78 byte               banner         C  status banner (MAIN disp_build_status_icons): 1 M-ADJ (SSF_SPECIAL_MODE), 2 A-ADJ (SSF_PC_PROBE), 3 FCTRY (BTD_PC_PROBED), 4 X-RPT (flags_b.flags1 bit6)
  0x79 byte[7]            pad_79         ?
  0x80 byte[6]            tail_const     C  25 03 13 00 00 00 (disp_init_frame_a_tail)
  0x86 char[4]            job_len_hex    I  link trailer: SD job length, hex text (link_protocol.md 2.1)
  0x8A char[8]            job_param_hex  I  link trailer: SD job offset/param, hex text
  0x92 byte[9]            pad_92         ?
  0x9B byte               popup_type     C  popup kind for ui_popup_draw (0 none); changes force full redraw
  0x9C byte               popup_sel      C  OK/CANCEL selection
  0x9D byte               popup_len1     C
  0x9E byte               popup_len2     C
  0x9F char[15]           popup_text1    C
  0xAE char[15]           popup_text2    C
  0xBD byte               job_id         I  link trailer: SD transaction id
  0xBE byte               backlight_color C  0 WHITE, 1 AMBER (io_set_backlight_color)
  0xBF byte               dimmer_level   C  LCD DIMMER level 0..0x40 (dac_set_level_from_link)
  0xC0 byte               io_flags       C  MAIN g_mic_sel_flags: bit4 P34 (active low), bit2 P83, bit0 P54
  0xC1 byte               bt_flags       C  bit0 BT on, bit1 VOX on, bit3 speaker path not muted, bit4 paired list request
  0xC2 byte               bt_request     C  1 connect, 4 restore, 8 scan
  0xC3 byte               vox_threshold  C  0x34 LOW, 0x18 HIGH, 200 off
  0xC4 byte               vox_delay      C  VOX DELAY 0..5
  0xC5 byte               lcd_contrast   C  LCD CONTRAST 1..9 (MAIN 0x3980D; LCD command 0x81 data index)
  0xC6 byte               pmg_active     C  1 = PMG mode running (io_set_pc5)
  0xC7 byte               job_op         I  link trailer: SD opcode
  0xC8 byte               job_p1         I
  0xC9 byte               job_dir        I  folder 1 BACKUP, 3 MEMORY-CH, 4 QSOLOG
  0xCA char[16]           job_name       I
  0xDA byte[2]            pad_da         ?

# ---------------------------------------------------------------- Bluetooth records (0x1F bytes)
struct sb_bt_dev_t 31  BT device record: list 0xAB3A[8], HFP device 0xAB1B, peer 0xA9C3
  0x00 byte     flag   I  0xAB1B: 1 = stored; others only cleared
  0x01 char[13] addr   C  12 hex chars + NUL/','
  0x0E char[17] name   C  16 chars + NUL

struct sb_bt_status_t 31  BT status text sent to MAIN (0xA9E2; bt_set_status_text / bt_get_status_text)
  0x00 byte     event  C
  0x01 char[13] line2  C  12 chars, space padded (address)
  0x0E char[17] line1  C  16 chars, space padded (name)
