# Sceptical check of the firmware-bug claims (questions 23 and 28), work list H2, 2026-12-27

*Source: static reading of `work/bundle/{main,sub}` (disassembly first) and of the two flash images. MAIN V01.03, SUB V01.02. Nothing was tried on a radio.* **C** = shown by code or data that was read, **I** = reasoned. In every section the code is **C** and what the user would see is **I**, unless marked otherwise.

## 1. Verdicts

| Claim | Verdict | Correct statement |
|---|---|---|
| 8.33 kHz step-down | **Partly right, misleading as written** | The unrounded code never reaches the VFO: `vfo_align_to_step` `MAIN fff875bc` puts it back on the grid. Single steps down are always right. Only a fast turn (2, 5, 8, 11 or 14 clicks in one event) can land one channel too low. The band scope skips the alignment, so its sweep sits up to 5 kHz off the grid. |
| Oldest backup lost first | **Right, wording too broad** | Ten slots per type (ALL, MEM, SYS), not ten in all. The oldest file of the same type is deleted when the new one is opened. If the backup fails before that point, nothing is lost. "Oldest" means oldest by SUB's file time. |
| Failed close shown as "Completed" | **Confirmed in code, effect smaller than it sounds** | A failure in the closing step does give "Completed", but every earlier write was already synced and checked, so the file is normally complete. |
| Second FAT not updated | **Confirmed in code** | Only a format writes both copies. |
| Dual receive, key filter | **Confirmed in code** | Affects mic UP/DWN while band B is held on Home. The dial works, and the hold ends by itself after about 5 s. |
| Dual receive, flags | **Confirmed in code** | Each look at Home clears the 1 MHz, 5 MHz and 10-channel step modes. |
| PMG level bars | **Confirmed in code, small and brief** | With band B as main band, the bars can be blank or misplaced after deleting an entry or leaving a PMS range, until the next sweep. |
| Endless downward memory scan (Q23) | **Loop confirmed; the whole sequence is I** | No limit, no watchdog. It should not come back after a restart: the reload at start-up stops a scan with an empty list. |

## 2. Failed close shown as "Completed"

- **C** `bk_check_link_abort` `MAIN fffad896` sets the error bit (`0x397A5` bit 2) only while `0x397AE` bit 7 or 6 is set. `bk_stream_next_group` clears bit 7 at `fffada3d`, when it asks for the close.
- **C** In `bk_menu_backup` `fffb3dae` the closing loop (`fffb3ef4`–`fffb3f04`) waits only for the request word `0x38164` to become 0. `fffb3f10`–`fffb3f1e` then chooses "Completed" or "Error" by `0x397A5` bit 2. An abort (`link_abort` `fffacaf4`) also zeroes the request, so it reads as success. No other place sets the bit for a backup; the other two setters belong to restore (`fffadf3f`) and clone (`fffaea03`).
- **C** SUB cannot report the failure either: `sd_fclose_if_open` `SUB ffe6c752` returns nothing, and `sd_stream_write` `ffe6b916` answers op `0x11` with success.
- **C** What limits the damage: with the journal on, `fs_fwrite_inner` `SUB ffe469e8` syncs after every write (`ffe46b5d`) and returns an error if that fails, which MAIN shows as "Error". The close only repeats the directory entry, updates FSInfo and clears the journal (`ffe452da`, `ffe453fb`).
- **New, code C, effect I: possible endless "Saving...".** If the card is removed between two writes, SUB reports "no card" and `link_sm_poll` `MAIN fffabf24` goes to state 1, not to the error state 7. The loop at `fffb3ecb`–`fffb3ee4` ends only on state 7 or a cleared bit 7, so it keeps waiting. After the card is put back, `link_st5_idle` `fffac06e` does not accept the waiting request. The loop does not poll the power key, so the supply would have to be removed. A card pulled during a write gives "Error" instead. The restore loop was not checked for the same fault.

## 3. Oldest backup lost first

- **C** `bk_pick_slot_name` `MAIN fffac3bb` keeps a separate ten-entry index for each type, newest first. A new backup moves the entries down, the tenth drops out, and its file name is reused. With fewer than ten files of that type a free name is taken and nothing is lost.
- **C** The order comes from the file times in SUB's index (`SUB ffe6667b`), so a wrong clock changes which file counts as oldest.
- **C** SUB opens the file with mode "w" at op 5, the first data group. `fs_fopen_open_entry` `SUB ffe44757` deletes the old directory entry and frees its clusters (from `ffe44fc8`), then creates the new file. The journal protects metadata only and brings no data back.
- Lost if the backup fails after that point (card pulled, power lost, write error). Not lost if it never gets there (no card, write-protected card: checked before the delete).
- **A full card is not such a case (I).** The index lists only files of the exact size of their type, so the deleted file frees as many clusters as the new one needs, unless something else takes them. With ten listed files of a type, a full card should therefore still give a complete backup.

## 4. Second FAT not updated

- **C** `fs_fat_cache_flush` `SUB ffe4b0b0` (`ffe4b133`–`ffe4b141`) and the write-back in `fs_fat_cache_load` (`ffe4a8f1`–`ffe4a900`) copy to the second FAT only if a cache line is one sector long. Drive I: uses five (`ffe6139f`). The line size has two writers only: `ffe4a742` and the zero at attach, `ffe537b0`.
- **C** `fs_fat_write_sector` `ffe52741` would write both copies, but only without a cache, and attach fails if the cache cannot be set up. `fs_dev_write` `ffe4d54e` does no mirroring.
- **C** The lead from job G2 holds: `fs_set_fat_cache_1sect` `ffe4a672`, `fs_fat_copy` `ffe4d226` and `fs_fat2_init_empty` `ffe4d06e` have no call in the disassembly, and none of the three addresses occurs as a little-endian pointer in the SUB image.
- Effect: the radio itself does not notice. A PC check may report that the FATs differ. A repair must take the **first** FAT as the good one.

## 5. 8.33 kHz step-down

- **C** In `vfo_step_freq` `MAIN fff873ae` the down path rounds the code (`fff874f4`–`fff8751c`) and then stores the plain difference over it (`fff875a0`–`fff875b2`).
- **C** What the claim misses: `vfo_dial_step_apply` `fff88d03` then calls `vfo_align_to_step` `fff875bc` (at `fff88f80`, table `fff8048e`), except when the band runs the scope or PMG sweep (`0x39836`/`0x39846` bit 0).
- A Python model of both functions with the ROM tables `fff8024e`, `fff8038e`, `fff8048e` and `fff85536`, for 108–136.9 MHz and 1 to 16 steps per event, gives: upwards 0 wrong of 55,200; downwards 12,650 off the grid before the alignment and 5,750 wrong after it. It does not model band edges, the automatic mode/step choice or the PLL.

| Start | Clicks down in one event | Result | Should be |
|---|---|---|---|
| any channel | 1 | correct | |
| 120.0333 | 2 | 120.0083 | 120.0167 |
| 120.0083 | 2 | 119.9833 | 119.9917 |
| 120.0417 | 5 | 120.0000 | 120.0000 |

- The wrong cases are 2, 5, 8, 11 or 14 steps from channels at .xx333/.xx833 (code 5) or .xx083/.xx583 (code D). The result is always a valid channel, one too low. **C** The count per event comes from the dial (`enc_dial_get_delta` `fff966c9`); while the scope runs it is forced to 1 (`vfo_step_band_a` `fffa4b1a`, `vfo_step_band_b` `fffa4c26`), so the fault cannot occur then.
- **Scope.** **C** `scope_setup_vfo_range` `fff8e7e2` finds the low edge with unaligned steps down (call `fff8e8e7`), and the sweep `scope_sweep_step` `fffa500f` steps up from there. Each step down drifts by about 208 Hz. Model, upward sweep:

| Centre | Span | Low edge (should be) | Centre column is measured at |
|---|---|---|---|
| 120.0250 | wide (±23) | 119.8383 (119.8333) | 120.0300, 5.0 kHz high |
| 120.0250 | narrow (±11) | 119.9350 (119.9333) | 120.0267, 1.7 kHz high |
| 120.0083 | wide | | 3.3 kHz high |

- A steady carrier would therefore look weaker, or appear one column to the left (**I**). The first pass, which starts at the centre, and the downward sweep (`0x30505` bit 2) were not modelled.
- 8.33 kHz can be chosen only in the AIR band. AUTO uses 25 kHz there, up to 137 MHz (`fff80100`).

## 6. Dual receive: key filter

- **C** `dual_rx_hold_key_filter` `MAIN fff9e448` is called for band A (`fff9b256`) and for band B (`fff9b7b7`), in both cases only while that band is held on Home (`0x30504`/`0x30514` bit 0). For keys `0x11`/`0x12` it raises event bit 7 (`fff9e4ac`) without testing the band. Bit 7 is `dual_rx_resume_a` `fffa1d05`; band B needs bit 6, `dual_rx_resume_b` `fffa1d47`.
- **C** The keys are the microphone's UP and DWN (`main_rB.md`, ladder table).
- **C** Other ways out for band B are correct: `dial_on_rotate` `fffa24a4` raises bit 6 for band B (`fffa271f`), and the receiver tasks raise it when the hold timer has run out (`fff8c52b`, `fff8d1b8`, `fff8d267`). The timer is 100 ticks of 20 Hz, 5 s.
- Effect: with band B as main band and held on Home, mic UP/DWN gives the refusal beep and the hold goes on. If band A is at that moment also on Home, its look at Home ends early.

## 7. Dual receive: flags

- **C** `dual_rx_check_home` `MAIN fffa1c05` reads `0x30504` (`fffa1cb9`), clears bit 6 and stores it back. It then sets bit 7 in the same copy (`fffa1cea`) and stores it into `0x30503` (`fffa1cf3`) instead of a copy of `0x30503`. Band B: `0x30514` into `0x30513`.
- **C** Lost at each look at Home: 10-channel step (bit 0), RX inhibit (bit 1), 5 MHz step (bit 2), "scope was on" (bit 3), 1 MHz step (bit 4), beep mute (bit 5) and "no memory" (bit 6). `band_eval_rx_inhibit` `fff889b8` works bit 1 out again; nothing restores the step bits. The resume functions clear only bit 7.
- **C** Bits 4 and 5 of `0x30504` can also be carried over. They are set only while a receiver ready pin (P02 or PA1) reads low (`tick_4hz` `fff9295b`, `fff8bd27`), so a spurious 1 MHz step is possible but should be rare (**I**).
- Effect: with DUAL RECEIVE MODE on, the fast step chosen by a long press on DIAL (`dial_fast_step_toggle` `fffa2a77`, normally kept for 3 s) ends at the next look at Home. With a short interval it is hardly usable.

## 8. PMG level bars

- **C** `pmg_levels_save` `MAIN fff9f1f9` uses the start index `0x3058E` when band B is selected; `pmg_levels_restore` `fff9f2ff` uses `0x3059E` (`fff9f366`, `fff9f37c`) for the same arrays. The branch for band A is right.
- **C** It has two callers: `pmg_exit_pms_range` `fff9eb41` and `pmg_delete_entry` `fff9ef4c`. Both first call `band_to_memory_cur`, which restarts the sweep and zeroes the whole level arrays (`scope_refresh_other_band` `fffa5ff7`, `scope_start_mem` `fff8e3b9`, `scope_clear_buffers` `fff8f247`).
- **C** In PMG the start index is 60 minus the number of used entries before the current one (`scope_setup_mem_range` `fff8eb30`). `0x3059E` holds what band B's own last sweep left there, or 0 since power-on. If it is 0, the levels go to cells 0–4, which PMG does not show. All values stay inside the 121-byte arrays, so nothing else is overwritten.
- Effect: blank or shifted bars until the sweep has measured the entries again. The peak marks come back only with a new signal.

## 9. Endless downward memory scan (question 23)

- **C** `mem_step_next_used` `MAIN fffa4251`: upwards the counter `0x39A92` stops the search above 1999 and leads to `pwr_off_sequence` (`fffa4788`). Downwards during a scan both bands wrap from 0 to 998 without a counter (band A `fffa43fe`–`fffa4424`, band B `fffa4688`–`fffa469e`). Without a scan the search ends at channel 0. No write to the watchdog registers `0x88020`/`22`/`30`/`31` was found.
- **C** A scan cannot start with an empty list: `key_mem_scan_hold_b` `fffa3a7e` and its band A twin test `mem_scan_list_empty` `fff8f894`, with the same filters as the step, and show "No Memory". The scan tick `scan_tick_mem` `fffa4e6f` does not test it.
- **C** The list can become empty during a scan. `memlist_open` `fff9e6f1` tests the scan flag of its own band only (`memw_or_pmg_register` `fff9ebd5`, the V/M write entry, does test the other band and refuses). In the list, a long V/M asks "OVER WRITE?" and a second long V/M passes the popup (`fff9ba5d`–`fff9ba82`) and reaches `mem_write_from_current` `fff9f6c9`, which clears skip, link and M-GRP. `evt_dial_dispatch` `fffa1996` goes on scanning the other band while the list is open.
- **C, each step; whole sequence I:** the main loop would then stop, with it the power key. The supply must be removed.
- **C, new: it should not hang again.** The scan flag may be saved at power loss, but start-up raises the reload event (`sys_init_and_run` `fff90069`), which `ui_evt_poll` `fffa189d` serves first. `band_a_reload` `fffa1efc` and `band_b_reload` `fffa1fa4` test the list, clear the scan flag and go to VFO mode.
- Not checked: a scan together with PMG, `open_OL.md`'s open point.

## 10. Tests for an owner

**Before any test:** make an ALL backup, copy the whole card to a PC, and check that the copy opens. No test needs to transmit: do not press PTT, and connect a dummy load instead of the antenna wherever a test does not need reception, in case PTT is pressed by mistake. T2, T3 step 4 and T4 need reception: keep the microphone hung up except to press UP. No test may write to the alignment block at EEPROM `0x400`–`0x47F`: restore only backups made by this same radio, and do not use service modes. Key steps are taken from the code and may differ slightly in the manual.

| Test | Worth it? |
|---|---|
| T1 fast step with dual receive | Yes, no risk |
| T2 mic UP/DWN on held band B | Yes, no risk |
| T3 8.33 kHz | Yes, no risk |
| T4 PMG bars | Yes, low risk (one PMG entry) |
| T5 second FAT | Yes, read-only on the PC |
| T6 oldest backup | Yes for the slot choice, on a spare card. **No** for the failure half: it needs the card pulled or the power cut during a write |
| Pulling the card while closing or saving | **No.** It cannot be timed, may damage the card, and may leave the radio at "Saving..." |
| Endless scan (Q23) | **Not recommended.** It needs the supply to be cut and changes a memory |

**T1, fast step (section 7).** 1. In VFO mode, long-press DIAL and turn it: the frequency moves in 1 MHz steps. Note that the mode ends by itself after about 3 s. 2. Set a Home channel without a signal. In SETUP set DUAL RECEIVE MODE to PRIORITY SCAN and the interval to 0.5 s. 3. Back in VFO mode, long-press DIAL and turn it at once. *Claim right:* the 1 MHz step ends within about half a second. *Wrong:* it lasts about 3 s as before. *Undo:* set DUAL RECEIVE MODE and the interval back.

**T2, mic keys (section 6).** 1. Make band B the main band, set its Home channel to a frequency with a steady signal (a broadcast or weather station), and turn DUAL RECEIVE MODE on for band B. 2. When the radio stops on Home, press mic UP within 5 s. *Claim right:* refusal beep, the radio stays on Home; turning DIAL instead leaves Home at once. *Wrong:* UP leaves Home. 3. Repeat with band A as main band: UP must leave Home. *Undo:* restore the Home channel (write its old frequency down first) and the setting.

**T3, 8.33 kHz (section 5).** Receive only. 1. AIR band, set STEP to 8.33 kHz by hand, not AUTO. 2. Go to 120.0333 and turn DIAL down one click at a time: every channel must be right, with no odd digits. *If a single click gives an odd frequency, this note is wrong.* 3. From 120.0333 turn two clicks down as fast as possible, several times. *Right:* sometimes 120.0083 instead of 120.0167. *Wrong:* always 120.0167. A miss proves little, because both clicks must fall into one event. 4. Optional, needs a signal generator at receive level: 120.0250 AM, scope on, wide span. *Right:* the bar is weaker than with a 25 kHz step or sits one column to the left. *Undo:* set STEP back to AUTO.

**T4, PMG bars (section 8).** 1. Write down the PMG entries. 2. Switch the radio off and on, make band B the main band and enter PMG with at least three entries, one with a steady signal. 3. Select an entry that has no signal, delete it with a long press on PMG and watch the bars. *Right:* all bars vanish and come back one by one. *Wrong:* the other bars stay. 4. Repeat with band A as main band: the bars should stay. *Undo:* register the deleted entry again. The effect may be too brief to see; a phone video helps.

**T5, second FAT (section 4).** 1. Format a spare card in the radio (**this erases the card**) and make one backup. 2. Take the card out and image it on a PC, or run a check in no-change mode (`fsck.fat -n`). *Right:* the two FATs differ. *Wrong:* they are the same. *Undo:* nothing was changed. Do not let a tool repair the card from the second FAT; copy the files off first.

**T6, oldest backup (section 3).** Use a spare card and SETUP (SYS) backups, which are the smallest. 1. Make ten SETUP backups, a minute or more apart, with the clock set. Copy the card to a PC. 2. Make the eleventh and list the files on the PC. *Right:* still ten SYS files, and the name of the oldest one now holds the newest. *Wrong:* eleven files, or another name was reused. *Undo:* write the PC copy back to the card. The oldest backup on this card is replaced by design, so do not use the card that holds your real backups.

**Q23, only for an owner who accepts the risk.** **Data at risk: the M-GRP and skip marks of one channel, and a whole channel if the list is scrolled.** Back up first, receive only. 1. Give exactly one memory the M-GRP mark. Put band A on that channel in memory mode, and turn the MEMORY LIST setting on. 2. Make band B the main band, select the M-GRP memories and hold mic DWN to start a downward scan. 3. Make band A the main band and turn DIAL one click, which opens the recall list on the current channel. **Do not scroll further:** the edit record is filled when the list opens (`fff9e6f1`), so another row could be overwritten with this channel (**I**). 4. Long-press V/M, and long-press again at "OVER WRITE?". *Right:* the radio freezes, and the power key does nothing. *Wrong:* the scan stops, or the radio switches off. *Undo:* remove the supply for some seconds, start again (band B should come up in VFO mode), then restore the backup or set the mark again.

## 11. Proposed edits elsewhere

**`docs/open-questions.md`, §23**

- Old: "With no eligible channel it would never end, and the firmware does not refresh a watchdog (`notes/open_OE.md`)."
- New: "With no eligible channel it would never end, and the firmware does not refresh a watchdog (`notes/open_OE.md`). A scan cannot start with an empty list, and the reload at start-up stops one, so the radio should not hang again after the supply was removed (**C**, `notes/open_H2.md`)."
- Old: "- **Approach:** try it on a radio with the memories backed up: one M-GRP channel, a downward M-GRP scan on band B, and the overwrite from the recall list on band A. Recovery may need the supply to be removed."
- New: "- **Approach:** the steps are in `notes/open_H2.md` §10. The test is not recommended: recovery needs the supply to be removed."

**`docs/open-questions.md`, §28**

- Old: "Read from the code (**C**); the effect on a real radio is **I**."
- New: "Read from the code (**C**) and checked a second time (`notes/open_H2.md`, with test steps); the effect on a real radio is **I**."
- Old: "and SUB ignores the result of `fclose` (`notes/open_OM.md`)."
- New: "and SUB ignores the result of `fclose` (`notes/open_OM.md`). The data was already synced after each write, so the file is normally complete."
- Add after it: "- **Card removed while \"Saving...\" is shown:** if this happens between two writes, the loop at `MAIN fffb3ecb` may never end, and only removing the supply helps (`notes/open_H2.md`). Do not test this."
- Old: "- **Oldest backup lost first:** with ten backups on the card, the oldest file is truncated before the new one is written, so it is lost even if the new backup fails (`notes/open_OM.md`)."
- New: "- **Oldest backup lost first:** with ten backups of the same type (ALL, MEM or SYS) on the card, the oldest of that type is deleted when the new file is opened, so it is lost if the card is pulled or the power fails after that (`notes/open_OM.md`, `notes/open_H2.md`)."
- Old: "- **8.33 kHz steps:** stepping down in `vfo_step_freq` `MAIN fff873ae` overwrites the code rounded to the grid (`notes/open_QG.md`)."
- New: "- **8.33 kHz steps:** stepping down in `vfo_step_freq` `MAIN fff873ae` overwrites the code rounded to the grid. `vfo_align_to_step` `MAIN fff875bc` repairs this for the VFO, except that a fast turn can land one channel too low (120.0333 down by 2 gives 120.0083). The band scope skips the repair, so its sweep is up to 5 kHz off (`notes/open_H2.md`)."
- Old: "- **Dual receive:** `dual_rx_hold_key_filter` `MAIN fff9e4ac` always raises band A's event, and `dual_rx_check_home` `MAIN fffa1cea` writes the flags of `0x30504` into `0x30503` (`notes/open_QC.md`)."
- New: "- **Dual receive:** `dual_rx_hold_key_filter` `MAIN fff9e4ac` always raises band A's event, so mic UP/DWN does not end a hold on band B. `dual_rx_check_home` `MAIN fffa1cea` writes the flags of `0x30504` into `0x30503`, so each look at Home cancels the 1 MHz and 10-channel steps (`notes/open_QC.md`, `notes/open_H2.md`)."
- Old: "reads the start index of the other band (`notes/open_QC.md`)."
- New: "reads the start index of the other band when band B is the main band, so the bars are blank or misplaced until the next sweep (`notes/open_QC.md`, `notes/open_H2.md`)."

**`docs/writeup/07-sd-and-backup.md`**

- Old: "With ten backups on the card, the oldest is truncated before the new one is written."
- New: "With ten backups of the same type on the card, the oldest of that type is deleted when the new file is opened."

**`docs/notes/open_QG.md`**, line 64

- Old: "Stepping down in 8.33 kHz steps may therefore give codes that are not on the grid. Check on a radio: AIR band, 8.33 kHz step, turn the dial down."
- New: "`vfo_align_to_step` fff875bc then puts the VFO back on the grid, so only fast turns and the band scope are affected ([open_H2](open_H2.md) §5)."

**`annotations/main/main_vMB.tsv`**, row `fff8038e`

- Old: "On the down path fff875a0-fff875b2 then overwrites the rounded code with the plain difference"
- New: "On the down path fff875a0-fff875b2 then overwrites the rounded code with the plain difference; vfo_align_to_step fff875bc rounds it again, except on a band that runs the scope sweep"
