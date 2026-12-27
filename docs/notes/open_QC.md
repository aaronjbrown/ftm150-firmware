# Open items, job QC: `I` rows of MAIN range C

*Source: docs/open-questions.md §19. Inputs: `work/bundle/main` (disassembly first, decompiler second) and the big-endian MAIN ROM image. All addresses are MAIN.*

## Counts

| Table | `I` rows at start | Promoted to C | Left at I | Renamed (included in the promoted rows) |
|---|---|---|---|---|
| `annotations/main/main_rC.tsv` | 53 (45 func, 8 global) | 53 | 0 | 14 |

`C` covers what the code does: conditions, state written, callers. Where a comment also gives a purpose that is only reasoned (leftover touch-panel code, unused key codes), the comment says so.

## 1. Renames

**Verdict:** resolved (C).

| Address | Old | New | Evidence |
|---|---|---|---|
| fff9de8c | `ui_menu13_mode_on` | `sub_band_set_off` | sets 0x3984B.3; `menu_scr_sub_band` fffb90fd shows value 0 = "OFF" (fff84f46) when the bit is set |
| fff9deda | `ui_menu13_mode_off` | `sub_band_set_on` | clears 0x3984B.3; the same screen then shows "ON" |
| fff9e448 | `key_scan_hold_filter` | `dual_rx_hold_key_filter` | called only with WK_HOLD (0x30504/14.0) set, which only dual receive sets (fff9b256, fff9b7b7) |
| fff9eb41 | `pmg_exit_inline_recall` | `pmg_exit_pms_range` | clears the bit pair set by `pms_load_limits_from_mem` fff888bc; nothing in it depends on inline entries |
| fffa1bb7 | `evt_signal_a` | `evt_dual_rx_check_a` | 0x393FC.3 is raised when the DUAL RX INTERVAL timer 0x30584 reaches 0 with flags2.7 on (fff8beff, fff8c965), not by a signal |
| fffa1bde | `evt_signal_b` | `evt_dual_rx_check_b` | twin, 0x393FC.2 (fff8c54e, fff8cf50) |
| fffa1c05 | `scan_pause_on_signal` | `dual_rx_check_home` | needs flags2.7, sets WK_HOME_REC and retunes to the Home record; tests neither a signal nor a scan |
| fffa1d05 | `scan_resume_a` | `dual_rx_resume_a` | needs WK_HOME_REC, reloads the interval timer and returns to the working channel |
| fffa1d47 | `scan_resume_b` | `dual_rx_resume_b` | twin, 0x393FC.6 |
| fffa1d89 | `scan_evt_end_a` | `evt_dual_rx_home_busy_a` | 0x393FC.5 is raised when the Home channel is busy (fff8cc64); sets the hold; no scan ends |
| fffa1dfd | `scan_evt_end_b` | `evt_dual_rx_home_busy_b` | twin, 0x393FC.4 (fff8d23c) |
| fffa1e6b | `scan_end_return_home` | `dual_rx_end_home_cur` | only caller `dual_rx_stop` fff8e1f7 |
| fffa1e80 | `scan_end_home_a` | `dual_rx_end_home_a` | clears DUAL RECEIVE 0x39834.7 and calls `home_select` |
| fffa1e98 | `scan_end_home_b` | `dual_rx_end_home_b` | twin, 0x39844.7 |

## 2. The "scan" events are dual receive

**Verdict:** resolved (C). Bits 7 to 2 of 0x393FC do not belong to scanning.

**Evidence.** Bit 7 of 0x39834/44 is set and cleared by `dual_rx_start` fff8e206 and `dual_rx_stop` fff8e1a1, called from item 40 DUAL RECEIVE MODE (`menu_dual_rx_mode_change` fffb3bf1). The cycle is: the interval timer 0x30584/94 (table fff807f1, 0.5 to 10 s) runs out, `dual_rx_check_home` switches to the Home record, a busy Home channel sets the hold and a 5 s timer (0x30586/96), and `dual_rx_resume_a/b` returns to the working channel. The scan bit is bit 2 of the same byte. The scope saves and restores bit 7, so it also restarts dual receive and not a scan.

**What is still unknown:** 0x39834/44.1 (BAND_FLAG2_DW_HOME) has no setter in the bundle and its ROM defaults are 0, so the path that ends dual receive on Home from `evt_dual_rx_home_busy_a/b` would need the bit to come from the EEPROM or a restored backup.

## 3. SUB BAND polarity

**Verdict:** resolved (C). 0x3984B.3 set means SUB BAND OFF.

**Evidence.** `menu_scr_sub_band` fffb90d6 picks value 0 when the bit is set and 1 when clear, and the labels at fff84f46 are "OFF" and "ON". It also greys out the SUBBAND MUTE row when the bit is set (fffb90fd-fffb9111). The old names `ui_menu13_mode_on/off` were the wrong way round.

## 4. Scope and PMG

**Verdict:** resolved (C) for the reachable paths.

**Evidence.** The non-main receiver does the sweep, so the cursor and event functions act on it. `scope_cursor_step` changes the main record only temporarily and restores it. 0x3984D.2 is the PMG AUTO MODE bit: `scope_key_long` toggles it at fff9d374 and shows popup 0x53 "AUTO MODE" when set and 0x54 "MANUAL MODE" when clear.

**What is still unknown:** no producer was found for key codes 0x82-0x87, 0x8C and 0xF3, and 0x39A9A (`g_scope_pick_x`) has no writer. These paths also use centre 0x1E where the rest uses 0x3C, so they look like code left from a touch-panel model (I).

## 5. Firmware bugs seen

- `dual_rx_hold_key_filter` always raises band A's resume event (fff9e4ac), so up/down does not end the hold on band B.
- `dual_rx_check_home` writes the 0x30504 copy with bit 7 set into 0x30503 (fffa1cea), which overwrites the other bits of that byte.
- `pmg_levels_restore` reads the start index from 0x3059E at fff9f366 and fff9f37c when band B is selected; `pmg_levels_save` uses 0x3058E. The level bars land in the wrong place when the two differ.

All three come from reading the code; none was tried on a radio.

## 6. Corrections to C rows

- fffa18f6 `evt_band_dispatch`: the comment called bits 7 to 2 scan and signal events; they are dual receive.
- fffa1efc `band_a_reload`: the comment now says that the scope is restarted with `scope_start_mem` after the sweep bit is cleared.

## 7. New open questions

- What sets 0x393FD.7 (`dial_evt_393fd_handler`)? No setter found.
- `memlist_action_cursor_step` fffa07de tests the disabled flag at 0x9A + row - scroll, while the display writes it at 0x9A + action - scroll. This may be off by the scroll offset; not checked further.
- Which front-panel key or soft key gives codes 0x30, 0x4A, 0x31 and 0x1F in the scope view?
- `scan_load_resume_a/b` (fff8e24b, fff8e261, main_rA) load the DUAL RX INTERVAL timer, so `dual_rx_load_interval_a/b` would fit better. Not listed as an exact edit because the names are also used in main_vMB and two notes files.

## Proposed edits

Exact text, in files this job does not own. The enum renames in `main_types.spec` need a rebuild, and `functions.tsv` follows from it.

### `annotations/main/main_types.spec`

- Old: ``WK_HOLD           0x01 I  dual-watch/scan hold (scan_evt_end_*, txrx_ptt_home_transition)``
  - New: ``WK_HOLD           0x01 C  dual receive held on the Home channel (evt_dual_rx_home_busy_*, txrx_ptt_home_transition); not set by a scan``
- Old: ``BAND_FLAG2_DW_HOME      0x02 I  dual watch with the Home channel: PTT jumps to Home (txrx_ptt_home_transition)``
  - New: ``BAND_FLAG2_DW_HOME      0x02 I  tested by evt_dual_rx_home_busy_* (set: end dual receive and stay on Home) and txrx_ptt_home_transition; no setter found, ROM default 0``
- Old: ``BAND_FLAG2_SAVED_RECALL 0x10 I  copy``
  - New: ``BAND_FLAG2_SAVED_RECALL 0x10 C  copy``
- Old: ``BAND_FLAG4_MEM_RECALL   0x10 C  current record is a memory recall saved to EE 0x80``
  - New: ``BAND_FLAG4_MEM_RECALL   0x10 C  memory channel tuned like a VFO between PMS limits; set together with PMS_LIMITS by pms_load_limits_from_mem fff888bc``
- Old: ``SCOPE_SAVED_DUAL_RX     0x40 I``
  - New: ``SCOPE_SAVED_DUAL_RX     0x40 C``
- Old: ``BTD_SUB_BAND            0x08 C  SUB BAND on/off (ui_menu13_mode_on/off); polarity I``
  - New: ``BTD_SUB_BAND            0x08 C  SUB BAND, 1 = OFF, 0 = ON (sub_band_set_off/on; menu_scr_sub_band fffb90fd)``
- Old: ``MISC_PMG_ACTIVE         0x02 I``
  - New: ``MISC_PMG_ACTIVE         0x02 C``
- Old: ``MISC_SCOPE_KEY_4        0x04 ?  scope_key_long``
  - New: ``MISC_PMG_AUTO           0x04 C  PMG: 1 = AUTO MODE, 0 = MANUAL MODE (popups 0x53/0x54, scope_key_long fff9d3a6; tested by evt_pmg_select_a/b)``
- Old: ``BEV_SIGNAL_B            0x04 C  signal event band B (evt_signal_b)``
  - New: ``BEV_DUAL_RX_CHECK_B     0x04 C  dual receive: look at Home, band B (evt_dual_rx_check_b)``
- Old: ``BEV_SIGNAL_A            0x08 C  signal event band A (evt_signal_a)``
  - New: ``BEV_DUAL_RX_CHECK_A     0x08 C  dual receive: look at Home, band A (evt_dual_rx_check_a)``
- Old: ``BEV_SCAN_END_B          0x10 C  scan stop band B (scan_evt_end_b)``
  - New: ``BEV_HOME_BUSY_B         0x10 C  dual receive: Home busy, band B (evt_dual_rx_home_busy_b)``
- Old: ``BEV_SCAN_END_A          0x20 C  scan stop band A (scan_evt_end_a)``
  - New: ``BEV_HOME_BUSY_A         0x20 C  dual receive: Home busy, band A (evt_dual_rx_home_busy_a)``
- Old: ``BEV_SCAN_RESUME_B       0x40 C  scan resume band B (scan_resume_b)``
  - New: ``BEV_DUAL_RX_RESUME_B    0x40 C  dual receive: back to the working channel, band B (dual_rx_resume_b)``
- Old: ``BEV_SCAN_RESUME_A       0x80 C  scan resume band A (scan_resume_a)``
  - New: ``BEV_DUAL_RX_RESUME_A    0x80 C  dual receive: back to the working channel, band A (dual_rx_resume_a)``

### `annotations/main/main_band_evt.tsv`

- Old: ``expiry resumes the scan (BEV_SCAN_RESUME)`` (2 lines)
  - New: ``expiry returns to the working channel (BEV_DUAL_RX_RESUME)``

### `annotations/main/main_rA.tsv`

- Old: ``clears it and calls scan_end_return_home``
  - New: ``clears it and calls dual_rx_end_home_cur``

### `annotations/main/main_state_flags.tsv`

- Old: ``set/clr ui_menu13_mode_on/off fff9deac/ee6``
  - New: ``1 = OFF: set/clr by sub_band_set_off/on fff9deac/ee6``

### `annotations/main/main_rE.tsv`

- Old: ``sub-item 0 on/off (fff9de8c/fff9deda, 0x3984B/0x3984C.3)``
  - New: ``sub-item 0: OFF sub_band_set_off fff9de8c, ON sub_band_set_on fff9deda (0x3984B/0x3984C.3, 1 = OFF)``

### `docs/notes/open_QE.md`

- Old: ``- **`ui_menu13_mode_on` / `_off`** (main_rC) are SUB BAND on and off (item 13, fffb24d2).``
  - New: ``- **`sub_band_set_off` / `sub_band_set_on`** (main_rC, formerly `ui_menu13_mode_on` / `_off`) are SUB BAND OFF and ON (item 13, fffb24d2). The old names were the wrong way round.``

### `docs/notes/main_rC.md`

- Old: ```scan_pause_on_signal`, `scan_resume_*`,``
  - New: ```dual_rx_check_home`, `dual_rx_resume_*`,``
- Old: ``.7/.6 scan resume, .5/.4 scan end, .3/.2 signal, .1/.0 dial``
  - New: ``.7/.6 dual receive back to the working channel, .5/.4 Home busy, .3/.2 look at Home, .1/.0 dial``
- Old: ``- 0x3984B.3 (menu item 13, fff9de8c/fff9deda) is unclear. The functions are named `ui_menu13_mode_on/off`.``
  - New: ``- Resolved: 0x3984B.3 (menu item 13) is SUB BAND, 1 = OFF (`sub_band_set_off` / `sub_band_set_on`, see open_QC.md).``

### `docs/notes/main_types.md`

- Old: ``the scan / dual-watch hold (I)``
  - New: ``dual receive held on the Home channel (C)``
- Old: ``3 SUB BAND (C; polarity I)``
  - New: ``3 SUB BAND (C; 1 = OFF)``
- Old: ``6 SETUP opens at the category screen (C), 2 ? |``
  - New: ``6 SETUP opens at the category screen (C), 2 PMG AUTO MODE (C) |``
- Old: ``scan resume A, B; scan end A, B; signal A, B; dial A, B``
  - New: ``dual receive resume A, B; Home busy A, B; look at Home A, B; dial A, B``
