# 3. MAIN subsystems

MAIN's code was named in six address ranges, A to F, plus topic tables for the core, the EEPROM, settings and the backup/link code. This chapter walks through the radio features in the order a reader usually looks for them. Storage is in [chapter 4](04-settings-storage.md) and the link in [chapter 5](05-main-sub-link.md).

## 3.1 Range overview

| Range | Functions (C / I) | Main subsystems | Evidence |
|---|---|---|---|
| A `fff86718`–`fff8ffff` | 194 (81 / 113) | BCD frequency maths, band limits, PMS, two PLLs, IF chip, RF path, per-band tasks, tone decode set-up, band scope | [main_rA](../notes/main_rA.md) |
| B `fff90000`–`fff99fff` | 191 | boot and defaults, DTMF/T-CALL, encoders, mic keypads, PTT, meters, audio routing, serial DAC; the EEPROM driver | [main_rB](../notes/main_rB.md) |
| C `fff9a000`–`fffa1fff` | 153 (108 / 45) | two I2C devices, key dispatch, direct entry, scope/PMG view, memory list and edit, UI event poll | [main_rC](../notes/main_rC.md) |
| D `fffa2000`–`fffabfff` | 195 (80 / 115) | UI event handlers, mode switching, per-mode keys, scan, tone search, service adjust items, display frames for SUB | [main_rD](../notes/main_rD.md) |
| `fffac000`–`fffadfff` | (topic table) | backup/restore, link state machine, clone, PC commands | [link_protocol](../notes/link_protocol.md) |
| E `fffae000`–`fffb3fff` | 244 (161 / 83) | FVS-2 voice unit, voice guide, Bluetooth task, SET-menu navigation and change handlers | [main_rE](../notes/main_rE.md) |
| F `fffb4000`–end | 196 (190 / 6) | SET-menu tables and screens, CTCSS/DCS engine | [main_rF](../notes/main_rF.md) |

## 3.2 Frequencies, bands and limits

**Frequencies are packed BCD**, three bytes per frequency:

| Byte | Low nibble | High nibble |
|---|---|---|
| 0 | 100 MHz digit | a "fraction code" for the sub-10 kHz part: 0 = .000, 4 = +2.5 kHz, 8 = +5.0 kHz, C = +7.5 kHz, and others for 6.25/8.33 kHz steps |
| 1 | 1 MHz digit | 10 MHz digit |
| 2 | 10 kHz digit | 100 kHz digit |

`freq_bcd_cmp` (MAIN fff86abd) compares the 100 MHz digit, then bytes 1 and 2, and only then the whole first byte, so the fraction code breaks ties. **C** `vfo_step_freq` (MAIN fff873ae) and its neighbours do step and alignment arithmetic directly in BCD. **C**

**Five VFO bands.** The ROM tables `g_band_upper_freq_lut` (MAIN fff82390) and `g_band_lower_freq_lut` (MAIN fff823ff) hold 37 BCD frequencies each. Entries 32–36 are the RX band edges: **C** (ROM bytes)

| VFO band | Range (MHz) | Coverage |
|---|---|---|
| 0 | 108.000–136.995 | airband (AM) |
| 1 | 137.000–174.000 | VHF, including 2 m |
| 2 | 174.0025–399.995 | VHF-high, 220, military air |
| 3 | 400.000–550.000 | UHF, including 70 cm |
| 4 | 550.000–999.995 | UHF-high |

Entries 0–31 are TX windows: 16 for VHF and 16 for UHF, indexed by the low nibble of the region byte (EE `0xA0`). **C** (indexing in `vfo_load_band_limits` MAIN fff88615). The nibble equals the destination code (EE `0x47D`). Even codes hold wide windows and odd codes narrow ones; the two variants of one region are codes (1,2), (3,4) … (13,14), and a strap on P21 selects between them. **C** The TX check `tx_freq_out_of_band` (MAIN fff884ba) always uses these entries, `(region & 0xF) * 3` bytes in, plus `0x30` for UHF. Region bit 4 only switches the dial limits and the receive check to the RX bands above. **C** ([../notes/open_OH.md](../notes/open_OH.md))

**Repeater shift and ARS.** `ars_auto_shift_lookup` (MAIN fff87c9e) applies the automatic repeater shift from a ROM table; the offset is stored in 50 kHz units. **C** (table and units)

## 3.3 Synthesiser and RF path

| Item | What the code does | Tag |
|---|---|---|
| PLL | **two bit-banged synthesisers**. `pll_write_reg` (MAIN fff8a6e2) clocks a 24-bit frame (0, 7-bit address, 16-bit data) on PA1/P67 and latches on P01 or PE1 | **C** |
| PLL part | two **TI LMX2571**: fixed words in R60/R58/R53, all fields and the divider arithmetic fit, with 56.3 or 45.9 MHz references ([open_OG](../notes/open_OG.md)) | **C** |
| PLL per band | which PLL serves the current band is `g_sys_flags.5 XOR [0x39796].3`, so the two can be swapped between bands | **C** |
| tuning | `pll_tune_current_band` (MAIN fff8a25b) computes the dividers; ROM tables hold reference and spur settings | **C** |
| TX audio ADC | `ifc_init_regs` (MAIN fff8af36) sets up the TLV320ADC3101 (section 3.8); page 1 register `0x1A`, a DC offset, comes from an alignment byte | **C** |
| RF path | `rf_path_select` (MAIN fff8b58e) picks filter and band lines from ROM `fff85aa0`: entries 0–4 RX by VFO band, 5–9 TX | **C** |
| TX power | per-level drive values come from the alignment block (EE `0x400`, see chapter 4) | **C** |

## 3.4 Per-band tasks, scan and band scope

Each band has a task state machine, run from the 2 kHz tick (see [chapter 2](02-main-platform.md)): states 0 RX busy, 1 RX poll, 2 standby, 3 TX, 4 TX end, 5 idle (tables `g_task_band0_tbl` MAIN fff858fc and `g_task_band1_tbl` MAIN fff85914). **C** (table), **I** (the state names)

- **Scan**: `scan_vfo_begin` (MAIN fffa39d9) and `scan_stop` (MAIN fffa3a6d); per-band scan flags in `0x39834` (bit 2 scanning, bit 3 direction); scan ticks dispatched by mode through ROM `fff85b38`. **C** (flags), **I** (names)
- **Tone search** steps CTCSS 0–49 and DCS 0–103 (`tone_search_start` MAIN fffb38d2). **C**
- **Band scope** ("BAND SCOPE" string at `fff82c68`): `scope_setup` (MAIN fff8e67f) and `scope_enter` (MAIN fff9d82b); 121-byte RSSI and peak arrays per band, cursor centred at 60. **C** (data), **I** (most names)
- **PMG** (primary memory group) and its monitor sweep: up to five entries, see chapter 4. **C**

## 3.5 Keys, encoders and the UI event loop

Inputs arrive from three places. **C**

| Source | Path |
|---|---|
| front-panel keys and the four encoders | scanned by **SUB**, sent in every SUB→MAIN frame; encoder deltas in frame bytes 0–3 (bit 6 = negative) |
| front microphone | measured by SUB, sent in frame bytes `0xD`/`0xE` (`mic_front_key_scan` MAIN fff92c3f) |
| rear (body) microphone | MAIN ADC AN006/AN007 (`mic_rear_key_scan` MAIN fff93012) |

Both microphones use a 5 × 5 resistor ladder decoded through ROM `fff8080d` into digits, A–D, `*`, `#`, UP/DWN and the P1–P4 keys. P1–P4 map through settings bytes `0x5F`–`0x62`, so **those four bytes are the P-key assignments**. **C**

Events collect in the bitmap `0x393FB` (key press, key hold, dial, PTT) and are dispatched by `ui_evt_poll` (MAIN fffa189d). Key presses go to `key_short_dispatch` (MAIN fff9a949) and then to a handler from `g_key_mode_handler_tbl` (MAIN fff85ac8), indexed by `mode × 7 + key`: **C**

| Mode | digit | key 0x11 | key 0x12 | V/M | hold 0x11 | hold 0x12 | hold digit |
|---|---|---|---|---|---|---|---|
| VFO | `key_vfo_digit` | `key_vfo_up` | `key_vfo_down` | `key_vfo_vm` | `key_vfo_scan_hold_a` | `key_vfo_scan_hold_b` | `key_vfo_digit_hold` |
| MEM | `key_mem_digit` | `key_mem_up` | `key_mem_down` | `key_mem_vm` | `key_mem_scan_hold_a` | `key_mem_scan_hold_b` | `key_mem_digit_hold` |
| HOME | `key_err_beep` | `key_home_up` | `key_home_down` | `key_home_vm` | `key_home_nop` | `key_home_nop` | `key_err_beep` |
| WX | `key_nop` | `key_wx_up` | `key_wx_down` | `key_wx_vm` | `key_wx_scan_hold_a` | `key_wx_scan_hold_b` | `key_nop` |

Whether 0x11 is "up" and 0x12 "down" is **I** (it follows the step sign). Direct entry of a frequency or channel number is in `dent_start`/`dent_add_digit` (MAIN fff9c3e9/fff9c7e8). **C**

The volume and squelch knobs change RAM levels (volume 0–31, squelch 0–16) and set the state-dirty bit, so these values are saved at power-off (chapter 4). **C**

## 3.6 Memory channels, list and edit

`mem_store_channel` (MAIN fffa165d) is the one store primitive: it writes the record, the name, the name layout word and the "used" cache byte. `mem_delete_channel` (MAIN fffa01cd) clears all four and fixes up the PMG list. **C** The memory-list UI (`memlist_*`, `medit_*`) has a small state machine: off, list, actions, field edit, paste/confirm. **C** Some list actions are gated by bits in a SUB status frame, for a reason not yet known. **C** (gate), **I** (purpose)

## 3.7 Tones, DTMF and beeps

| Feature | Mechanism | Tag |
|---|---|---|
| beeps | DDS in the 16.67 kHz TPU3 interrupt, sine table to DAC channel 1 | **C** |
| CTCSS encode | `tone_ctcss_dds_inc` (MAIN fffb550b): tone in 0.1 Hz × `0x193` → DDS increment on DAC channel 0 | **C** |
| CTCSS decode | edge timing from IRQ5/7/10/13 with TPU0 (`tone_edge_a` MAIN fffb6368, `tone_dec_ctcss_a` MAIN fffb6414); window ±12.5 % for each period, ±1 % for the mean of two, then a popcount gate | **C** |
| DCS | Golay (23,12) codeword built by `tone_dcs_build_codeword` (MAIN fffb61f5); the ISR compares the received bits with three rotated codewords by Hamming distance | **C** (rotated right by 0, 8 and 16 bits) |
| DTMF | dual-tone DDS (`snd_dtmf_tone_on` MAIN fff910b2), Hz pairs in ROM `fff855b8`; nine DTMF memories | **C** |
| T-CALL | 1750 Hz (`snd_tcall_start` MAIN fff912c1) | **C** |
| other tone types | PR FREQ, JR FREQ (2280 Hz), weather alert (1050 Hz): `tone_dec_aux_*` | **C** |

## 3.8 Audio and the extra I2C buses

Besides the EEPROM bus, MAIN bit-bangs two more I2C buses and one serial DAC. **C**

| Device | Bus | Driver | Tag |
|---|---|---|---|
| electronic volume pair, address `0x88` | SDA PC2, SCL PB2 or PA5 | `vol_write_reg` MAIN fff9a565 | **C** |
| TI TLV320ADC3100/3101 stereo ADC (exact part **I**), address byte `0x30` (7-bit `0x18`) | SDA P67, SCL P61 | `aic_write_reg` MAIN fff9a8b3 | **C** |
| 8-channel serial DAC (trims, biases) | PA1/P67/PD5, 4-bit channel + 8-bit value | `dac8_write` MAIN fff95e71 | **C** |

Analogue monitors: S-meter and squelch from ADCs with calibration points in the alignment block; supply voltage (above 17 V → power off); PA temperature switches the fan on PA3. **C**

## 3.9 Service adjust mode

Ten alignment items are dispatched from `g_adj_item_handler_tbl` (MAIN fff85b60) by `adj_item_dispatch` (MAIN fffa5911), with labels from ROM `fff81e71`: REFERENCE, TUNE, POWER, DEVIATION, DCS DEV, CTCSS DEV, SMETER, SQL, BATTERY, RF BIAS, ADCOFFSET. **C** Mapping each label to its handler relies on the order of both tables, so it is **I**, but strong for POWER (`adj_item2_tx_power` MAIN fffa5ac1). Every changing item ends by writing the alignment block EE `0x400`–`0x45F`, and nothing else writes it at runtime. **C**

## 3.10 SET menu

Each of the 64 SET-menu items has four handlers in four ROM tables, all indexed by `g_menu_item`: **C**

| Table | Role |
|---|---|
| `g_menu_change_handler_tbl` MAIN fff85ddc | apply a dial step (`menu_dispatch_change` MAIN fffb16b9) |
| `fff85edc` | auxiliary hook (`menu_dispatch_aux` MAIN fffb1dae); 43 are a bare `RTS` |
| `fff85fdc` | screen builder plus a flag word (plain list item or own sub-screen) |
| `fff861dc` | value display |

Item names are 19-byte strings from ROM `fff82c1c`. The handlers are named `menu_{chg,aux,scr,disp}_<item>`. The categories (DISPLAY, TX, RX, MEMORY, CONFIG, AUDIO, SIGNALING, SCAN, DATA, SD CARD, OPTION, RESET/CLONE) are drawn by SUB. **C** A table once thought to be per-item handlers, `fff85cdc`, is really a run of the link-state, PC-command, voice-unit and Bluetooth tables back to back. **C**

## 3.11 FVS-2 voice unit and voice guide

The optional FVS-2 unit is driven over a **bit-banged 1200 bit/s UART** on P21, one bit per TPU5 interrupt (`isr_tpu5_vu_tx_bit` MAIN fffaed17, `vu_tx_start` MAIN fffaedd7). Frames are `[cmd][args…][sum8]`. **C**

| Command | Meaning |
|---|---|
| `81 <words…> FF` | speak a word list (voice guide) |
| `82 82` | stop speech |
| `83 xx` / `84 xx` | FREE memory / LAST-30-s memory: record, stop, play track n, stop play, clear |
| `85 <vol>` | volume |

The "sub" scheduler task is the voice unit's state machine (`vu_st1_idle` MAIN fffaf842). The voice guide builds announcements of band, channel, frequency digits and WX channel (`vg_build_announcement` MAIN fffaf126); the LANGUAGE setting selects a second word bank. **C** (frames), **I** (some function roles)

## 3.12 Bluetooth, through SUB

The Bluetooth module is wired to SUB, not MAIN. MAIN's "main" scheduler task tracks it from status bytes in SUB's frames: boot, off, idle, connected, pairing (`bt_st3_connected` MAIN fffb0154, `bt_st4_search` MAIN fffb02e5). The paired-device list at `0x303C8` (8 × 28 bytes) lives **only in RAM**, is cleared at boot and refilled from SUB. It is not in the EEPROM, so it is not in any backup. **C**

## 3.13 Display content for SUB

MAIN decides everything that appears on the LCD. Ranges D and F build two 220-byte display frames (A and B) with frequencies, icons, menu text and popups; SUB only renders them. **C** The frame layout is in chapters 5 and 6.

Evidence: [../notes/main_rA.md](../notes/main_rA.md), [../notes/main_rB.md](../notes/main_rB.md), [../notes/main_rC.md](../notes/main_rC.md), [../notes/main_rD.md](../notes/main_rD.md), [../notes/main_rE.md](../notes/main_rE.md), [../notes/main_rF.md](../notes/main_rF.md),
[../notes/main_types.md](../notes/main_types.md), [../notes/open_OA.md](../notes/open_OA.md) ·
Open questions: [../open-questions.md](../open-questions.md) #19 (every `I` name), #20 (board-level facts)
