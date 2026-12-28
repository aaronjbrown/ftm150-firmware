# Coordinator merge of the variable-agent results (2026-11-15). Apply after main_types.spec and main_vM*.spec.
# retype lines: agent table types that collided with auto-analysis data; every range audited (FTM150RangeAudit) for user labels, program types and functions.
relabel 0003881b g_vfo_cur_band g_memlist_page
retype  0003881b ma_memlist_row_t[4] 128
retype  fff862dc dword[9] 36
retype  fff8024e byte[320] 320
retype  fff8038e byte[16] 16
retype  fff8048e byte[160] 160
retype  fff805ce byte[20] 20
retype  fff807fe byte[5] 5
retype  fff80874 byte[11] 11
retype  fff808a4 byte[32] 32
retype  fff8099f mb_popup_text_t[35] 1190
retype  fff80e45 mb_popup_text_t[97] 3298
retype  fff81b27 byte[20] 20
retype  fff81cc3 byte[270] 270
retype  fff825af byte[256] 256
retype  fff827af byte[256] 256
retype  fff82c2f mb_menu_name_t[64] 1216
retype  fff83a97 char[7] 7
retype  fff83a9e char[480] 480
retype  fff83c7e char[7] 7
retype  fff83c85 byte[16] 16
retype  fff845dd mc_lcd_label_t[5] 125
retype  fff8465a mc_lcd_label_t[3] 75
retype  fff84d6d mc_lcd_label_t[9] 225
retype  fff84f85 byte[81] 81
retype  fff84fdf byte[65] 65
retype  fff851ca byte[20] 20
retype  fff85aa0 pointer[10] 40
retype  fff85ac8 pointer[28] 112
retype  39acc word[5] 10
retype  fff85b38 pointer[5] 20
retype  fff85b4c pointer[5] 20
retype  fff85b60 pointer[12] 48
retype  fff85bc4 pointer[3] 12
retype  fff85bd0 pointer[4] 16
retype  fff85d0c pointer[31] 124
retype  fff85db0 pointer[6] 24
retype  fff85ddc pointer[64] 256
retype  fff85edc pointer[64] 256
retype  fff85fdc mc_menu_scr_entry_t[64] 512
retype  fff861dc pointer[64] 256

# open_OA.md (2026-11-15)
relabel fff85cc8 ptr_table_FFF85CC8 g_link_state_handler_tbl
retype  fff85cc8 pointer[17] 68
delabel fff81b3c g_disp_subkhz_digits
retype  fff81b3b byte[64] 64
relabel fff85bb8 ptr_table_FFF85BB8 g_disp_band_a_mode_tbl
retype  fff85bb8 pointer[3] 12
retype  000386ed byte[84] 84
delabel fff84fe0 g_menu_scr_band_skip_lbl
retype  fff830ef char[512] 512
retype  fff851de byte[36] 36
retype  00038bed vfo_record_t 16

# clean-rebuild fix (2026-11-15): analysis puts a pointer at fff82401 inside the lower band-edge table, so
# main_rA's bcd_freq_t[37] row cannot be created there (the same fix main_types.spec makes for fff82390)
retype  fff823ff bcd_freq_t[37] 111
