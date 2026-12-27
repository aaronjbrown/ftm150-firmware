# Open items OF: power-on key combinations (question 7) and cross-band repeat (question 11)

*Source: static reading of MAIN V01.03 and SUB V01.02 (`work/bundle/main`, `work/bundle/sub`, MAIN ROM tables). Nothing was tested on a radio. Bits are numbered from 0 = LSB. C = shown by code or data, I = reasoned.*

Yaesu documents used for comparison: Operating Manual (<https://www.rigpix.com/yaesu/ftm150re_manual.pdf>, printed pages 2, 7, 18, 20, 60 and 64), and, from the FTM-150R product page <https://www.yaesu.com/product-detail.aspx?Model=FTM-150R&CatName=Mobile>, the later Operating Manual `FTM-150R_E_OM_ENG_EH086M201_2504A-GS.pdf` and the Advance Manual `FTM-150R_E_AM_ENG_2411-A.pdf`.

## Question 7: the power-on key combinations

**Verdict: resolved.** The three combinations, the bits they set and what those bits change are **C**. The printed key names are **I**, but strong: five keys match the manual by both their short-press and long-press handlers or by their single function.

| Held at power-on | Raw test value | Flag kept | Effect |
|---|---|---|---|
| F + V/M | `0x24` | `0x397CC` bit 3 (`0x08`) | arms the hidden number codes for this power cycle (adjust mode, destination select) |
| F + PMG | `0x0C` | `0x397A9` bit 6 (`0x40`) | toggles cross-band repeat (question 11) |
| F + BAND | `0x05` | `0x397AF` bit 2 (`0x04`) | toggles where the SETUP menu opens: category screen or last-used category |

### Evidence: raw bits to keys

The scan does not use MAIN key codes. It reads three raw reply bytes: +5 (`0x3715D`), +6 (`0x3715E`, any bit other than bit 0 makes the value `0xFF`) and +7 bit 6 (OR-ed in as `0x40`) (**C**, `MAIN fff903c0`–`fff903d6`). SUB builds those bytes in `link_build_reply` (`SUB ffe41126`–`ffe411ac`). MAIN decodes the same bits into key codes in `key_decode_sub_frame` (`MAIN fffa9b00`) through ROM `fff81cc3` and `fff81de1`. The code column below is the value at column 1 of each row, which is what screen layout 1 (the normal screen) uses.

| Reply bit | SUB getter | SUB input | MAIN code | Short / long handler in MAIN | Panel key (I) |
|---|---|---|---|---|---|
| +5 bit 2 | `in_get_key0` | ADC `0xE3AC`, `0x9B6`–`0xB2A` | `0x13` | function list `menu_enter_softkey_mode` / SETUP `menu_enter_setmode` | F (SETUP) |
| +5 bit 5 | `in_get_key1` | PJ5 low | `0x15` | VFO/memory (`key_mode_action` index 3) / `memw_key_start_next_free` | V/M (MW) |
| +5 bit 3 | `in_get_key5` | PJ3 low | `0x21` | `pmg_mode_toggle` / `pmg_key_register` | PMG (PW) |
| +5 bit 0 | `in_get_key4` | ADC `0xE3AC`, `0x784`–`0x91E` | `0x1C` | `mem_band_step` / `scope_key_toggle` | BAND (SCOPE) |
| +7 bit 6 | `in_get_key3` | ADC `0xE3A6` < `0x537` | `0x1D` | RF front-end toggle, PORTA bit 2 | S-DX |
| +6 bit 0 | `in_get_key2` | P55 low | none | `pwrkey_poll` | power |
| +6 bits 4, 5 | `in_get_key6`, `in_get_key7` | P56 low; ADC `0xE3B0`, `0x784`–`0x91E` | `0x22`, `0x23` | band A / band B function | DIAL presses |
| +6 bits 1, 3 | `in_get_key8`, `in_get_key9` | ADC `0xE3AE`, `0x784`–`0x91E`; ADC `0xE3B0`, `0x9B6`–`0xB2A` | `0x18`, `0x19` | band A / band B squelch | VOL/SQL presses |

F and BAND share one ADC ladder. Both debounce routines also accept a second window, `0x5C3`–`0x74F` (`SUB ffe657ff`, `ffe659b6`), so SUB reports both keys when that level appears. That fits both keys held together, which the F + BAND combination needs (window **C**, purpose **I**).

The manual (page 20) names the six top keys and gives the same functions: S-DX; BAND (hold: scope); PMG (hold: register); V/M (hold: memory list and write); F (hold: SETUP); power.

### Evidence: timing and gating

- `boot_scan_poweron_keys` (`MAIN fff9038c`) first sets all three flags, then runs 16 passes. Each pass waits for two TPU1 ticks of 12.5 ms and sends one link frame, so the whole scan takes about 0.4 s. The last 12 passes (`CMP #0xc` at `fff903bc`) test the keys. Every pass clears the flags that do not match and never sets them again, so the combination must be held, with no other key except power, through all 12 passes (about 0.3 s). **C**
- **`0x393CC` bit 1 means "started by the power key".** Only two instructions set it; both are in `main`, and no `BCLR` of it was found. `fff8fe4a` sets it when `DPSBKR0` = 1, which `pwr_enter_deep_standby` (`fff9077f`) writes; the only wake source enabled there is DIRQ3, the P33 power-key line. `fff8fed6` sets it on a boot that is neither a deep-standby wake nor a software reset, when `MAINB_POWERED` (`0x3983B` bit 7) is clear and P33 is high. **C** for the conditions, **I** for P33 being the power key (as already recorded in `main_core.tsv`).
- `main` tests the bit at `fff8ffea`–`fff8fff4` and only then calls the scan and the two toggles. A software reset (`DPSBKR0` = 2) skips them. So does a restart after a supply loss while the radio was on, because `MAINB_POWERED` is still set. **C**

### Evidence: what each combination does

- **F + V/M.** `0x397CC` bit 3 is the gate in `key_check_reset_code` (`fff94ece`). The codes are typed on a microphone keypad: the function is called only from the front and rear mic key dispatchers (`fff92d3c`, `fff930da`). They are accepted only while the key lock is on (`0x3983C` bit 7, toggled by a short press of the power key in `pwrkey_poll`). The codes are in ROM `fff80854` (see `main_vMB.md`); `197197` enters the M-ADJ alignment mode. The flag is RAM only. `menu_scr_software_version` (`fffba279`) also tests it: it shows its extra market field only when the flag is clear and `UIA4_RESET_CODE_1` is set. **C**
- **F + PMG.** `boot_key_toggle_band_mode` (`fff9048d`) toggles `0x39843` bit 6 and saves the state block at once, so the mode survives power cycles. Turning it on saves the main-band bit (`0x3983B` bit 6 to bit 5) and clears bit 7 (`DUAL_RX`) in `0x39834` and `0x39844`. Turning it off restores the main band. It refuses to turn on while the scope or a scan is active (`boot_band_mode_blocked`, `fff904ed`). **C**
- **F + BAND.** `boot_key_toggle_fb_bit6` (`fff90529`) toggles `0x3984D` bit 6 (EE `0xFB`), sets the saved category `0x39810` to 0 and saves. The bit has four readers, all in the SETUP menu:
  - `menu_enter_setmode` (`fffb0c11`): bit set opens level 1, the category screen. Bit clear opens the item list of the last category.
  - `menu_key_back` (`fffb1127`): bit set returns from the item list to the category screen. Bit clear leaves the menu.
  - `softkey_edit_list` (`fffb1770`): bit set stops item scrolling at the ends of the category.
  - `menu_on_dial_alt` (`fffb1cb6`): the second dial changes category only when the bit is clear.

  The ROM defaults (`fff81f40`, `fff81fa0`, `fff82000`) have the bit clear. **C**

`pccmd_probe_at_boot` (`fff90555`) is not a key combination. It runs on every boot, reads no key, and forces region `0x30` when SCI1 answers `'0'` or when `0x3984B` bit 7 is already set. **C**

### Comparison with the manuals

No power-on key combination was found in the text of either Operating Manual or the Advance Manual. They were searched for "cross", "X-RPT", "while pressing" and "while holding"; key symbols are pictures and are not in the text layer. Both resets are documented as SETUP items 61 and 62 (page 64). The documented menu behaviour, where the left DIAL steps through the 12 categories (page 60), matches the default state of the F + BAND bit.

### What is still unknown

- The key names come from matching functions, not from a schematic. Pressing the keys on a radio would settle it.
- Whether SUB's debounced key state is always valid by the first of the 12 tests was not timed.

## Question 11: X-RPT and the "single band" flag

**Verdict: resolved, C. `0x39843` bit 6 is cross-band repeat.** A signal that opens the squelch on one band makes MAIN transmit on the other band, in both directions. "Single band" is wrong. The one inferred part is the analogue path: that the port settings connect receiver audio to the modulator.

### Evidence: receive on one band keys the other

`rx_a_on_busy` (`MAIN fff8cdb7`) runs when band A has a signal that passes its squelch type. With the bit set (`fff8cdc1`) it does the following (**C**, disassembly):

1. It returns if the TX time-out has expired (`0x3979B` bit 7, `fff8cdd1`).
2. If band B is already transmitting (`0x30508` bit 7), it only refreshes the hold timer.
3. It does not repeat unless the two bands differ and band B is 1 (144 MHz) or 3 (430 MHz) (`fff8cde8`–`fff8ce04`).
4. If band A is mapped to the main receiver (`0x39796` bit 3), it makes band B the main band (`BCLR #6` at `fff8ce12`), retunes both bands and returns. A later pass continues.
5. It selects band B (`BCLR #5,0x393CC` at `fff8ce31`) and calls `tx_start` (`fff8ce35`). No PTT flag is tested. If TX is refused, it sets a latch (`0x397C4` bit 7) that stops further attempts until `rx_a_idle_tick` (`fff8ccb5`) clears it.
6. It loads `0x3952F` with 10 (`fff8ce4c`). `timers_countdown_40hz` counts it down, so the hold is about 250 ms.

The monitor function takes the same route: when `band_a_monitor_active` returns 1, `band0_task_rx_busy` calls `rx_a_scan_hit`, which calls `rx_a_on_busy` (`fff8cdb3`). So opening the monitor on one band also keys the other. **C** (call path)

`rx_b_on_busy` (`fff8d38f`) is the mirror image: it selects band A (`BSET #5` at `fff8d401`) and calls `tx_start` (`fff8d405`).

The attempt to disprove this looked for another reason to key the other band. PTT requests go through `ptt_request_tx`, and these two functions are not on that path; without the bit, both skip straight past the `tx_start` call.

### All readers of the bit

Method: every disassembly reference to `0x39843` was listed and its following instructions checked for bit 6. The accesses through `g_band_ofs` were read in the decompiler; all of them test or change bit 3 only. The state-block load, save and default copies move the byte without testing it. A computed pointer with no resolved reference would be missed.

| Function(s) | Effect when the bit is set |
|---|---|
| `rx_a_on_busy` `fff8cdb7`, `rx_b_on_busy` `fff8d38f` | key the other band, as above |
| `band0_task_tx` `fff8d526`, `band1_task_tx` `fff8d64d` | go to substate 1: hold TX until `0x3952F` reaches 0, then `tx_end`. DCS (`sql_mode_word` high byte bit 5) ends through state 4 and `txrx_ptt_abort`; an active PTT hands over to normal TX |
| `band0_task_rx_busy` `fff8c913`, `band1_task_rx_busy` `fff8cefe` | when the signal ends, clear `0x3979F` bit 5; clear the time-out latch when both bands are quiet |
| `audio_path_tx` `fff9557d` | takes its own path first, `fff9571d`: mic-gain DAC `0xB4`, PD3 = 1, PD6 = 0, P64 = 1 |
| `mic_gain_apply_setting` `fff95e12` | ignores the MIC GAIN setting: `0xB4` while `0x3979F` bit 5 is set, otherwise 0, so nothing is passed during the hold time |
| `audio_set_volumes` `fff95864` | volume 0 for the band that is transmitting while `0x3979F` bit 5 is set |
| `audio_spk_mute_a_tx` / `_b_tx` / `_a` / `_b`, `audio_spk_unmute_a` / `_b` (`fff8fba0`–`fff8fc4d`) | PE3 always on |
| `audio_spk_route_select` `fff8fc6e` | PE4 always 0 |
| `ptt_on_press` `fff93ca5` | PTT refused: TX PROHIBIT popup and error beep, unless `WK_HOLD` is set |
| `key_fn_swap_ptt` `fff941ab`, `key_fn_moni_or_dtmf` `fff93fb8` | the second-PTT and monitor functions do nothing |
| `key_short_dispatch` `fff9a949`, `key_short_band_b` `fff9b474` | the squelch keys toggle monitor on their band. S-DX and F still work; the short-press handler then returns, so V/M, BAND and PMG short presses do nothing |
| `scope_key_toggle` `fff9cc20`, `band_copy_to_other` `fff9df2e` | refused with an error beep |
| `menu_build_screen` `fffb6a96` | category screen: RX, MEMORY, SCAN, DATA, SD CARD, OPTION and CLONE/RESET disabled. This applies only at level 1, so it is not reached when SETUP opens directly on an item list |
| `sys_init_and_run` `fff90069`, `disp_build_frame_header` `fffa93d0` | different power-on beep; `X-REPEATER` start-up text (ROM `fff81c9b`); SUB screen `0x2A` |
| `disp_build_status_icons` `fffa9e83` | banner 4, `X-RPT` |

`boot_key_toggle_band_mode` (`fff9048d`) reads and writes the bit. `ui_pcmode_reset_band_modes` (`fffa204c`) clears it in PC-command mode. The scope code saves, clears and restores the whole byte (`fff9d919`, `fff9d977`, `fffa295f`), but the scope cannot be opened with its key while the bit is set.

The mode has no timer of its own. It uses the 250 ms hold timer and the normal TX time-out (`tx_load_tot_timer`).

No mention of cross-band repeat was found in the text of the two Operating Manuals or the Advance Manual.

### What is still unknown

- PD6 = 0 and PD3 = 1 select an audio source, but which one is board wiring (**I**: receiver audio). PD6 is also 0 on the data path (`fff956e7`) and on some receive paths.
- `ptt_ext_press` (`fff93377`) does not test the bit, and nothing later on its path does, so the external PTT still transmits in this mode (open_OL.md, question 22).

## Proposed edits

### Renames

`file | address | column | old | new`

- `annotations/main/main_types.spec` | line 138 | member | `BAND_FLAG1_SINGLE_BAND  0x40 I  band B byte only (0x39843): single-band display mode, power-on key combo boot_key_toggle_band_mode; gates 28 audio/task functions` | `BAND_FLAG1_XBAND_RPT    0x40 C  band B byte only (0x39843): cross-band repeat; a signal on one band keys the other (rx_a/b_on_busy -> tx_start). Toggled by F+PMG at power-on (boot_key_toggle_xband_rpt)`
- `annotations/main/main_settings.tsv` | `fff9048d` | name | `boot_key_toggle_band_mode` | `boot_key_toggle_xband_rpt`
- `annotations/main/main_settings.tsv` | `fff9048d` | type | `void boot_key_toggle_band_mode(void)` | `void boot_key_toggle_xband_rpt(void)`
- `annotations/main/main_settings.tsv` | `fff9048d` | confidence | `I` | `C`
- `annotations/main/main_settings.tsv` | `fff9048d` | comment | `Power-on key combo (0x397A9.6): toggles 0x3983B bit6 (EE 0xE9) via 0x39843 bit6 and saves the state block at once (fff981e3)` | `F+PMG held at power-on (0x397A9.6): toggles cross-band repeat 0x39843 bit6 (EE 0xF1); saves/restores the main band in 0x3983B bit5, clears DUAL_RX when turned on, saves the state block at once (fff981e3)`
- `annotations/main/main_rB.tsv` | `fff904ed` | name | `boot_band_mode_blocked` | `boot_xband_rpt_blocked`
- `annotations/main/main_rB.tsv` | `fff904ed` | type | `uchar boot_band_mode_blocked(void)` | `uchar boot_xband_rpt_blocked(void)`
- `annotations/main/main_rB.tsv` | `fff904ed` | comment | `Returns 1 if 0x3984d.3, 0x39834.2 or 0x39844.2 is set; gate used by boot_key_toggle_band_mode` | `Returns 1 if 0x3984d.3 (scope), 0x39834.2 or 0x39844.2 (scan) is set; gate used by boot_key_toggle_xband_rpt`
- `annotations/main/main_rB.tsv` | `fff9571d` | name | `audio_path_tx_mode_43` | `audio_path_tx_xband_rpt`
- `annotations/main/main_rB.tsv` | `fff9571d` | comment | `TX path when 0x39843.6: mic gain 0xB4, PD3 set, PD6 clear` | `TX path in cross-band repeat (0x39843.6, C): mic gain 0xB4, PD3 set, PD6 clear (selects receiver audio, I)`
- `annotations/main/main_settings.tsv` | `fff90529` | name | `boot_key_toggle_fb_bit6` | `boot_key_toggle_menu_cat_screen`
- `annotations/main/main_settings.tsv` | `fff90529` | type | `void boot_key_toggle_fb_bit6(void)` | `void boot_key_toggle_menu_cat_screen(void)`
- `annotations/main/main_settings.tsv` | `fff90529` | confidence | `I` | `C`
- `annotations/main/main_settings.tsv` | `fff90529` | comment | `Power-on key combo (0x397AF.2): toggles 0x3984D bit6 (EE 0xFB bit6), clears 0x39810, saves state block (fff981e3)` | `F+BAND held at power-on (0x397AF.2): toggles 0x3984D bit6 (EE 0xFB): SETUP opens at the category screen (1) or at the last category's item list (0); clears 0x39810, saves state block (fff981e3)`
- `annotations/main/main_types.spec` | line 228 | member | `MISC_BOOT_KEY_40        0x40 I  toggled by power-on key combo boot_key_toggle_fb_bit6` | `MISC_MENU_CAT_SCREEN    0x40 C  SETUP opens at and returns to the category screen (menu_enter_setmode, menu_key_back); toggled by F+BAND at power-on (boot_key_toggle_menu_cat_screen)`

### Comments

- `annotations/main/main_types.spec` | line 186 | text | `main-band bit saved while single-band mode is on` | `main-band bit saved while cross-band repeat is on`
- `annotations/main/main_types.spec` | line 226 | text | `blocks boot_key_toggle_band_mode` | `blocks boot_key_toggle_xband_rpt`
- `annotations/main/main_types.spec` | line 295 | text | `power-on key combo held (boot_scan_poweron_keys; boot_key_toggle_band_mode)` | `F+PMG held at power-on (boot_scan_poweron_keys; boot_key_toggle_xband_rpt)`
- `annotations/main/main_types.spec` | line 394 | text | `RX busy event pending (rx_a/b_on_busy set, band*_task_rx_busy clear)` | `cross-band repeat: a signal is being relayed (rx_a/b_on_busy set, band*_task_rx_busy clear); opens the TX audio gain (mic_gain_apply_setting)`
- `annotations/main/main_types.spec` | line 401 | text | `power-on key state (boot_scan_poweron_keys)` | `F+V/M held at power-on (boot_scan_poweron_keys): arms the number codes in key_check_reset_code`
- `annotations/main/main_settings.tsv` | `fff9038c` | confidence | `I` | `C`
- `annotations/main/main_settings.tsv` | `fff9038c` | comment | `Samples key code 0x3715D at power-on and keeps one of the flags 0x397CC.3 / 0x397A9.6 / 0x397AF.2 (keys 0x24/0x0C/0x05)` | `Tests raw SUB reply key bits (0x3715D-0x3715F) at power-on, 12 samples that must all match; keeps 0x397CC.3 for 0x24 (F+V/M), 0x397A9.6 for 0x0C (F+PMG) or 0x397AF.2 for 0x05 (F+BAND); key names I`
- `annotations/main/main_rA.tsv` | `fff8cdb7` | confidence | `I` | `C`
- `annotations/main/main_rA.tsv` | `fff8cdb7` | comment | `Band A signal handling: dual-watch/main-band swap (0x39843.6), may start TX-return or rx restore, scope timers` | `Band A signal handling. In cross-band repeat (0x39843.6): makes band B main and keys it (tx_start), hold timer 0x3952F = 10; then sub-band mute and scope timers`
- `annotations/main/main_rB.tsv` | `fff95e12` | comment | `or 0xB4/0 in 0x39843.6 mode` | `or 0xB4/0 in cross-band repeat (0x39843.6; 0xB4 only while 0x3979F.5 is set)`
- `annotations/main/main_timers_popup.tsv` | `3952f` | confidence | `I` | `C`
- `annotations/main/main_timers_popup.tsv` | `3952f` | comment | `RX busy hold 10 (rx_*_on_busy, band TX tasks)` | `Cross-band repeat TX hold, 10 at 40 Hz = 250 ms (rx_*_on_busy load it, band TX tasks end TX at 0)`
- `annotations/main/main_settings.tsv` | `39833` | comment | `(bit6 = single-band mode there)` | `(bit6 = cross-band repeat there)`
- `annotations/main/main_state_flags.tsv` | `39843` | comment | `EE 0xF1 band B flags1; bit6 = single-band mode (I, B byte only)` | `EE 0xF1 band B flags1; bit6 = cross-band repeat (B byte only)`
- `annotations/main/main_state_flags.tsv` | `3984d` | comment | `bit6 boot key toggle` | `bit6 SETUP opens at the category screen`
- `annotations/main/main_ui_flags.tsv` | `397af` | comment | `bit2 power-on key` | `bit2 F+BAND held at power-on`
- `annotations/main/main_vMB.tsv` | `fff81c9b` | comment | `"X-REPEATER" header when band B SINGLE_BAND flag set` | `"X-REPEATER" start-up header when the cross-band repeat flag (0x39843.6) is set`
- `annotations/sub/sub_vSD.tsv` | `ffe3d324` | comment | `"X-RPT" (cross-band repeat, I), b03a == 4: MAIN flags_b.flags1 bit6 (0x39843, boot_key_toggle_band_mode)` | `"X-RPT" (cross-band repeat), b03a == 4: MAIN flags_b.flags1 bit6 (0x39843, boot_key_toggle_xband_rpt)`
- `annotations/sub/sub_vSB.tsv` | `b09f` | comment | `0x2A single band` | `0x2A cross-band repeat`

### Documents

- `docs/notes/main_types.md` line 74 | `6 single-band mode, band-B byte only (I: power-on key combo `boot_key_toggle_band_mode`; gates 28 audio/task functions)` | `6 cross-band repeat, band-B byte only (C: `rx_a_on_busy`/`rx_b_on_busy` key the other band; toggled by `boot_key_toggle_xband_rpt`; see open_OF.md)`
- `docs/notes/main_types.md` line 90 | `6 boot-key toggle (I)` | `6 SETUP opens at the category screen (C)`
- `docs/notes/settings_writeback.md` line 75 | `boot_key_toggle_band_mode fff9048d, boot_key_toggle_fb_bit6 fff90529` | `boot_key_toggle_xband_rpt fff9048d, boot_key_toggle_menu_cat_screen fff90529`
- `docs/notes/settings_writeback.md` lines 231–232 | the item that starts `3. The exact meaning of the boot key combos` | `3. Resolved: see open_OF.md for the power-on key combinations.`
- `docs/writeup/06-sub-platform.md` line 69 | `plus X-RPT, which is set from a bit MAIN calls "single band" and is probably cross-band repeat. **C** (bitmaps), **I** (X-RPT meaning).` | `plus X-RPT, which marks cross-band repeat (MAIN `0x39843` bit 6). **C**`
- `docs/writeup/06-sub-platform.md` line 94 | `#11 (X-RPT), ` | remove
- `docs/writeup/04-settings-storage.md` line 117 | `, #7 (the power-on key combos)` | remove
- `docs/open-questions.md` | sections 7 and 11 and their two rows in the contents table | remove, or replace each section body with the text below

Replacement for section 7: `Resolved in notes/open_OF.md. F+V/M held at power-on arms the hidden number codes, F+PMG toggles cross-band repeat, and F+BAND toggles whether SETUP opens at the category screen. They work only when the power key started the radio (MAIN 0x393CC bit 1). Key names are inferred from key functions.`

Replacement for section 11: `Resolved in notes/open_OF.md. MAIN 0x39843 bit 6 is cross-band repeat: rx_a_on_busy (MAIN fff8cdb7) and rx_b_on_busy (MAIN fff8d38f) call tx_start for the other band.`

## New open items

- Which signal PD3, PD6 and P64 select on the MAIN board, to confirm the relay audio path.
- `UIA4_RESET_CODE_1` (code `948948`): one visible effect is the extra market field on the SOFTWARE VERSION screen (`MAIN fffba279`). Its other readers were not listed.
- SUB getter names `in_get_key0`–`in_get_key9` could take the key names in the table above once a radio test confirms them.
