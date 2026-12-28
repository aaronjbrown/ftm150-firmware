# Open items, job QE: `I` rows of MAIN range E and main_settings

*Source: docs/open-questions.md §19. Inputs: `work/bundle/main` and `work/bundle/sub` (disassembly first, decompiler second) and the big-endian ROM images. All addresses are MAIN unless marked SUB.*

## Counts

| Table | `I` rows at start | Promoted to C | Left at I | Renamed (included in the first two) |
|---|---|---|---|---|
| `annotations/main/main_rE.tsv`, func | 83 | 82 | 1 | 11 |
| `annotations/main/main_rE.tsv`, global | 12 | 12 | 0 | 0 |
| `annotations/main/main_settings.tsv`, func | 32 | 32 | 0 | 5 |
| **Total** | **127** | **126** | **1** | **16** |

`C` here covers what the function does: its conditions, the state it writes and its callers. Where a comment also gives a meaning that is only reasoned, the comment says so. Three `#dup-resolved` lines in `main_settings.tsv` (fff90069, fff90555, fff96713) are inactive and were left alone.

## 1. Renames

**Verdict:** resolved (C), except `bt_evt6_set_vox_latch`, whose purpose stays I.

| Address | Old | New | Evidence |
|---|---|---|---|
| fffaf10e | `vg_announce_flagged` | `vg_announce_no_band` | sets 0x393CD.0; the test at fffaf147 then skips the "A"/"B" band word |
| fffaf566 | `vg_add_word_21_45` | `vg_add_empty_mgroup_words` | reached only when 0x30503.6 is set, which `mem_band_step` does at fffa3099 when M-GRP has no channel |
| fffb00a3 | `bt_on_disconnect_evt` | `bt_on_connect_fail` | called only by `bt_connect_wait` and `bt_connect_hold`; shows "Not Conncted" [sic], fff85264+0x39 |
| fffb0104 | `bt_pairing_start` | `bt_search_start` | request bit3 becomes AT+SCAN=1 in SUB `bt_scan_start_req`; the menu line is "Searching", fff85264+0x13 |
| fffb02bc | `bt_reconnect_flag` | `bt_evt6_set_vox_latch` | sets 0x3956E.0, which dial, mic-key and PTT handlers clear; it reconnects nothing |
| fffb02e5 | `bt_st4_pairing` | `bt_st4_search` | SUB status 4 is returned while its scan state is 0x10 (SUB ffe6e86e) |
| fffb03c9 | `bt_pairing_more` | `bt_search_more` | entered after the first device-found event (bit3) |
| fffb0497 | `bt_pairing_timeout` | `bt_search_timeout` | shows "No Device", fff85264+0x26 |
| fffb04c5 | `bt_pairing_end_wait` | `bt_search_end_wait` | waits for status != 4 |
| fffb04f2 | `bt_pairing_cancel` | `bt_search_cancel` | runs when request bit3 is withdrawn |
| fffb050d | `bt_pairing_cancel_wait` | `bt_search_cancel_wait` | waits for status != 4 |
| fff90529 | `boot_key_toggle_fb_bit6` | `boot_key_toggle_menu_style` | 0x3984D.6 selects the category screen at fffb0b6e and keeps the list inside a category at fffb1728 |
| fff9073a | `pwr_release_hold` | `pwr_pulse_pc0_low` | runs only when input PC0 already reads 0; drives PC0 low briefly, then makes it an input again |
| fff9c1c8 | `adj_change_value` | `adj_store_measurement` | the stored bytes come from `adc1_read(8)`, the squelch noise readers and `adc0_read`; nothing is stepped |
| fff9ebd5 | `pmg_register_current` | `memw_or_pmg_register` | adds to the PMG list only when 0x397C0.5 is set; otherwise it opens the memory write list, or the WX list |
| fffb1728 | `softkey_edit_list` | `menu_item_list_step` | moves the selection in the item list or the soft-key list; it edits no slot |

`annotations/main/functions.tsv` also holds the old names. It is generated and will follow at the next rebuild.

## 2. The soft-timer tick rates are half of what the names say

**Verdict:** resolved, C. This changes every duration derived from `*_40hz` and `tick_8hz`.

**Evidence.** `isr_tpu1_tgi1a` runs at 80 Hz. In `tick_soft_timers`, fff919d2–fff919ea toggles 0x39796.1 and returns when it is 0, which leaves 40 Hz. fff919ec–fff91a04 then toggles 0x39796.2: when it is 0 the code sets 0x3979D.5 (fff91a05), otherwise 0x3979D.4 (fff91a0a). Each flag is therefore set at **20 Hz**. `ui_event_tick` runs `timers_tick_40hz` on bit 5 and `pwrkey_poll` on bit 4, and calls `tick_8hz` on every fifth bit 4 (fff91a96–fff91aa4), so `tick_8hz` runs at **4 Hz**. 0x39513 is decremented next to bit 4 (fff91a0e), also at 20 Hz.

| Timer | Loaded with | Time |
|---|---|---|
| Power-key hold 0x3950C | 0xD8 up to 0x100, 40 polls | 2 s |
| Bluetooth search 0x3956C | 0x78 | 30 s |
| Bluetooth list clear, idle / connected | 0x14 / 100 | 5 s / 25 s |
| Disconnect wait | 0x28 | 10 s |
| Bluetooth message | 8 | 2 s |
| Reboot popup 0x39513 | 0x3C | 3 s |

**What is still unknown:** the times have not been checked on a radio. Holding the power key for 2 s is an easy test.

## 3. Voice memory and voice guide

**Verdict:** resolved, C for the control flow; the meaning of some speech words is I.

**Evidence.** The menu strings at fff82c2f+19n name items 51 "FVS REC", 53 "FVS PLAY", 54 "FVS STOP", 55 "FVS CLEAR" and 56 "VOICE GUIDE". Their handlers in fff85ddc[] are thin calls to `fvs_rec_start`, `fvs_play_start`, `fvs_stop`, `fvs_clear` and `vg_announce_key`. The same functions hang on keys 0x3D, 0x3B, 0x3E, 0x3F and 0xE5.

Speech words 0x28 upward are the letters in alphabetical order (C): PMG mode sends 0x37 0x34 0x2E ("P M G"), WX mode sends 0x3E 0x3F ("W X"), and the bands are 0x28 ("A") and 0x29 ("B"). Digit words are 0–8 for "1"–"9" and 9 for "0".

Corrected comments:

- `vg_add_scan_words` tests 0x39834 bit 2 (mask 0x04), not bit 4.
- `vg_speak_dtmf_digit` sends letters A–F for values 10 and up, so the DTMF `*` and `#` are spoken with the "E" and "F" words.
- `vg_add_memory_ch` spells "P" for PMS channels and "P M G" for PMG channels.
- `vg_announce_no_band` calls `vg_build_announcement` directly, not `vg_announce`.

**What is still unknown:** words 0x1B, 0x21, 0x26/0x27, 0x45–0x48 and 0x4C are known only from their context. Listening to the unit, or its word list, would settle them.

## 4. Bluetooth task: state 4 is a device search

**Verdict:** resolved, C. One row stays I (`bt_evt6_set_vox_latch`).

**Evidence.** `link_send_frame` puts 0x3956F in frame byte 0xC2. SUB `link_handle_frame` maps 1 to `bt_connect_req`, 4 to `bt_restore_req` (AT+RESTORE) and 8 to `bt_scan_start_req` (AT+SCAN=1). SUB `bt_get_link_status` (ffe6e86e) returns 0 off, 1 not connected, 2 connecting, 3 connected, 4 searching; link state 0 means connected because `bt_hfp_event_text(1)` sets it.

Corrected comments: `bt_on_event_dev`, `bt_connected`, `bt_disconnected` and `bt_search_timeout` now name the popup or line they show. `bt_dev_list_insert` keeps the old name of a duplicate only when 0x397BF.3 is 0.

**What is still unknown:** no SUB V01.02 code writes event 0x40, and `link_parse_sub_frame` (fffb0706) stores an event byte only if one of its low five bits is set. Event bit 6 therefore looks unreachable. I searched direct references to the reply byte in the SUB listing; a computed store could have been missed. A link capture or another SUB version would settle it.

## 5. Set mode

**Verdict:** resolved, C.

Corrected comments:

- `menu_enter_setmode` and `menu_enter_softkey_mode` special-case **repeater reverse** (item 0x17) and a **running scan** (item 0x27), not "memory/scan".
- `menu_open_item` takes the item at vreg 0x3017F, and its special item 0x24 is PR FREQUENCY, not MIC PROGRAM KEY.
- `menu_on_dial_alt` handles dial A. Its last branch is for layout 0x12, a device or backup list with its action list open, not for tone search.
- `menu_on_dial_entry` sits at fff85b5c = fff85b4c[4].
- `menu_key_up` and `menu_key_down` divert while the TONE SQL FREQ item is open (0x3979F.0), not only while a search runs.
- In `menu_on_key` the 0x1A test of the DTMF editor (fffb097a) is dead code: 0x1A already went to `menu_key_back` at fffb0893.

## 6. Power, boot keys, memory list and adjustment mode

**Verdict:** resolved, C for behaviour.

- **Boot keys.** `boot_scan_poweron_keys` sets three flags and clears those that do not match the held key over 12 frames: 0x24 allows code entry, 0x0C toggles single-band mode (0x39843.6), 5 toggles the menu style (0x3984D.6). Which physical keys send 0x24, 0x0C and 5 was not traced.
- **`key_check_reset_code`** returns a value in R1 (0x1 = consumed). It loads R1 at fff95292, and `mic_front_key_dispatch` compares R1 with 1 at fff92d3f. The prototype is now `uchar key_check_reset_code(uchar sel)`. It has two parts: the 7-key code works only in the lockout state (0x397CC.5), and the four 6-key codes need power-on key 0x24 and key lock on.
- **`memlist_key_dispatch`**: 0x73 is recall, 0x74 write, 0x75 copy, 0x76 delete. The old comment gave 0x73 as write.
- **`pwrkey_poll`**: the short press toggles the key lock (popups fffa79c0 / fffa79d4).
- **`softkey_delete_slot`** asks with dialog text 0x20, "MOVE to SETUP MENU".
- **`ui_show_reboot`** shows popup 4, "Completed".

**What is still unknown:** why `pwr_pulse_pc0_low` drives the supply-sense pin (a schematic would show it), and what 0x397A4.0 enables after the second 6-key code.

## Proposed edits

### Rows and spec lines in other tables

Format: `file | address or name | column | old | new`. "comment" edits replace only the quoted part.

- `annotations/main/main_rB.tsv | fff92168 | name | timers_tick_40hz | timers_tick_20hz`
- `annotations/main/main_rB.tsv | fff92168 | comment | timers_countdown_40hz | timers_countdown_20hz`
- `annotations/main/main_rB.tsv | fff9216f | name | timers_countdown_40hz | timers_countdown_20hz`
- `annotations/main/main_rB.tsv | fff9295b | name | tick_8hz | tick_4hz`
- `annotations/main/main_rB.tsv | fff91a59 | comment | timers_tick_40hz | timers_tick_20hz`
- `annotations/main/main_rB.tsv | fff91a59 | comment | every 5th -> tick_8hz | every 5th -> tick_4hz`
- `annotations/main/main_core.tsv | fff918d7 | comment | sets 0x3979a.5 / 0x3979d.4/.5 every other tick | sets 0x3979a.5 every tick and 0x3979d.5 / 0x3979d.4 alternately, each at 20 Hz`
- `annotations/main/main_core.tsv | fff96713 | confidence | I | C` (fff96713 selects by 0x39836.0 aux, 0x30503.7 Home, 0x39833.3 WX, then mode 0/2/else)
- `annotations/main/main_rE.tsv | 3956b | comment | (1 disconnected, 2 connecting, 3 connected, 4 pairing; I) | (0 off, 1 not connected, 2 connecting, 3 connected, 4 searching; SUB bt_get_link_status ffe6e86e)`
- `annotations/main/main_rE.tsv | 39571 | comment | (bit1 device, bit2 disconnect, bit4 list cleared, bit6) | (bit1 connected, bit2 disconnected or connect failed, bit3 device found, bit4 list cleared, bit5 paired-list entry, bit6 no known sender)`
- `annotations/main/main_rC.tsv | fff9eb75 | comment | pmg_register_current | memw_or_pmg_register`
- `annotations/main/main_rC.tsv | fff9eb99 | comment | pmg_register_current | memw_or_pmg_register`
- `annotations/main/main_rD.tsv | fffa5d22 | comment | adj_change_value | adj_store_measurement`
- `annotations/main/main_ui_flags.tsv | 397b1 | comment | pmg_register_current | memw_or_pmg_register`
- `annotations/main/main_ui_flags.tsv | 397bf | comment | bit3 Bluetooth pairing device pending (bt_*) | bit3 Bluetooth record came from a search, so bt_dev_list_insert takes the new name`
- `annotations/main/main_vMA.tsv | 38186 | comment | (bt_st4_pairing, bt_pairing_more) | (bt_st4_search, bt_search_more)`
- `annotations/main/main_vMA.tsv | 381a2 | comment | bt_pairing_start | bt_search_start`
- `annotations/main/main_vMC.tsv | fff83c95 | comment | softkey_edit_list | menu_item_list_step`
- `annotations/main/main_state_flags.tsv | 3984d | comment | bit6 boot key toggle | bit6 set mode opens on the category screen (power-on key 5 toggles)`
- `annotations/main/main_types.spec | MAINB_BT_CONNECTED | comment | set by bt_connected / pairing | set by bt_connected / bt_st4_search`
- `annotations/main/main_types.spec | MISC_BOOT_KEY_40 | whole line | 0x40 I  toggled by power-on key combo boot_key_toggle_fb_bit6 | 0x40 C  set mode opens on the category screen; toggled by boot_key_toggle_menu_style`
- `annotations/main/main_types.spec | UIM_ADJ_ALT | comment | adj_change_value | adj_store_measurement`
- `annotations/main/main_types.spec | MDF_BT_DISCONNECT | whole line | 0x02 I  Bluetooth disconnect event (bt_on_disconnect_evt sets, bt_msg_wait clears) | 0x02 C  "Not Connected" line (bt_on_connect_fail sets, bt_msg_wait clears)`
- `annotations/main/main_types.spec | MDF_BT_PAIR_TIMEOUT | whole line | 0x04 I  Bluetooth pairing timed out (bt_pairing_timeout) | 0x04 C  "No Device" line: Bluetooth search timed out (bt_search_timeout)`
- `annotations/main/main_types.spec | TXM_BT_40 | whole line | 0x40 ?  Bluetooth state (bt_st0_wait), sent to SUB | 0x40 C  link_send_frame asks SUB for the paired list (bt_st0_wait sets, bt_st0_wait2 clears)`
- `annotations/main/main_types.spec | TXM_BT_80 | whole line | 0x80 ?  Bluetooth state (bt_st0_wait) | 0x80 I  Bluetooth module present; menu_chg_bluetooth and menu_disp_bluetooth refuse or grey the item when clear`
- `annotations/sub/sub_rS2.tsv | ffe6e86e | comment | 3 idle, 2 connecting, 4 searching ([0xE1FB]==0x10), 1 other | 3 connected (link state 0), 2 connecting, 4 searching ([0xE1FB]==0x10), 1 not connected`

If the timer functions are renamed, `git grep -n '40hz\|tick_8hz' -- annotations docs` lists the comments that mention them (`main_band_evt.tsv`, `main_timers_popup.tsv`, `main_types.spec`, `main_vMA.tsv`).

### Documents

Format: `file | old | new`, quoted part only.

- `docs/notes/main_rB.md | UI event tick (40 Hz / 8 Hz) | UI event tick (20 Hz / 4 Hz)`
- `docs/notes/main_types.md | Mostly 40 Hz / soft-timer countdowns | Mostly 20 Hz / soft-timer countdowns`
- `docs/notes/main_types.md | 1/2 BT disconnect / pairing timeout | 1/2 BT "Not Connected" / "No Device" line`
- `docs/notes/main_types.md | 3 BT pairing device | 3 BT record came from a search`
- `docs/notes/main_rE.md | 4 pairing) | 4 device search)`
- ``docs/notes/main_rE.md | `bt_st4_pairing` | `bt_st4_search` ``
- ``docs/notes/main_rC.md | `pmg_register_current` | `memw_or_pmg_register` ``
- ``docs/notes/main_rC.md | `adj_change_value` | `adj_store_measurement` ``
- ``docs/notes/settings_writeback.md | boot_key_toggle_fb_bit6 fff90529 | boot_key_toggle_menu_style fff90529``
- ``docs/notes/settings_writeback.md | `softkey_edit_list` fffb1728 | `menu_item_list_step` fffb1728``
- ``docs/notes/settings_writeback.md | `pmg_register_current` fff9ebd5 | `memw_or_pmg_register` fff9ebd5``
- ``docs/notes/settings_writeback.md | `adj_change_value` fff9c1c8 | `adj_store_measurement` fff9c1c8``
- `docs/writeup/02-main-platform.md | Bluetooth via SUB: boot, off, idle, connected, pairing | Bluetooth via SUB: boot, off, idle, connected, device search`
- ``docs/writeup/03-main-subsystems.md | boot, off, idle, connected, pairing (`bt_st3_connected` MAIN fffb0154, `bt_st4_pairing` MAIN fffb02e5) | boot, off, idle, connected, device search (`bt_st3_connected` MAIN fffb0154, `bt_st4_search` MAIN fffb02e5)``

### docs/open-questions.md

§7, replace the **Known** item with:

> - **Known:** the scan keeps one of three flags by the key held at power-on (**C**): key code `0x24` allows a 6-key code entry (`key_check_reset_code` `MAIN fff94eb5`), `0x0C` toggles single-band mode (`MAIN 0x39843` bit 6), and `5` toggles whether set mode opens on the category screen (`MAIN 0x3984D` bit 6). Which physical keys send these codes is not known. `pccmd_probe_at_boot` `MAIN fff90555` may force region `0x30` on a `'0'` reply (**I**). See `notes/settings_writeback.md` §7 and `notes/open_QE.md`.

In the **Addresses** item of §7, `boot_key_toggle_fb_bit6` becomes `boot_key_toggle_menu_style`.

§19, add after the **Known** item:

> - **Done:** the `I` rows of MAIN range E and the `I` function rows of `annotations/main/main_settings.tsv` (`notes/open_QE.md`). One of them is still `I`: `bt_evt6_set_vox_latch` `MAIN fffb02bc`.

## New open items

- **0x30503.6** means "M-GRP selected but empty" (set at fffa3099, also by PC command F6 on band B). `work_ui_flags_t` in `main_types.spec` has no member for it. Proposed: `WK_MGRP_EMPTY 0x40 C`.
- **0x393CD.0 and .1** have more uses than `ui_misc_flags_t` lists: bit 0 also means "no band word" (`vg_announce_no_band`), "keep current" in `memlist_find_used` and the store direction in adjustment mode; bit 1 also selects the PMS pair wording (fffaf445).
- **`ptt_commit_pending_channel`** (fff96186) ends a tone search: it clears 0x397B5.6/.7 and commits the channel. The PTT name covers one caller only. `TSR_ACTIVE` / `TSR_PENDING` are the band B and band A search flags.
- **`vg_add_pms_index`** (fffaf445) sends (index-999)>>1 as a word with no range check, so PMS pairs from 11 up would speak a word that is not a digit. Not checked on a radio.
- **`sub_band_set_off` / `sub_band_set_on`** (main_rC, formerly `ui_menu13_mode_on` / `_off`) are SUB BAND OFF and ON (item 13, fffb24d2). The old names were the wrong way round.
