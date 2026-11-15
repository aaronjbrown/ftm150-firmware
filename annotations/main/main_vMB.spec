# MAIN ROM const tables fff80100-fff82fff (agent MB). Fragment for FTM150ApplyTypes; see docs/notes/main_vMB.md.

enum mb_ars_flags_t 1  Flags byte (+3) of a g_ars_shift_tbl entry
  MB_ARS_FLAGS_NONE   0x00 C
  MB_ARS_MORE         0x01 C  another lo/hi pair follows (hi entry); loop continues at +0xC
  MB_ARS_INCLUSIVE    0x10 C  frequency equal to this edge counts as inside
  MB_ARS_SHIFT_PLUS   0x80 C  hi entry: shift direction + (else -)

struct mb_bandplan_ent_t 4  AUTO-step band-plan entry (g_bandplan_step_tbl, vfo_auto_step_lookup)
  0x00 bcd_freq_t  edge  C  upper edge of the segment
  0x03 tune_step_t step  C  step used below/at the edge

struct mb_ars_ent_t 6  ARS repeater sub-band edge (g_ars_shift_tbl, ars_auto_shift_lookup), used in lo/hi pairs
  0x00 bcd_freq_t      edge        C
  0x03 mb_ars_flags_t  flags       C
  0x04 ushort          offset_50k  C  BE repeater offset in 50 kHz units, copied to record +0xC

struct mb_popup_text_t 34  Popup/dialog text (g_disp_popup_text_tbl, g_disp_dialog_text_tbl), glyph codes
  0x00 byte      kind   C  3/5 popup 1/2 lines; 7/9 dialog 1/2 lines
  0x01 byte      flag   I  0 popup, 1 dialog
  0x02 byte      len1   C  glyphs in line 1
  0x03 byte      len2   C  glyphs in line 2
  0x04 byte[15]  line1  C
  0x13 byte[15]  line2  C

struct mb_menu_name_t 19  Set-mode long item name (g_menu_item_name_tbl)
  0x00 char[18]  name   C  ASCII, space padded
  0x12 byte      flags  I  0x10 plain value item, 0x30 item that opens its own sub-screen; OR'ed into frame B
