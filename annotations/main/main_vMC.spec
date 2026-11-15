# Agent MC spec fragment: MAIN ROM const tables 0xFFF83000-0xFFF86317 (docs/notes/main_vMC.md)
struct mc_lcd_label_t 25  Set-mode value label: length byte + up to 24 LCD-font chars (0-9=00-09, A-Z=0A-23, a-z=24-3D, space=64); menu_val_set_text
  0x00 byte     len  C  number of chars shown
  0x01 byte[24] text C  LCD-font text, padded with 0x64

struct mc_menu_cat_range_t 2  First/last set-mode item index of one menu category (g_menu_cat_range_tbl)
  0x00 byte first C
  0x01 byte last  C

struct mc_menu_scr_entry_t 8  Per-item screen builder entry (g_menu_scr_handler_tbl, menu_build_screen)
  0x00 pointer draw   C  menu_scr_<item>
  0x04 byte    simple C  1 = plain value item (skip the value-line/accel block), 0 = keypad or sub-screen item
  0x05 byte[3] pad    C  always 0

struct mc_ctcss_digits_t 4  CTCSS tone as LCD digits (g_ctcss_digit_tbl)
  0x00 byte hundreds C  1 or 0x64 (blank)
  0x01 byte tens     C
  0x02 byte units    C
  0x03 byte tenths   C

struct mc_dtmf_pair_t 4  DTMF tone pair in Hz (g_dtmf_freq_tbl, snd_dtmf_tone_on)
  0x00 ushort col_hz C  1209/1336/1477/1633
  0x02 ushort row_hz C  697/770/852/941

struct mc_chsel_item_t 2  Character-selector item (g_chsel_item_tbl, chsel_cursor_step -> g_chsel_kind/g_chsel_code)
  0x00 char kind C  'Z' insert code, 'U'/'V'/'X' cursor/backspace, 'T'/'S'/'R' page switch, 0 = empty
  0x01 byte code C  LCD char code for kind 'Z'

struct mc_pr_win_t 8  PR FREQ / pager decoder window (g_pr_freq_win_tbl, tone_setup_band)
  0x00 ushort win_lo      C  -> g_tone_dec_a.win_lo
  0x02 ushort win_hi      C  -> win_hi
  0x04 ushort win_wide_lo C  -> win_wide_lo
  0x06 ushort win_wide_hi C  -> win_wide_hi
