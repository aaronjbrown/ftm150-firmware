# MAIN range D: fffa2000 – fffabfff

*Source: MAIN range D, `fffa2000`–`fffabfff`. Dated 2026-11-14. Cleaned copy of the workspace findings file.*

Sources: `work/bundle/main/{decomp.c,disasm.asm,functions.tsv,globals.tsv}` and the flash image (big-endian ROM tables).
Names are in `annotations/main/main_rD.tsv`: **195/195 `FUN_` entries named (80 C, 115 I), 0 left unnamed**, plus 8 RAM globals.
Decompiler caveat: in this range Ghidra often drops `return`s after an `if` (e.g. `fffa3973` looks like it always calls
`scan_stop`; the disassembly shows an if/else). I checked the disassembly wherever control flow mattered for a name.

## 1. Subsystem map

| Sub-range | Subsystem | Key functions | Globals / ROM tables |
|---|---|---|---|
| fffa204c–fffa2a77 | UI event handlers dispatched by `fffa189d` (range C) from the event byte **0x393FB** | `dial_evt_band_a/b` (bits 1/0), `key_evt_press_a/b` (bits 5/4 → `fff9a945`), `key_evt_hold_a/b` (bits 3/2 → `fff9b9d5`), `txrx_ptt_event` (bit 6, I), `dial_on_rotate`, `dial_dispatch_by_mode`, `ui_main_band_toggle` | 0x393FB, dial counts `g_dial_steps_a/b` 0x3058C/0x3059C, key codes 0x393D9/0x393DA; dial table **fff85b4c** |
| fffa2c70–fffa3463 | Mode switching VFO/MEM/HOME/WX (V/M key) and memory-search helpers | `key_vfo_vm`/`key_mem_vm`/`key_home_vm`/`key_wx_vm`, `ui_enter_{vfo,mem,home}_mode`, `mem_find_next_used`, `mem_save_last_ch_slot` | settings block 0x30000 slots 0x00–0x1F |
| fffa3518–fffa4efb | Per-mode **key handlers** (ROM table **fff85ac8**, `[mode*7 + key]`), direct entry, scan start/stop, dial steps, scan ticks | `vfo_direct_entry`, `mem_direct_entry`, `scan_vfo_begin`, `scan_stop`, `dial_vfo_step`, `dial_mem_step`, `mem_step_next_used`, `vfo_step_band_a/b`, `scan_tick_*` | 0x39834[band] bit2 scanning, bit3 direction; scan-tick table **fff85b38** |
| fffa500f–fffa562e | Tone search (CTCSS 0–49, DCS 0–103) and **PMG monitor** sweep/bar graph | `scan_tick_tone_search`, `tone_search_step_ctcss/dcs`, `pmg_monitor_*`, `pmg_bargraph_shift` | 0x39745 PMG index, bar rows 0x38A21/0x38A9B/0x38B15/0x38B8F |
| fffa57ea–fffa5911 | Memory recall by number; adjust-mode dispatcher | `mem_recall_channel(ch)`, `adj_item_refresh`, `adj_item_on_dial`, `adj_item_dispatch` | `g_adj_item` 0x39442, adjust table **fff85b60** |
| fffa5962–fffa5f0f | **Service/alignment adjust items** (the 0x400 block handlers of CLNFTM150nn_dat_format.md §5.1, in the ftm150-backup repo) | `adj_item0_reference` … `adj_item9_rf_bias` | `g_ee_block2` 0x30328 (EE 0x400–0x45F), `g_adj_value` 0x393D5 |
| fffa5f71–fffa67ed | Entry buffer, undo record, WX channel load, PMG enter/exit, band mode-change core | `ui_save_undo_record`, `key_recall_undo`, `wx_load_channel` (ROM WX table fff85b90), `pmg_mode_enter/exit`, `band_enter_vfo_mode`, `band_to_memory_a/b`, `band_apply_mode_change` | undo 0x3974A/0x3975A |
| fffa7170–fffabeed | **Display content for SUB**: builders of the SCI6 status frames A (0x36AA0/0x36C44) and B (0x36B68/0x36D0C). SUB renders the LCD from these | `disp_build_frame_a`, `disp_build_frame_b`, `disp_build_edit_screen`, `disp_band_{a,b}_{vfo,memory,home}` (ROM table **fff85bb8** = band*3+mode), `disp_put_freq_digit0..7`, `disp_put_band_char0..2`, `disp_build_adjust_screen`, `disp_popup_*`, `key_decode_sub_frame` | popup text table **fff80e45** (0x22 B each), labels fff81b27, key-guide table **fff85bcc/fff85bd0**, adjust labels **fff81e71** |

(`link_*`/`sci6_*`/`isr_sci6_*` between fffa6878 and fffa7025 and fffabf24–fffabfd3 were already named by main_backup/link_protocol.)

### Key table fff85ac8 (`FUN_fff9beae`: index = mode*7 + key)

Mode = `g_mode` (0 VFO, 1 MEM, 2 HOME) or 3 when the WX flag (flags1 bit3) is set. Key index: 0 = digit key (code < 0x11),
1 = key 0x11, 2 = key 0x12, 3 = key 0x15 (V/M), 4/5 = keys 0x11/0x12 held (from `fff9b9d5`), 6 = digit held. **C**

| Mode | 0 digit | 1 (0x11) | 2 (0x12) | 3 V/M | 4 hold 0x11 | 5 hold 0x12 | 6 hold digit |
|---|---|---|---|---|---|---|---|
| VFO | key_vfo_digit | key_vfo_up | key_vfo_down | key_vfo_vm | key_vfo_scan_hold_a | key_vfo_scan_hold_b | key_vfo_digit_hold |
| MEM | key_mem_digit | key_mem_up | key_mem_down | key_mem_vm | key_mem_scan_hold_a | key_mem_scan_hold_b | key_mem_digit_hold |
| HOME | key_err_beep | key_home_up | key_home_down | key_home_vm | key_home_nop | key_home_nop | key_err_beep |
| WX | key_nop | key_wx_up | key_wx_down | key_wx_vm | key_wx_scan_hold_a | key_wx_scan_hold_b | key_nop |

"up/down" follows the step sign (0x11 → +1 with beep 06, 0x12 → −1 with beep 07) and is **I**.

Other tables: fff85b4c dial (VFO, MEM, HOME, WX, menu=`fffb1261`); fff85b38 scan tick (VFO, MEM, nop, WX, tone search);
fff85bb8 per-band screen (A: VFO, MEM, HOME; B: VFO, MEM, HOME); fff85bcc/fff85bd0 key-guide layouts indexed by screen id (frame B +2).

### Adjust items (fff85b60, item = [0x39442], labels from ROM fff81e71)

| # | Handler | Label | EE block2 byte(s) (EE 0x400+) | Tag |
|---|---|---|---|---|
| 0 | fffa5964 | REFERENCE | 0x2C/0x2D (by 0x397BE.1), sub-item 0x2F | C (bytes), label I |
| 1 | fffa5a17 | TUNE | 0x00/0x03/0x05/0x08 by band range (0x3808C) | C/I |
| 2 | fffa5ac1 | POWER | 0x0A + power level (+UHF) = 0x30332[] | C |
| 3 | fffa5b5d | DEVIATION | 0x12 VHF / 0x13 UHF | C/I |
| 4 | fffa5be2 | DCS DEV | 0x14 / 0x15 | C/I |
| 5 | fffa5c82 | CTCSS DEV | 0x16 / 0x17 | C/I |
| 6 | fffa5d22 | SMETER | 0x18–0x1E or 0x36–0x3C (display only here) | C/I |
| 7 | fffa5e1f | SQL | 0x20–0x26 or 0x3E–0x44 (display only here) | C/I |
| 8 | fffa5f0e | BATTERY | – (RTS) | C |
| 9 | fffa5f0f | RF BIAS | 0x30 / 0x31 (by 0x3984A.0) | C/I |
| 10, 11 | fffa5962/63 | ADCOFFSET, – | – (RTS) | C |

The label order matches the table order for items 0–10 (the labels follow one another in ROM). Mapping a label to a handler is therefore **I**, but strong for POWER (it matches the TX-power drive array). Items 3–5 only accept VFO band 1 or 3 (144/430). On other bands they set the error flag 0x39799.3. Every changing item ends in `ee_write_block2`.

## 2. Relevance to settings storage / SD backup

- **EE 0x0400–0x045F (block2)** is written in this range only by the adjust items above (`ee_write_block2`), which run only in service/adjust mode (`[0x397CC].2`). This confirms §5.1 of CLNFTM150nn_dat_format.md, and the table above gives byte meanings for that block. An ALL restore never writes it back. **C**
- **Settings block 1 (EE 0x280–0x2FF, RAM 0x30000)**: `mem_save_last_ch_slot` (fffa3235) stores the current memory channel as a u16 at offsets 0x00/0x10 (normal), 0x0A/0x1A (M-GRP mode, flags3.5) or 0x02+2·bank/0x12+2·bank (band select, flags3.6), for band A/B. These words are part of the ALL/SYS backup. Byte **0x59** (EE 0x2D9) selects a 10/20/40-tick timer for PMG/dual-watch sweeping (`pmg_monitor_start`, `fffa22bc`, `pmg_mode_enter`). **C** (field meaning I)
- Operating-state bytes (EE 0xA0–0xFF mirror 0x397F2): this range changes g_mode_a/b (0xC0/0xD0), g_mem_ch_a/b, prev-mode 0x3981C/0x3982C (EE 0xCA/0xDA), WX index 0x39817 (EE 0xC5), flags 0xE1–0xE4 / 0xF1–0xF4, and sets `g_sys_flags.7` (state dirty) on mode changes. So they reach EE 0xA0 through the normal state save. **C**
- The SCI6 frame builders here produce **display content only**: frame A/B bytes 0x00–0xBC, popup texts and key-guide maps. They are not backup data. The job trailer (+0x86/+0xBD..) stays with `link_send_frame`. The SUB-side LCD text uses the font 0–9 = 0x00–0x09, A–Z = 0x0A–0x23, a–z = 0x24–0x3D, space 0x64. **C**
- Popup messages that relate to SD: `disp_popup_sd_full` (msg 0x1F "SD Card Full", from `link_sm_poll`). The message table fff80e45 also has "Can't FORMAT" (0x4B), "MEMORY Resetting..." (0x2E) and "Completed"/"Not Completed". **C**

## 3. Globals named

`g_dial_steps_a/b` 0x3058C/0x3059C, `g_adj_item` 0x39442, `g_adj_value` 0x393D5, `g_undo_pending` 0x3974A, `g_undo_rec` 0x3975A,
`g_popup_timer` 0x39551, `g_keyguide_map` 0x39379. I left these unnamed because they are shared widely or already named elsewhere: 0x393FB (UI event bits; bit0 dial B, bit1 dial A, bit2/3 held key B/A, bit4/5 key press B/A, bit6 PTT?, bit7 → `fffa1eb0`), 0x39834/0x39844 (per-band scan flags: bit2 scanning, bit3 direction), 0x39560 popup id, 0x386ED/0x3942F (already `g_entry_buf`/`g_entry_len`).

## 4. Open points

- `txrx_ptt_event` / `txrx_ptt_release_sequence` (fffa20b3/fffa22bc): the TX-prohibit popup suggests a PTT/TX request event. I did not trace the setter `fff943e0` far enough to tell press from release. **I**
- The `disp_*` names for frame-B screens (`disp_build_frame_b_scope`, the key-guide layouts) are role guesses from the data copied. **I**
