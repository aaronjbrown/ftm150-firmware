# SUB range S2 (`ffe67000`–`ffe72fff`): subsystem map

*Source: SUB range S2, `ffe67000`–`ffe72fff`. Dated 2026-11-15. Cleaned copy of the workspace findings file.*

Names: `annotations/sub/sub_rS2.tsv` (193 `FUN_` named: 132 C, 61 I; 0 left unnamed; plus 4 RAM globals).
There are no function entries in `ffe67000`–`ffe6834d`, because that area is the body of `sd_index_rebuild` (`ffe6667b`).

## Sub-range map

| Range | Subsystem | Key functions | Globals / peripherals |
|---|---|---|---|
| ffe69ce0–ffe6a3a1 | SD job layer, remaining pieces | `sd_compact_queue_run`, `sd_job_append_stream_check`, `sd_append_stream_open/_done` | job slots `g_sd_job_slots`, reply block 0xE3FC, [0x923A] |
| ffe6a7b4–ffe6b2b6 | **Voice recorder / WAV player control** (`rec_`, `play_`) | `rec_ctl_dispatch` (by [0xE1E9]), `play_start/resume/ff/rew/stop_req`, `rec_start_new/append`, `rec_pause/resume_req`, done callbacks, `rec_recover_fix_file` | state [0xE1E6] (1 play, 2 resume, 3 stop, 4 FF, 5 REW, 7 recording, 9 paused), repeat mode [0xE1E8] |
| ffe6bf06–ffe6cc98 | Recorder file I/O (queue-driven from `sd_background_poll`) | `play_read_chunk`, `rec_write_chunk`, `rec_finish`, `rec_write_final_header`, `wav_read_header_sizes`, `wav_check_fix_header`, `rec_queue_get` | msg ring 0x23FB8 (0x80 × 0x14), file handle [0x55F58], callback [0x55F54] |
| ffe6c405, ffe6cc24, ffe6db08–ffe6dbc2, ffe6e75b | "Append stream" of 0x80-byte records (QSO-log-like) | `sd_stream_open_append`, `sd_append_stream_step`, `sd_append_fwrite`, `sd_append_queue_get` | path 0x5A2D6, state [0x5A2D4], ring 0x55F8C (0x84-byte entries) |
| ffe6ccf9–ffe6e53c | Audio engine: WAV 16 kHz/16-bit mono, DAC playback, ADC capture | `rec_wav_init` (header template 0x55F60), `play_open/_at/_seek/_skip_fwd/_skip_back/_stop`, `rec_open_new/_append/_stop`, `isr_mtu6_play_sample` (vec 210), `isr_adc_rec_sample` (vec 134), `dac_*`, `play_timer_init` (MTU6 TGRA=2999 → 16 kHz) | ping-pong buffers A 0x25F46 / B 0x3DF52 (0x18000 B each), DA0 0x88040, S12AD 0x89000 |
| ffe6e24c–ffe6e511 | ADC | `adc_init`, `adc_get_value`, `rec_capture_on/off` | ADC table 0xE414 (4 × {flag, value}) |
| ffe6e813–ffe71ebc (excluding the timers) | **Bluetooth** (module on SCI6 "port 2", 115200, `AT+` commands) | `bt_task`, `bt_parse_response` (OK/ERROR/+HFPSTAT/+DEVSTAT/+HFPDEV/+SCAN/+HFVGS/+HFPAUDIO/+HFPHUNG/+PLIST), `bt_send_at` + `bt_vsprintf`, `bt_power_on/_sequence/_reset`, `bt_uart_pins`, link getters `bt_get_link_status/_status_text/_status_icon`, request handlers from `link_handle_frame` | BT power P22/P27 (PODR2 0x8C022), state [0xE1F8]/[0xE1F9]/[0xE1FB]/[0xE1FF], status text 0xA9E2/0xA9F0/0xA9E3, device list 0xAB3A (8 × 0x1F), seq flags 0xAA01..0xAA15 |
| ffe6fdc4–ffe6ff18, ffe6ee38/ee96 | BT headset VOX (ADC ch0 threshold + hang time; MAIN frame +0xC1 bit1 on, +0xC3 threshold, +0xC4 = MAIN VOX DELAY index) | `bt_vox_monitor`, `bt_vox_detect_ctl`, `bt_vox_detect_cb` | 0xE43C..0xE440, [0xE6BC]/[0xE6C4]/[0xE6CA]; delay table FFE36D88. **C** (open_OC.md §2) |
| ffe6ff7c, ffe6ffbc, ffe7001d–ffe70134 | Soft timers (7 × 10 ms, CMT3 at 100 Hz) | `tmr_init_cmt3`, `isr_cmt3_soft_timers` (vec 130), `tmr_start/stop/expired` | table 0x5A190 {limit, count} |
| ffe70cf1–ffe7195f | **USB0 device** (USBb at 0xA0000) | `isr_usb0` (vec 146), `isr_usb0_resume` (vec 90), `usb_init`, `usb_ctrl_request`, `usb_get_descriptor`, `usb_pipe1_rx` (bulk OUT), `usb_pipe6_tx` (interrupt IN 3-byte report) | vendor requests 0xD1–0xD4, receive pointer [0x5A1DC], mode [0x5A1D4], callbacks [0x5A3FC]/[0x5A400] |
| ffe71990–ffe71bbd | Startup / main loop | `sub_main`, `sub_main_loop`, `sub_timer_tick` | |
| ffe71f48–ffe72f64 | **Display** (192×54 graphic LCD on external bus 0x02000000) | `disp_update`, `disp_frame_diff`, `ui_screen_dispatch`, `disp_fill_rect`, `disp_draw_frame/_bitmap/_text`, `disp_pack_framebuffer`, `disp_lcd_flush/_reset/_on/_cmd` | MAIN display frames 0xAE0A/0xAEE6 (0xDC each), diff maps 0xB17A/0xB256, pixel buffer 0xB40E, page buffer 0xDC8E (0x540), fonts 0x5A594.. |

## Notes

- The display is driven entirely by MAIN. SUB keeps the last two 220-byte (0xDC) MAIN frames, XORs each with its previous copy and redraws through `ui_screen_dispatch`. The screen code is in frame byte [0xB09E] (0xF3/0xF1/0xF0), with a sub-code in [0xAFC3]/[0xB09F]. The per-screen draw functions (ffe73xxx–ffe8xxxx) are outside this range.
- The voice recorder writes standard RIFF/WAVE files (PCM, mono, 16000 Hz, 16-bit, 44-byte header). The header sizes are fixed up on stop (`rec_write_final_header`) and when a file is opened (`wav_check_fix_header`). The `I:\RECBACKUP` journal plus `rec_recover_fix_file` repair a recording that was interrupted. FF/REW steps are 0x28000 bytes (about 5 s).
- Card full: fwrite errno −11 sets `[0x9640]` bit 1, in both the recorder (`rec_fwrite_msg`) and the append stream (`sd_append_fwrite`). This is the same convention as `sd_write_file`.

## Relevance to settings storage / SD backup

- Nothing in this range touches the CLN/SYS/MEM backup format or `$index.dat`. The backup path stays as described in `sub_sd_writer.md`.
- **USB upload path (new):** vendor request 0xD1 (accepted only when `[0xAB17]`=1, which MAIN sets via `usb_set_report_level` bit 6) arms a bulk-OUT transfer of up to 0x19000 bytes into external RAM `0x070E1000`. The length is in `[0x5A1D8]`, and 0xD2 ends it and calls back `ffe4173e`. `0x070E1000`/`[0x5A1D8]` is exactly the buffer that SD job type 4 (`sd_job_write_extbuf`, which writes length `[0x5A1D8]`) and op 0x12 use. So a PC can push a file (up to 100 KiB, which is enough for a 0x18000 CLN image) over USB, and MAIN can then have SUB write it to the card. **C** for the buffer and length match. **I** for the end-to-end flow, since the callbacks `ffe41728`/`ffe4173e` were not traced.
- `rec_recover_fix_file` writes the file's stat time into the `[0x20764]` → `0x5A1E0` area, which is SUB's clock/time struct (sub_main sets `[0x20764]=0x5A1E0`). This bears on open question 1 of sub_sd_writer.md (where the FAT timestamps come from). **I**
