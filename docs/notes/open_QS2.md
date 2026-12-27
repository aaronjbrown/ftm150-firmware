# Open items, job QS2: `I` rows of SUB range S2

*Scope: the 54 rows tagged `I` in `annotations/sub/sub_rS2.tsv` (SD job layer, recorder/player, Bluetooth, USB, display task). Sources: `work/bundle/sub` and `work/bundle/main` (disassembly first) and the SUB ROM image. All addresses are SUB unless marked MAIN.*

## Counts

| `I` rows at start | Promoted to C | Left at I | Renamed (included in promoted) |
|---|---|---|---|
| 54 | 53 | 1 | 6 |

Four rows that were already `C` were corrected as well; one of them was renamed (`bt_get_status_icon`). `C` covers what the code does. Where a comment adds something reasoned, such as a time derived from the 48 MHz clock, it says so.

## 1. Renames

| Address | Old | New | Evidence |
|---|---|---|---|
| ffe6a3a1 | `sd_append_stream_done` | `sd_append_stream_error_cb` | `sd_append_stream_step` calls the callback only when the write status is not 0 (ffe6c4a6–ffe6c4c4); there is no call on success |
| ffe6e8f0 | `bt_poll_state_changed` | `bt_poll_hung_toggle` | compares only 0xE6BE with its copy 0xE6C6; `bt_hung_event` is what flips 0xE6BE |
| ffe6edd4 | `bt_restore_done` | `bt_restore_failed` | called at ffe707b7, the branch of `bt_on_ok_error` for ERROR or timeout |
| ffe6f074 | `bt_show_connected` | `bt_restore_ok_text` | called only at ffe707b2, on OK to AT+RESTORE; sends event 0x10, on which MAIN fffaffc8 clears the paired list |
| ffe6fd42 | `bt_fmt_fallback` | `bt_fmt_decimal` | `sprintf(buf, "%d", val)`, format string at FFE8FDC3 |
| ffe71f48 | `disp_task_start` | `disp_task_irq_init` | only calls ffe7340b, which sets up TPU3 and vector 136 and starts nothing |
| ffe6e8e1 (was C) | `bt_get_status_icon` | `bt_get_event` | reply byte +0x12 is a set of event bits in MAIN `link_parse_sub_frame` (fffb0706), not an icon |

## 2. Findings

- **The headset hang-up report toggles transmit (C).** The module line `+HFPHUNG` flips 0xE6BE while the BT VOX is off (ffe6f156). `link_build_reply` turns the change into reply byte +8 bit 2, and MAIN `vox_update_from_link` (fff93ad0–fff93ae1) toggles 0x3956E bit 3 while Bluetooth is connected. That bit leads to 0x3956E bit 1, on which `ptt_mic_poll` (MAIN fff93b76) calls `ptt_on_press`. That the line comes from the headset's button is I: only the module's manual or a test would show it.
- **Bluetooth event byte (C).** The second argument of `bt_set_state_text` is an event for MAIN: 0x02 connected, 0x04 disconnected, 0x08 device found, 0x10 restore done, 0x20 paired-list entry. Link state 0 means connected.
- **Failed restore is silent (C).** After ERROR or a timeout, SUB sends no event for AT+RESTORE.
- **The display interrupt is raised by software (C).** `link_handle_frame` sets IR136 at ffe41044–ffe41049 when both display frames are stored. No code sets TSTR bit 3, so TPU3 never counts.
- **`play_seek` ignores mode 2 (C).** Only mode 1 does anything (ffe6d0f6–ffe6d0fb). `play_ff_req` and `play_rew_req` pass 2, so the first jump happens on the first expiry of timer 4, 0.5 s later.
- **Pause and resume of a recording are unreachable (C).** The only calls, ffe40d67 and ffe40d89, test a byte that ffe40d38 has just set to 0.
- **Scan-end branch is unreachable (C).** `bt_parse_scan_line` never writes `*status`, so `bt_on_scan` never sends scan event 3.
- **Append stream closes a handle twice (C).** On a write error ffe6c4a2 closes the file and `sd_stream_append_close` closes the same pointer again (ffe6dc14). MAIN V01.03 never opens this stream (open_OK.md).
- **`rec_recover_fix_file` returns -1 when its padding write succeeds (C)** (ffe6b3ea–ffe6b3f3). The caller ignores the result.

## 3. Prototype changes

Checked at a call site or in the entry code: `play_seek` (R1–R3, ffe6ae00), `bt_apply_main_settings` (R1, R2, ffe40a72–ffe40a7a), `bt_restore_timeout` (no argument), `disp_text_center_x` (stack bytes +4 and +5, pointer +8; ffe82984–ffe829a3), `sd_job_append_stream_check` and `sd_append_stream_step` (no arguments). In `bt_set_state_text` and `bt_set_status_text` only the parameter name `icon` became `event`. The two stack bytes of `disp_text_center_x` are given as one `ushort`, as in `disp_draw_frame`.

## 4. Corrected `C` rows

- ffe6e8e1: renamed, see above.
- ffe6e973 and ffe6ef33: 0xA9E2 is an event byte, not an icon.
- ffe706bb: names of the two restore branches.

## 5. Row left at I

- `isr_usb0_resume` (ffe70cf1): the body and vector 90 are C, but the code does not test the resume flag. "Resume" is only the RX64M/RX71M vector name USBR0, and the exact chip is itself inferred. The part number or the hardware manual's vector table for it would settle the name.

## Proposed edits elsewhere

| File | Row | Column | Exact old text | New text |
|---|---|---|---|---|
| `annotations/sub/sub_vSB.tsv` | 923a | comment | `sd_append_stream_done` | `sd_append_stream_error_cb` |
| `annotations/sub/sub_vSB.tsv` | 963b | comment | `sd_append_stream_done` | `sd_append_stream_error_cb` |
| `annotations/sub/sub_vSB.tsv` | a9c3 | comment | `bt_show_connected` | `bt_restore_ok_text` |
| `annotations/sub/sub_vSB.tsv` | a9e2 | comment | `+0 icon` | `+0 event bits` |
| `annotations/sub/sub_vSB.tsv` | a9e2 | comment | `read by bt_get_status_text/_icon` | `read by bt_get_status_text, bt_get_event` |
| `annotations/sub/sub_vSB.tsv` | aa07 | comment | `bt_show_connected/bt_restore_done` | `bt_restore_ok_text/bt_restore_failed` |
| `annotations/sub/sub_vSC.tsv` | e1f9 | comment | `0 idle, 1 disconnected (bt_off_req, HFP event 3), 2 connected, 3 connecting` | `0 connected (HFP event 1), 1 disconnected (bt_off_req, HFP event 3), 2 never set in V01.02, 3 connecting` |
| `annotations/sub/sub_vSC.tsv` | e1f9 | comment | `bt_poll_state_changed` | `bt_poll_hung_toggle` |
| `annotations/sub/sub_vSC.tsv` | e1fc | comment | `bt_restore_done` | `bt_restore_ok_text, bt_restore_failed` |
| `annotations/sub/sub_vSC.tsv` | e6be | confidence, comment | `I`; `bt_poll_state_changed` | `C`; `bt_poll_hung_toggle` |
| `annotations/sub/sub_vSC.tsv` | e6c6 | confidence, comment | `I`; `bt_poll_state_changed when the link is idle` | `C`; `bt_poll_hung_toggle while connected (link state 0)` |
| `annotations/sub/sub_vSE.tsv` | ffe8fdc3 | comment | `bt_fmt_fallback` | `bt_fmt_decimal` |
| `annotations/sub/sub_vSB.spec` | struct `sb_bt_status_t` | field +0x00 | `0x00 byte     icon   C` | `0x00 byte     event  C` |
| `annotations/sub/sub_rS3.tsv` | ffe7340b | name, type | `sys_tick_timer_start` | `disp_irq136_init` |
| `annotations/sub/sub_rS3.tsv` | ffe7340b | comment | `Configures TPU3 (TCR=0x41,TMDR=2,TGRA=0x1d4b)` | `Configures but does not start TPU3 (TCR=2, TMDR=0, TIER=0x41, TGRA=0x1D4B)` |
| `annotations/sub/sub_rS3.tsv` | ffe7347a | comment | `One-shot: clears TPU3 status` | `Requested by software (link_handle_frame sets IR136, ffe41049); TPU3 never runs. Clears TPU3 status` |
| `annotations/main/main_rB.tsv` | fff93a88 | comment | `bits 0/2/3 -> VOX/activity state 0x3956e (bits 6,2,3,5,4,1)` | `bit0 key, bit2 headset +HFPHUNG toggle (flips 0x3956e.3 while BT connected), bit3 BT VOX -> state 0x3956e (bits 6,2,3,5,4,1)` |
| `docs/open-questions.md` | line 102 | text | `bt_fmt_fallback` | `bt_fmt_decimal` |
| `docs/notes/sub_rS2.md` | line 18 | text | `bt_get_link_status/_status_text/_status_icon` | `bt_get_link_status/_status_text`, `bt_get_event` |
| `docs/notes/sub_rS3.md` | line 17 | text | `TPU3 one-shot started by `sys_tick_timer_start`` | `set up by `disp_irq136_init`, requested by software through IR136` |

`docs/notes/open_OD.md` (lines 102 and 169) also has `bt_fmt_fallback`; it is a dated record and can stay. If `sys_tick_timer_start` is renamed, `docs/notes/open_OI.md` and `docs/notes/open_OC.md` mention the old name in the same way. `annotations/sub/functions.tsv` is generated.

## New open questions

- Which module sends `+HFPHUNG`, and on which headset action? The AT command manual of the module or a test with a headset would answer it.
- What are 0xE1F4 and 0xE1FD for? They are written by `bt_hung_event` and `bt_off_req`, and nothing outside `bt_hung_event` reads them.
