# MAIN range E: fffae000 – fffb4000

*Source: MAIN range E, `fffae000`–`fffb3fff`. Dated 2026-11-15. Cleaned copy of the workspace findings file.*

Names: `annotations/main/main_rE.tsv` (244 functions, 161 C / 83 I, 0 left unnamed; 28 globals). Sources: the text bundle (`work/bundle/`) decomp/disasm, ROM tables
read big-endian from the flash.bin. Already-named functions in the range (clone_*, bk_*, sched_set_*, link_parse_sub_frame,
softkey_*, menu_* from main_settings) were not touched.

## Subsystem map

| Sub-range | Subsystem | Key functions | Globals / ROM tables |
|---|---|---|---|
| fffae7a3–fffaec33 | clone / backup (already named) | clone_rx_poll, clone_tx_poll | – |
| fffaed17–fffaedd7 | **Voice-unit serial link (FVS-2)**: bit-banged UART on P21, TPU5 TGI5A (vec 131) at 1.2 kHz = 1200 bit/s, LSB-first, 1 start + 1 stop bit | `isr_tpu5_vu_tx_bit`, `vu_tx_start` | g_vu_tx_buf 0x381AA, idx/bit/shift/len 0x39573–76 |
| fffaee26–fffaf014 | FVS key/menu actions (REC/PLAY/STOP/CLEAR/track) | `fvs_rec_start`, `fvs_play_start`, `fvs_clear`, `fvs_clear_all` (factory reset) | g_fvs_track_count 0x3982E (EE 0xDC), g_fvs_flags 0x3982F (EE 0xDD), g_fvs_track_sel 0x39577 |
| fffaf04e–fffaf72a | **Voice guide speech builder**: word lists for cmd 0x81 (band, mem ch, frequency digits, WX ch) | `vg_build_announcement`, `vg_add_frequency`, `vg_put_word` | g_vu_cmd 0x3820A, g_vu_cmd_args 0x3820B; LANGUAGE EE 0xEB.6 adds 0x50 to each word (second word bank) |
| fffaf74a–fffafd8d | **"sub" scheduler task = voice-unit state machine** (`g_task_sub_state` 0x39572, ROM fff85d88: 0 init, 1 idle, 2 speech, 3/4 play FREE/LAST, 5/6 record, 7/8 clear, 9 clear both) | `vu_st0_init`, `vu_st1_idle` (dispatches cmd 0x80–0x85 through ROM fff85db0, which overlaps fff85d88[10..15]), `vu_st2_send_speech` | busy/presence line 0x397AA.5, g_vu_flags 0x397A7 |
| fffafe0b–fffb06df | **"main" scheduler task = Bluetooth (via SUB)** (`g_task_main_state` 0x3956A, ROM fff85dc8: 0 boot, 1 off, 2 idle, 3 connected, 4 device search) | `bt_st2_idle`, `bt_st3_connected`, `bt_st4_search`, `bt_dev_list_insert`, `bt_dev_list_clear` | g_bt_status 0x3956B (SUB frame +0x11), g_bt_event 0x39571 (+0x12), g_bt_evt_dev 0x3816A, g_bt_dev_list 0x303C8 (8×0x1C), BT enable 0x3984B.1 (EE 0xF9.1) |
| fffb0884–fffb1da2 | Set-mode navigation (keys, dial, levels, categories, soft keys) | `menu_on_key`, `menu_key_enter`, `menu_key_back`, `menu_exit`, `menu_enter_category`, `menu_jump_to_item` | g_menu_flags 0x397CF, g_menu_screen 0x3941F, ROM fff829af/fff82aef (screen type per item×level), fff83c95 (category first/last item) |
| fffb1dc9–fffb3dad | Menu change handlers (ROM fff85ddc[0..45]) and aux hooks (fff85edc[0..45]) | `menu_<item>_change`, `menu_<item>_aux_nop` (43 are a bare RTS) | see settings_menu_map.md (in the ftm150-backup repo) |
| fffb2f69, fffb305a–fffb3471 | DTMF memory editor | `dtmf_edit_key_enter`, `dtmf_edit_put_digit`, `dtmf_edit_backspace` | editor buffer 0x386ED (0xCA = empty), cursor 0x3942F |
| fffb3632–fffb38d2 | CTCSS/DCS tone search | `tone_search_start`, `tone_search_stop` | active 0x397B5.6/.7 |

Voice-unit frames are `[cmd][args…][sum8]`: `81 <words…> FF` speech, `82 82` stop speech, `83 xx` FREE memory and `84 xx` LAST-30 s memory
(xx = 0 record, 1 stop record, 2+n play track n, 0x0B stop play, 0x0C clear), `85 <vol>` volume. The 0x83/0x84 choice comes from PLAY/REC
mode EE 0xFB.0. **C**

The "per-item handler" table 0xFFF85CDC in settings_menu_map.md is **not a real menu table**. Entries 0–11 are link states 5–16 of the link-state table
(fff85cc8 + 0x14…), 12–42 the PC-command handlers (fff85d0c), 43–52 the voice-unit task states (fff85d88), 53–58 the voice-unit command handlers (fff85db0) and 59–63 the Bluetooth/main task states (fff85dc8). **C**

## Relevant to settings storage / SD backup

These fields are in the EEPROM state and settings blocks, so they are part of a backup image:

| EE | RAM | Meaning | Evidence |
|---|---|---|---|
| 0x00BE | 0x39810 | current set-mode category 0–11 | menu_category_step, menu_enter_setmode **C** |
| 0x00BF | 0x39811 | selected soft-key slot | softkey_assign_slot / menu_enter_softkey_mode **C** |
| 0x00DC | 0x3982E | FVS track count (FREE memory) | fvs_track_added, vu_clear_wait_done **I** (meaning) |
| 0x00DD bits 5/6 | 0x3982F | FVS: LAST memory has a recording / FREE memory full | vu_track_stop_wait_idle, vu_track_ended **I** |
| 0x00A9 | 0x397FB | voice-unit volume, sent as cmd 0x85 at init and on change | vu_st0_send_volume, vu_queue_volume **C** |
| 0x00AE | 0x39800 | ANNOUNCE: 2 = AUTO speaks keypad/DTMF digits | dtmf_edit_put_digit **C** |
| 0x02EC–0x02F7 | 0x3006C | last selected item per category (12 bytes) | menu_enter_category, menu_jump_to_item **C** |
| 0x02A0–0x02A8 | 0x30020 | soft-key list (already known) | softkey_find_item **C** |

These fields are not in EEPROM:
- The Bluetooth paired-device list 0x303C8 (8 × 28 bytes: name and hex address) lives only in RAM. It is cleared at boot (fff98fe2) and
  refilled from SUB frames. The pairing data is therefore held by SUB/the BT module, not in MAIN's EEPROM backup. **C**
- FVS recordings live in the voice unit itself. MAIN keeps only the count/flags above. **C**
