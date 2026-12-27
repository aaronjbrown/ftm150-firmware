# MAIN range F: fffb4000 to end of code

*Source: MAIN range F, `fffb4000`–end of code. Dated 2026-11-15. Cleaned copy of the workspace findings file.*

Names: `annotations/main/main_rF.tsv` (196 functions, 190 C / 6 I; 26 RAM globals). Unnamed `FUN_` left in the range: **0**.
Sources: `work/bundle/main` decomp/disasm and ROM tables read big-endian from the flash.bin.

## 1. Subsystem map

| Sub-range | Subsystem | Key functions | Globals / ROM |
|---|---|---|---|
| fffb4098–fffb4d00 | SET-menu change/aux handlers, items 46–63 (BACKUP…SETUP) | `menu_chg_bluetooth` fffb41f3, `menu_chg_voice_memory` fffb457e, `menu_chg_fvs_*`, `menu_chg_m_to_v` fffb4c7e, `bt_dev_list_toggle_actions` fffb44dc, `bt_select_paired_dev` fffb451e | ROM 0xFFF85DDC / 0xFFF85EDC; BT 0x3984b, 0x303c8 (8×28-byte paired list), 0x38186 |
| fffb4d97–fffb55d3 | Tone (CTCSS/DCS) encoder and decoder setup | `tone_setup_band`, `tone_dec_set_ctcss_window`, `tone_ctcss_dds_inc`, `tone_set_tx_level*` | CTCSS period table fff8582a, digit table fff849b7, g_ee_block2[0x14/0x16] TX level |
| fffb6060–fffb61f5 | DCS correlation (called from isr_tpu3_tgi3a) | `tone_dcs_dist_{a,b}_cw{0,1,2}`, `tone_dcs_hamming_{a,b}`, `tone_dcs_build_codeword` (Golay poly 0x8EA0, code table fff83d27) | popcount table fff825af, g_dcs_cw 0x30080, rx shift 0x300a0/0x300b0 |
| fffb6368–fffb68dd | Tone edge decoders (from IRQ5/7/10/13 ISRs) | `tone_edge_{a,b}`, `tone_dec_ctcss_{a,b}`, `tone_dec_aux_{a,b}` (I) | histories 0x30518/0x30538, windows 0x39860–0x39868 / 0x39870–0x39878, result 0x39794.7 |
| fffb6a96–fffb75e8 | SET-mode screen build (sent to SUB via g_link_status_src_b/b2) | `menu_build_screen`, `menu_draw_item_list`, `menu_copy_value_line*` | g_menu_scr_buf 0x3847d, g_menu_list_rows 0x39427 |
| fffb7622–fffb8e3d | Value-display handlers, 64 items | `menu_disp_<item>` (ROM 0xFFF861DC[k]) | g_menu_val_attr 0x3869f, g_menu_val_text 0x386a0 |
| fffb8cb4–fffb8ef3 | Value/title helpers | `menu_val_set_text`, `menu_val_on/off/blank`, `menu_val_fvs_*`, `menu_title_set_item_name/number` | labels fff84e35/4e/67, fff84d6d |
| fffb8f61–fffba41d | Per-item screen builders | `menu_scr_<item>` (ROM 0xFFF85FDC[k], 8-byte {fn, flag}); 4-byte ones call `menu_draw_item_list`, large ones build sub-menus | |

The menu item tables (all 64 entries, indexed by `g_menu_item`): 0xFFF85DDC change
(`menu_dispatch_change`), 0xFFF85EDC aux (`menu_dispatch_aux` fffb1dae, entered with [0x397cf].1 set or cleared),
0xFFF85FDC screen builder plus flag word (flag `01000000` = plain list item handled by `menu_draw_item_list`;
`0` = item with its own sub-screen), 0xFFF861DC value display. Item names: ROM 0xFFF82C1C + 19·(k+1). **C**
I named every table entry in the range `menu_{chg,aux,scr,disp}_<item>`. The items' handlers below fffb4000 (items 0–45
chg/aux) belong to other ranges.

## 2. Tone subsystem (new)
- CTCSS decode measures the time between edges with TPU0 (750 kHz). The window is P±1 % for the averaged full period and
  P±12.5 % for one single period. A 16-bit popcount gate accepts the tone, and `g_tone_match_cnt` past a threshold
  sets 0x39794.7 (band A) **C**.
- CTCSS TX: `tone_ctcss_dds_inc` = (freq in 0.1 Hz from 4 digit bytes at fff849b7) × 0x193 → DDS increment for DADR0. **C**
- DCS: Golay(23,12) codeword built from code table fff83d27. The ISR compares the rx shift register with three rotated
  codewords by Hamming distance. **C** (rotated right by 0, 8 and 16 of 23 bits, **C**)
- `tone_dec_aux_*`: decoder for the other tone kinds selected by 0x30506 bits 0–2 (1050 Hz weather alert, JR FREQ, PR FREQ).
  See open_QF.md §2. **C**

## 3. Relevant to settings storage / SD backup
- **VOICE MEMORY editor** `fffb457e` confirms these EE fields: 0x3984d.0 = PLAY/REC (EE 0xFB.0), 0x39800 = ANNOUNCE (EE 0xAE),
  0x3983d.6 = LANGUAGE and .2 = RX MUTE (EE 0xEB), 0x397fb = VOLUME (EE 0xA9, also sent to SUB via fffaefa2 cmd 0x85). **C**
- **Bluetooth** `fffb41f3`: BT on/off = 0x3984b.1 (EE 0xF9.1); sub-item 2 toggles 0x3984b.0 (EE 0xF9.0). Both are
  saved through `menu_commit_settings`. The paired-device list lives in RAM 0x303c8 (8 × 0x1C bytes, 0xFF = empty).
  It is probably SUB-side data, since the BT module is on SUB. **C** for the bits, **I** for where the list lives.
- **BACKUP restore list** `menu_scr_backup` fffb987b reads `g_bk_index[type*0xF0 + n*0x18]`: 10 entries of 0x18 bytes
  per type. Bytes +6..+0x14 hold a 15-char ASCII file name (converted with fff96abb). When byte +0x15 is non-zero the row
  gets the 0xCC mark (probably the "latest/selected" marker, **I**). Labels WRITE/READ and ALL/MEM/SYS come from ROM
  fff85116/fff85139. **C**
- **SOFTWARE VERSION** fffba279: the MAIN version comes from ROM 0xFFF807F8/F9/FB. 0xFFF807F8 is the same byte that goes
  into backup header +0x0A. The SUB version comes from `g_link_rx_frame[0x3e..0x3f]`. **C**
- `menu_chg_m_to_v` uses `mem_to_vfo`. The MEMORY CH RESET / FACTORY RESET change handlers already had names (`menu_memory_reset` fffb4a0b, `menu_factory_reset` fffb4b60).
