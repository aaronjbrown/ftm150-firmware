# Open items OL: external PTT in cross-band repeat (22), downward memory scan (23), CTCSS minimum period (24), 0x3984B bit 7 (25)

*Source: static reading of MAIN V01.03 (`work/bundle/main/{decomp.c,disasm.asm}`, MAIN ROM tables and instruction bytes). Nothing was tested on a radio. Bits are numbered from 0 = LSB. C = shown by code or data that was read; I = reasoned.*

## Question 22: cross-band repeat and the external PTT

**Verdict: confirmed. The external PTT can transmit in cross-band repeat (C). It uses the repeater audio path, not the data-input path (switch settings C, what is heard I).**

- `ptt_ext_poll` `fff9333e` runs from `io_poll_inputs` (`fff92c03`) and reads PORT7 bit 5; low calls `ptt_ext_press` `fff93377`, high calls `ptt_ext_release` `fff93489`. It returns without polling while either band task state (`0x3056A`, `0x3057A`) is 3, so a press during an ongoing repeat is only seen when that repeat ends.
- `ptt_ext_press` tests, in order: `0x39795` bits 2 and 3 (debounce, already pressed), menu level `0x39400`, `0x3979C` bit 1 (direct entry), `0x397A2` bit 7 (PTT already active), then for the data band scan (`fff933e5`), WX (`fff933f6`), RX inhibit (`fff93406`) and scope (`fff93416`). It never reads `0x39843` bit 6. The microphone handler `ptt_on_press` `fff93ca5` does, and refuses with `ptt_press_reject` unless the band is held.
- It then sets `0x397A2` bit 7 (`fff9347c`) and calls `txrx_request_tx_if_idle` `fff943c9`, which only refuses if a band already transmits. The path goes on through `txrx_post_ptt_event` `fff943e0`, `ui_evt_poll` `fffa189d`, `txrx_ptt_event` `fffa20b3` and `tx_start` `fff899a2` (called at `fffa2179`). No step tests `0x39843` bit 6. The normal refusals (no usable memory, dual receive, WX, out of band) still apply.
- `band0_task_tx` `fff8d526` and `band1_task_tx` `fff8d64d` go to substate 1 when the bit is set (`fff8d568`-`fff8d576`). With VOX off and `0x397A2` bit 7 set (`fff8d57c`-`fff8d58d`) they continue as a normal transmission until the PTT is released or the time-out timer ends it. With VOX on, `tx_end` follows at once (after a DCS tail if DCS is used).
- Audio: `audio_path_tx` `fff9557d` tests `0x39843` bit 6 first (`fff955c7`-`fff955d1`) and selects `audio_path_tx_xband_rpt` `fff9571d` (PD3=1, PD6=0, P64=1). The external-PTT branch (`fff955d7`, `audio_path_tx_mode_a8` `fff956e7`: PD3=0, PD6=0) comes later and is not reached.

**Unknown:** that P75 is the PTT pin of the DATA jack (I); what audio goes out, which depends on board wiring; confirmation on a radio. The T-CALL key (`key_fn_tcall` `fff94080`) and PC command `pccmd_35_tx_on` `fffacfd3` also reach the request path and were not checked for this mode.

## Question 23: a downward memory scan with no eligible channel

**Verdict: partly confirmed. One key sequence can remove the last eligible channel of a running M-GRP scan. Each step is C; the whole sequence, and so the hang, is I until tried on a radio.**

### Scans do run downward (C)

- `key_mem_scan_hold_b` `fffa3a7e` (long key `0x12`) starts a scan with the down flag. Turning the dial the other way during a scan changes the flag too (`dial_mem_step` `fffa3e2c`). `scan_tick_mem` `fffa4e6f` copies it to `0x3979F` bit 3 and calls `scan_mem_step` `fffa4eee`, then `mem_step_next_used` `fffa4251`.
- The scan start and the band reload (`fffa1efc`, `fffa1fa4`) check `mem_scan_list_empty` `fff8f894`. A scan tick does not.

### Who can change the list during a scan

The scan reads only the RAM cache `g_mem_used_cache` `0x305A4` and the band's filter flags.

| Source | Result while a scan runs |
|---|---|
| Up/down, PTT, BACK, BAND on the scanning band | stop the scan (`mem_key_step` `fffa3d46`, `band_apply_mode_change` `fffa67ed`) |
| Opening either memory list on the scanning band | refused (`fff9e726`-`fff9e72d`, `memw_or_pmg_register` `fff9ebd5`) |
| Write list, skip flag, M-GRP toggle on the other band | refused with a beep when the scanning band is in memory mode (`fff9ebd5`, `medit_toggle_skip` `fffa038f`, `mem_toggle_mgrp` `fffa04a0`) |
| SETUP menu | only the SCAN item opens on the scanning band; scan ticks do nothing while a menu is open (`fffa19cf`-`fffa19d5`) |
| SD restore, clone, PC commands F1 and F4 | write the EEPROM, not the cache; they act after the next start. PC mode also clears the scan flags (`fffa204c`) |
| MEMORY CH RESET, FACTORY RESET | clear the cache inside a menu and then restart the radio (`menu_memory_reset` `fffb4a0b`) |
| **Recall list on the other band** | **not refused, see below** |

### The gap

- Changing the main band (`ui_main_band_toggle` `fffa2866`) does not stop a scan. The tick dispatcher `evt_dial_dispatch` `fffa1996` has no test of the memory-list state `0x393F2`, so the other band goes on scanning while a list is open.
- `memlist_open` `fff9e6f1` (the recall list; opened by dial or up/down in memory mode when `0x3984A` bit 6 is set) tests the scan flag of its own band only.
- In that list the V/M key gives code `0x15` (screen layout `0x13`, tables `fff81ca5`, `fff81cc3`, `fff81de1`). Its long press runs `memlist_key_long` `fff9f91f`, `memlist_long_write` `fff9f800` and `memlist_act_write` `fff9f64f`. None checks for write mode (`0x397A0` bit 2) or for a scan on the other band. The first long press shows popup `0x5D` ("OVER WRITE?"); `key_long_dispatch` `fff9b9d5` explicitly lets a second long `0x15` through while that popup is shown.
- The second press runs `mem_write_from_current` `fff9f6c9`. In the recall list the edit record is a copy of the selected channel, so the channel is written back over itself, but with the skip and **M-GRP bits cleared**. `mem_store_channel` `fffa165d` then updates the cache (`fff98734`).
- So: band B scans downward in M-GRP mode, band A shows the recall list, and the user overwrites the only unskipped M-GRP member. The next tick on band B finds no channel with bit 3 set and the loop does not end (I for the full sequence).
- For a scan without M-GRP this path cannot empty the list: it keeps the used bit and the band and only clears the skip flag.
- The loop runs in the main loop. Only main-loop code writes the cache, and the power key (`pwrkey_poll`) is polled there too, so recovery would need the supply to be removed (I). Upward, the same loss ends in `pwr_off_sequence` after 2000 tries.

**Unknown:** behaviour on a radio. `mem_delete_channel` `fffa01cd` has no scan check either, but the panel key tables give no delete code in the recall list (its layout has no `0x1F` or `0x74`-`0x76`); other sources of those codes were not listed. In PMG mode with the scan flag set, the downward loop would index the 5-entry `g_pmg_list` far out of range; whether a scan can start in that mode was not checked.

## Question 24: the CTCSS minimum-period check

**Verdict: confirmed that the check has no useful effect (C). It cannot cause false decoding of higher tones (C from the later checks). At most, tone squelch drops out slightly more easily on a noisy signal (I).**

- Re-checked: both functions change SP once (`ADD #-0x10,SP`). The 3P/4 limit is stored as a word at `0xC[SP]` (`fffb642c`, `fffb65ad`), and the compare reads the byte `0x9[SP]` (`fffb6433`, `fffb65b4`, instruction bytes `45 01 09`). That byte is first written later (`fffb64b8` in band A), and the callers `tone_edge_a` `fffb6368` and `tone_edge_b` `fffb63be` do not write it. The limit used is a leftover stack byte, 0 to 255.
- The period table `fff8582a` runs from 11194 (67.0 Hz) to 2952 (254.1 Hz), which gives a 750 kHz clock. The intended limit is 8395 to 2214 counts (11.2 to 2.95 ms). The real one is at most 255 counts (0.34 ms), shorter than any CTCSS period.
- The check is used only after a tone is decoded (`0x39794` bit 7 or 6; `fffb642a`, `fffb65ab`), so finding a tone is not affected.
- What still accepts or rejects a tone: each full period must be inside P ± 1/8 (at most 4 misses in the last 16 before decoding, 9 after; `fffb64fd`, `fffb64f8`), the mean of the last two periods must be inside P ± 1 %, and enough matches in a row are needed. A higher tone fails the 1 % window with or without the broken check.
- Intended effect: drop a glitch edge without storing it. Without it, a glitch enters the history and spoils two or three measurements, which delays the reload of the hold timer (`0x3058B`, `0x3059B`: `0x48` or `0x18` ticks of `tick_soft_timers` `fff918d7`).

**Unknown:** how often such glitches occur on a real signal.

## Question 25: who clears 0x3984B bit 7

**Verdict: resolved (C). The reset to defaults clears it, and an EEPROM image can set or clear it. No single-bit clear exists.**

- **Set:** only `BSET #7` at `fff90600` in `pccmd_probe_at_boot` `fff90555`, when the PC probe answers or the bit is already set.
- **Cleared:** `settings_state_defaults` `fff9889a` copies ROM defaults over `0x397F3`-`0x39851`. The byte for `0x3984B` is `0x00` in all three default images (`fff81f99`, `fff81ff9`, `fff82059`). It runs from `settings_soft_reset` `fff99340` (soft reset at power-on, PC command F2, FACTORY RESET item) and `settings_factory_init` `fff99322` (factory reset at power-on, adjust mode); both then save the EEPROM.
- **Loaded:** at start `ram_clear_globals` `fff90e4c` zeroes it and `ee_read_resume_block` `fff9803e` loads it from EE `0xF9` (128 bytes from EE `0x80`).
- **EE `0xF9` is written by:** `ee_write_resume_block` `fff981e3` (copy of the RAM byte), clone receive (`clone_rx_poll` `fffae7da`), SD restore of SETUP or ALL (`bk_restore_group` `fffadf1d`, not MEMORY), and PC commands F1 (`fffad4e8`) and F4 (`fffad635`). Restore and clone save the RAM block before they start and then restart the radio (`fffb3dae`, `fffb48b3`), so the new byte takes effect.
- Every other direct write changes bits 0 to 3 and keeps bit 7 (`fffb4278`, `fffb4296`, `fffb42d7`, `fffb42ea`, `fffb42ef`, `fffafe58`, `fffb4bc3`, `fff9d8e8`, `fff9dea8`, `fff9dee2`, `fff9d9b4`, `fffb22d6`). No word, long or band-indexed store reaches the address.
- **Consequence:** the bit is sticky. Until a reset, region `0x30` is set at every start and the region check is skipped (`fff99168`). A SETUP or ALL backup, or a clone, can carry the bit to another radio. MEMORY CH RESET does not clear it.

**Unknown:** nothing for this question in MAIN V01.03; writes through a pointer computed at run time would not show in the reference scan.

## Proposed edits

### Documents

- `docs/open-questions.md` | remove sections 22, 24 and 25 and their contents rows; add to the resolved table:
  - `| 22 | Cross-band repeat and the external PTT | The external PTT still transmits: nothing on its path tests the mode bit. It uses the repeater audio path. Not tried on a radio. | [open_OL](notes/open_OL.md) |`
  - `| 24 | The CTCSS minimum-period check | It has no useful effect, but a wrong tone still fails the ±1 % check. At most, tone squelch drops out more easily on a noisy signal (**I**). | [open_OL](notes/open_OL.md) |`
  - `| 25 | Who clears 0x3984B bit 7 | The reset to defaults. A SETUP or ALL restore, a clone or a PC write can set or clear it for the next start. | [open_OL](notes/open_OL.md) |`
- `docs/open-questions.md` section 23 | `- **Unknown:** whether a running scan can lose its last eligible channel. The scan start checks for an empty list.` | `- **Known:** the memory recall list on the other band does not check for a running scan. A confirmed long press of V/M there clears the M-GRP bit of the selected channel, which can empty a running M-GRP scan (each step **C**, the whole sequence **I**, notes/open_OL.md).` and new line `- **Unknown:** whether the radio really hangs.`
- `docs/open-questions.md` section 23 | `- **Approach:** trace which key handlers can change the skip flags or the memory group during a scan.` | `- **Approach:** try it on a radio: one M-GRP channel, a downward M-GRP scan on band B, and the overwrite from the recall list on band A.`
- `docs/notes/open_OF.md` line 117 | `so the rear data-jack PTT may still key the radio in this mode. Not traced further.` | `and nothing later on its path does, so the external PTT still transmits in this mode (open_OL.md, question 22).`
- `docs/notes/open_OF.md` line 181 | `- Whether the external PTT (`ptt_ext_press`, `MAIN fff93377`) transmits during cross-band repeat.` | remove
- `docs/notes/open_OH.md` line 215 | `Where that bit is cleared was not traced.` | `The reset to defaults clears it (open_OL.md, question 25).`
- `docs/notes/open_OE.md` line 182 | `confirm on a radio, or by tracing the key handlers, whether a downward memory scan can lose its last eligible channel and hang the main loop.` | `an overwrite from the recall list on the other band can remove the last M-GRP channel (open_OL.md, question 23); confirm the hang on a radio.`
- `docs/notes/open_QT.md` line 112 | after `The instruction bytes were checked in the ROM.` | add ` Effect on the user: see open_OL.md, question 24.`
- `docs/notes/main_types.md` line 88 | `7 PC probe seen (I)` | `7 PC probe seen (C; cleared only by a reset to defaults or an EEPROM image)`

### Names-table edits to existing rows

- `annotations/main/main_rB.tsv:64` | `fff93377` | confidence | `I` | `C`
- `annotations/main/main_rB.tsv:64` | `fff93377` | comment | `Debounced ext PTT press: may swap main band (0x3983b.6), sets 0x397a2.7 (PTT active) and txrx_request_tx_if_idle` | `Debounced ext PTT press (PORT7.5 low): refused in menu, direct entry, scan, WX, RX inhibit and scope; may swap main band (0x3983b.6), sets 0x397a2.7 (PTT active) and txrx_request_tx_if_idle. Does not test cross-band repeat (0x39843.6)`
- `annotations/main/main_rC.tsv:74` | `fff9f800` | comment | `Long key 0x15 in list state 1 (not WX): action 1 and memlist_act_write` | `Long key 0x15 in list state 1 (not WX): action 1 and memlist_act_write. Tests neither write mode (0x397A0.2) nor a scan on the other band, so it also works in the recall list (open_OL.md)`

No new names. No spec lines.
