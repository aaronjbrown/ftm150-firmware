# Open items, job H1: board facts from public documents (questions 13 and 20)

Scope: MAIN V01.03, SUB V01.02. Sources: public documents (listed below) checked against `work/bundle/{main,sub}/disasm.asm`. **C** = the document names the FTM-150 and the code agrees. **I** = reasoned, or taken from a sibling radio's document. "By function" means that the manual names the function or connector and the code does exactly that; it does not mean that a board trace was seen.

**Result.** The Yaesu manuals settle the function of most of the open pins. No FTM-150 schematic, parts list, readable board photo or chip marking is public, so the part numbers and the circuit at PC0 stay open. A parts list of the sibling FTM-500D gives good leads for the part numbers.

## Sources

| # | Document | URL | Use |
|---|---|---|---|
| S1 | FTM-150R/E Operating Manual, 2504A-GS (Yaesu) | <https://www.yaesu.com/Files/4CB3F875-1018-01AF-FAF21EE346767CA2/FTM-150R_E_OM_ENG_EH086M201_2504A-GS.pdf> | connectors, LEDs, S-DX, SPU-1, fan (pages 18–23, 49, 61–68) |
| S2 | FTM-150R/E Advance Manual, 2411-A (Yaesu) | <https://www.yaesu.com/Files/4CB3F875-1018-01AF-FAF21EE346767CA2/FTM-150R_E_AM_ENG_2411-A.pdf> | DATA jack and packet (pages 14–16), menus 27, 30, 45, 46 |
| S3 | FTM-150/FTM-150S operating manual, Japanese, 2504D-CS (Yaesu) | <https://connect.yaesu.com/indivisual/wp-content/uploads/2025/04/FTM-150_OM_JPN_EH086M001_2504D-CS.pdf> | the fan is fitted on the FTM-150 only, not on the FTM-150S |
| S4 | FTM-150RASP catalogue, 2412 (Yaesu) | <https://www.yaesu.com/Files/4CB3E182-1018-01AF-FA2B06A35DB83414/FTM-150RE_catalog_2412.pdf> | S-DX, ASP, MIC jacks, LEDs per band |
| S5 | FTM-150 firmware upgrade manual 2504-A and ADMS-17 manual 2501-A (Yaesu) | linked from the FTM-150RASP product page on yaesu.com | the PC cable goes to the DATA jack; no USB connector on the radio is mentioned |
| S6 | FCC ID K6620865X50, exhibit list (granted 2024-11-12) | <https://fccid.io/K6620865X50> | which exhibits are public |
| S7 | FTM-500DR/DE parts lookup (**sibling radio**), "from Technical Supplement EH081M90B" | <https://www.gazlabs.co.uk/yaesu/ftm-500d-parts.html> | leads for the ICs; a third party's copy, not checked against the supplement |
| S8 | RX65N/RX651 datasheet R01DS0276EJ0240 | <https://www.renesas.com/en/document/dst/rx65n-group-rx651-group-datasheet> | part numbers, RAM, RIIC channels |
| S9 | TLV320ADC3100 (SBAS906) and TLV320ADC3101 | <https://www.ti.com/lit/ds/symlink/tlv320adc3100.pdf>, <https://www.ti.com/lit/ds/symlink/tlv320adc3101.pdf> | register comparison |
| S10 | AT24CM01, M24M01, 24xx1025 datasheets | <https://ww1.microchip.com/downloads/en/DeviceDoc/AT24CM01-I2C-Compatible-Two-Wire-Serial-EEPROM-Data-Sheet-20006170A.pdf>, <https://www.st.com/resource/en/datasheet/m24m01-r.pdf>, <https://ww1.microchip.com/downloads/en/DeviceDoc/20001941L.pdf> | page size, A16 position |

### Not found or not read

- **FCC.** That K6620865X50 is the FTM-150 rests on a search-engine summary of an attestation letter; the letter itself was not read (**I**). Internal photos, block diagram, schematic and operational description are listed as "metadata only", under long-term confidentiality. External photos and the test report are public, but the site asked for a bot check and the FCC's own server refused the request, so neither was read. One sales listing gives another ID, K6620845X40, which the index does not know.
- **ISED Canada.** One search found no record. That is not proof that none exists.
- **Service manual or technical supplement for the FTM-150.** None found. Sibling supplements exist on third-party archives; they were not downloaded, because Yaesu does not publish them there.
- **Teardown photos.** None found. The catalogue has a picture of the SPU-1, but its chip is under a metal shield with no readable marking. The board drawings in S1 show outlines only.

## Table of items

| Item | Fact | Source | Tag | Firmware cross-check |
|---|---|---|---|---|
| PORTB.6 | plug detection of the rear **EXT SP** jack, 3.5 mm (labelled "EXT SP A" on the case; "EXT SP B" is a blank position) | S1 p. 23, S2 p. 29: AUTO MUTE mutes the front speaker when an external speaker is connected | **C** by function | `io_debounce_pb6` `MAIN fff938c2`: low for 8 samples, and with FRONT SP MUTE on, `audio_set_volumes` `MAIN fff95864` zeroes the front volume |
| PORT7.5 | **PKS (PTT), pin 3 of the DATA jack** | S1 p. 23, S2 pp. 14–16, 33 | **C** by function | low = pressed (`ptt_ext_poll` `MAIN fff9333e`); `ptt_ext_press` `MAIN fff93377` keys the DATA BAND, and `audio_path_tx_ext_ptt` `MAIN fff956e7` chooses the audio path by DATA SPEED. The manual ties both menus to this jack. The MIC jacks have their own PTT inputs |
| PE3 | **PK SQL (squelch control), pin 6 of the DATA jack** | same | **C** by function | `data_busy_set_*` / `data_busy_clear_*` `MAIN fff8fba0`–`fff8fc6d` drive it for the DATA BAND only: low = signal or transmitting, high = idle. Whether a transistor inverts it before the jack is open |
| PE4 | selects which receiver feeds the packet outputs (RX 1200, RX 9600) | S2 p. 33 | **C** for the selection by DATA BAND, **I** for the wiring | `data_rx_select` `MAIN fff8fc6e` |
| PD3, PD6 | two select bits for the **transmit audio source**, see the next table | S1, S2 for the names of the sources | **C** for the sources except cross-band repeat (**I**: receiver audio) | `audio_path_tx` `MAIN fff9557d` and its branches |
| P64, P62 | P64 = 1: transmit audio through the normal path (microphones, 1200 bps, repeat). P62 = 1 and P64 = 0: **9600 bps packet input**. Both 0 in receive | S2 p. 33 | **C** for the condition, **I** for the circuit (a separate path for 9600) | `fff956f6`–`fff95717`, `fff955f4`, `fff954ca` |
| PORTA.3 | **cooling fan** | S1 p. 23, S3 | **C** by function | `pa_temp_poll` `MAIN fff93905`: on when the PA is hot or after 5 s of transmitting, 2 s minimum hold. It is the only on/off load switched by PA temperature, and the radio has one fan. No document says when the fan runs |
| PA.2 | high = **Super DX on: RF amplifier gain raised** | S1 p. 18, S4 | **C** by function | high exactly when S-DX is on; RF bias, squelch and S-meter calibration change with it (`open_OM.md`). The bias network is not known |
| PB.7 | low = the optional **SPU-1** audio DSP board (ASP) is fitted | S1 pp. 18–19: without the SPU-1 the key only turns Super DX on and off | **C** by function, **I** that the pin goes to the SPU-1 connector | high blocks ASP and AUTO in `band_validate_and_init` `MAIN fff89106` and `0xFD` `MAIN fffad732`; the key steps match the manual, including that AUTO always has S-DX on |
| SUB P62 / P63 | display colour: P62 = **WHITE**, P63 = **AMBER** | S1 (BACKLIGHT COLOR: AMBER / WHITE) | **C** by function | `io_set_backlight_color` `SUB ffe82783` |
| SUB PC5 | **PMG key light turns amber** while PMG runs | S1 p. 21: "When the PMG function is active, the key illumination changes to amber" | **C** by function | `io_set_pc5` `SUB ffe827ab` gets frame byte `0xC6` = PMG mode running |
| SUB P80 / P64 | red mode indicator, left / right band = transmitting | S1 p. 20, S4 (LED indicators for each band) | **C** by function | `io_set_outputs_from_link` `SUB ffe66470`: bit 1 of A +04 / +05 |
| SUB P82 / PC1 | green mode indicator, left / right band = receiving | same | **C** by function | same function, bit 2 |
| SUB P54 | high = the control head's MIC jack is the audio source | S1 pp. 22–23 (one MIC jack on the head, one on the body) | **C** for the condition, **I** for the switch | `g_mic_sel_flags` `0x397C9` bit 0: set for the front microphone in `audio_path_tx`, and for VOX MIC FRONT in `audio_path_rx` `MAIN fff9546a` |
| SUB P83 | high = VOX listens to the rear (body) microphone; MAIN's PD2 is the inverse | same | **C** for the condition, **I** for the circuit | bit 2, `audio_vox_mic_apply` `MAIN fff95758` |
| SUB P34 | **clock shift of the control head**: high only while CLOCK TYPE B applies in receive; MAIN's P00 does the same with inverted level. It is not a transmit signal | S2, menu 27: "The CPU clock signal can be changed so that an internal spurious signal is not heard" | **C** for the condition, **I** that the pin pulls the crystal | bit 4 follows P00 in `rf_clock_shift_line_update` `MAIN fff8b88e`: 0 only if no band transmits and a non-inhibited band has CLOCK TYPE B. In transmit and with type A, P34 is low |
| SUB USB | **no user connector**: the head has only micro-SD, MIC and CONTROL, the body CONTROL, MIC, ANT, DC, DATA and EXT SP. The USB cable SCU-56 plugs into the DATA jack | S1 pp. 22–23, S2 p. 14, S5 | **C** for the outside of the radio; internal pads or a test connector: open | `usb_init` `SUB ffe70e41` runs at start, so the code is ready for a host, but the PC protocol is on MAIN SCI1 |
| MAIN part | lead: **R5F5651CDDFB** (RX651, 1.5 MB flash, 640 KB RAM, LFQFP144) | S7, sibling FTM-500D "Main microcontroller", S8 | **I** | package, group and register set fit `open_OE.md`. Against the C size: the vector table has zeros in the RIIC1 slots 50 and 51, and S8 gives RIIC1 only to parts of 1.5 MB and more, so a part of 512 KB to 1 MB (`R5F56514`, `R5F56517`, `R5F56519`) fits the table better. MAIN uses no expansion RAM and no data flash, which proves neither |
| SUB part | lead: **R5F564MLDDFB** (RX64M, 144-pin) | S7, "Sub microcontroller" | **I** | agrees with the RX64M/RX71M class of `sub_core.md` |
| Audio ADC | lead: **TLV320ADC3100** | S7 ("Audio ADC"), S9 | **I** (exact part), **C** (family) | all writes of `open_OG.md` are legal on the ADC3100 too: same registers `0x04`–`0x06`, `0x12`–`0x14`, `0x1B`, `0x1D`, `0x1E`, GPIO1 at `0x34`, `0x51`–`0x54`, and page 1 `0x1A`, `0x36`, `0x37`, `0x39`. TI calls it "form-factor and software compatible" with the ADC3101. The firmware uses no digital microphone and no miniDSP, the two things only the ADC3101 has, so the code cannot tell them apart |
| PLLs | lead confirms two **LMX2571** | S7 (x2) | already **C** from the registers | – |
| 8-channel DAC | lead: **R2A20178NP** (S7 lists it as "ADC") | S7 | **I** | `dac8_write` `MAIN fff95e71` sends 4 channel bits and 8 data bits, the frame type of that family. The datasheet was not read |
| Volume ICs | lead: two **NJU72341** | S7 (x2, "audio matrix switch") | **I** | `vol_write_reg` `MAIN fff9a565` drives two volume chips. The datasheet was not read |
| EEPROM | 1 Mbit, **256-byte page** class (AT24CM01, M24M01 or equal) | S10; S7 lists no EEPROM | **I** | A16 is bit 1 of the control byte, as in both datasheets. The 24xx1025 has its block bit elsewhere and 128-byte pages. The 180-byte write at `0x6800` rules out every 128-byte-page part, if the weather names survive it (`open_OM.md`). A 2 Mbit part of the same style cannot be excluded |
| PC0 | not found | – | open | – |
| Crystal | S1 p. 68 names **16 MHz × n** as an internal spurious frequency | S1 | supports the 16 MHz crystal, still **I** | the manual's list does not say which oscillator it is; the 9600 bit/s calculation (`open_OJ.md`) assumes 16 MHz |

### The transmit audio selector

| PD3 | PD6 | P64 | P62 | Source | Where (MAIN) |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 0 | front microphone or Bluetooth headset | `fff9560a`, `fff95657`, `fff9569a` |
| 0 | 1 | 1 | 0 | rear microphone (MIC jack on the body) | `fff9566a`, `fff9567d`, `fff956d0` |
| 0 | 0 | 1 | 0 | DATA jack PKD, 1200 bps | `fff956f4`–`fff95707` |
| 1 | 0 | 1 | 0 | cross-band repeat; by elimination the receiver audio (**I**) | `audio_path_tx_xband_rpt` `fff9571d` |
| not written | not written | 0 | 1 | DATA jack PKD, 9600 bps | `fff9570b`–`fff95717` |

So PD3 and PD6 form the address of a one-of-four choice. **C** (levels), **I** (that it is one 4-way switch). In receive with VOX on, the same bits put the chosen microphone on the VOX detector; `audio_path_rx` uses PD3 = 0 and PD6 = 0 for the front one, so the table holds for transmit only.

## Corrections

- **"P34 (transmit)" and "transmit-line mirror" are wrong.** Bit 4 of `0x397C9` is the inverse of the clock shift, and P34 is active high for the shift. It is 1 in transmit because the shift is off then, but also in ordinary receive with CLOCK TYPE A. **C**
- **"TI TLV320ADC3101 (C)" claims too much** in `open_OG.md`: it did not test the ADC3100. The family is **C**, the exact part is **I**, as `open-questions.md` already says.
- **`docs/writeup/02-main-platform.md` line 12** contains the text of an edit instruction, not only its result (see below).

## What stays open

- PC0: threshold, delay and hold-up time of the supply sense. No public source.
- The markings on the MAIN and SUB CPUs, the audio ADC and the EEPROM. The FTM-500D list is a lead, not proof. Opening the radio as for the SPU-1 (S1 p. 19) shows the main board.
- The bias circuit behind PA.2, the switch types behind PD3, PD6, P62 and P64, and PE3's level at the DATA jack.
- Whether SUB's USB pins reach test pads inside the control head.

## Proposed edits elsewhere

`docs/open-questions.md` §13:
- Old: `The circuits behind PA.2 (S-DX) and PB.7 (ASP fitted) are not known.` New: `PA.2 raises the RF amplifier gain (Super DX) and PB.7 is low when the optional SPU-1 board is fitted (`notes/open_H1.md`).`

`docs/open-questions.md` §19:
- Old: `the `data_busy_*` functions and the fan functions need the wiring of PE3 and PORTA.3.` New: `the `data_busy_*` and fan functions can go to C: PE3 is PK SQL of the DATA jack and PORTA.3 the cooling fan (`notes/open_H1.md`).` The counts in that section change if the rows below are taken over.

`docs/open-questions.md` §20:
- Old: the whole `**Unknown:**` line. New: `- **Known from the manuals:** PORTB.6 is the EXT SP jack switch, PORT7.5 is PKS and PE3 is PK SQL of the DATA jack, PORTA.3 is the fan; PD3 and PD6 select the transmit audio source and P62/P64 the 9600 bps path; SUB P62/P63 set the display colour, PC5 the PMG key light, P34 the clock shift, P54 and P83 the microphone. The radio has no USB connector (**C** by function, `notes/open_H1.md`).` followed by `- **Unknown:** the exact MAIN part number (RX651 class; the sibling FTM-500D has an R5F5651CDDFB, **I**), the audio ADC (TLV320ADC3100 or ADC3101, **I**) and the EEPROM; the circuit between PC0 and the DC input; whether SUB's USB pins reach test pads.`
- Old: ``open_QT.md`.` at the end of the Approach line. New: ``open_QT.md` and `open_H1.md`. The FCC filing (K6620865X50) keeps the schematic and internal photos confidential.``

`annotations/main/main_rA.tsv`:
- `fff8fba0`, `fff8fbc1`, `fff8fbe2`, `fff8fc03`, `fff8fc2c`, `fff8fc4d`: confidence I → C. In `fff8fc2c`, old: `Reading PE3 as the data connector's busy/squelch output (low = busy) is I; a schematic or a pin measurement would settle it`; new: `PE3 is PK SQL of the DATA jack (manual; follows DATA BAND), low = busy at the CPU pin`.
- `fff8fc24`, old: `PORTE.3 = 1 (audio/speaker gate)`; new: `PORTE.3 = 1 (PK SQL of the DATA jack: idle)`.
- `fff8b88e`, old: `What P00 drives is not shown`; new: `P00 = 0 is the clock shift (menu 27 CLOCK TYPE, moves an internal spurious signal); the circuit is I`.

`annotations/main/main_rB.tsv`:
- `fff93a4c`, `fff93a67`, `39556`: confidence I → C. `fff93a4c`, old: `which fits a cooling fan; no string, menu or register names the load, so the schematic is needed`; new: `the cooling fan on the rear of the FTM-150 (manual)`. `fff93a67`, old: `load behind PORTA.3 not shown by code, see fan_on`; new: `cooling fan, see fan_on`. `39556`, old: `The countdown is shown; that the load is a fan is not (schematic needed)`; new: `Load: cooling fan, see fan_on`.
- `fff9333e`, old: `Connector pin not known from code`; new: `PKS, pin 3 of the DATA jack (manual)`.
- `fff938c2`, old: `That the pin is an external speaker jack switch is I`; new: `The pin is the plug switch of the EXT SP jack (manual, menu 30 AUTO MUTE)`.
- `397c9`, old: `bit4 -> P34 (transmit)`; new: `bit4 -> P34 active low (0 = clock shift on, CLOCK TYPE B in receive; mirror of P00)`.

`annotations/main/main_timers_popup.tsv`, `3943e`: old `That the line is an external-speaker jack is I (needs the schematic)`; new `The line is the plug switch of the EXT SP jack (manual, menu 30)`.

`annotations/sub/sub_rS1.tsv`, `ffe66470`: old `What is wired to these pins is not known`; new `P80/P64 = red TX light of band A/B, P82/PC1 = green RX light, P34 = clock shift (high for CLOCK TYPE B in receive), P83 = VOX on the rear mic, P54 = front mic (functions from the manual, notes/open_H1.md)`. `annotations/sub/sub_rS5.tsv`, `ffe827ab`: old `What the pin does on the board is unknown`; new `Turns the PMG key light amber (operating manual, page 21)`; `ffe82783`: old `The LED wiring itself is not checked on a board (I)`; new `P62 = white, P63 = amber`.

`docs/notes/open_OI.md`: row C0, old `bit 4 (10): transmit-line mirror (fff8b88e)`; new `bit 4 (10): clock shift off (fff8b88e), 0 = CLOCK TYPE B active in receive`.

`docs/notes/open_OG.md`: old `**Verdict: resolved. TI TLV320ADC3101, C.**`; new `**Verdict: resolved. TI TLV320ADC3100/3101 family, C; exact part I** (the ADC3100 fits every write too, `open_H1.md`).` `docs/writeup/03-main-subsystems.md` line 112: old `TI TLV320ADC3101 stereo ADC`; new `TI TLV320ADC3100/3101 stereo ADC (exact part **I**)`.

`docs/writeup/02-main-platform.md` line 12: old ``` `most likely **RX65N / RX651**, 144/145-pin (vector slots 17 and 46–48 are empty, and the missing-pin masks match)`; also drop the RX671 remark that follows in the same cell (RX671 also possible) ```; new `most likely **RX65N / RX651**, 144/145-pin (vector slots 17 and 46–48 are empty, and the missing-pin masks match)`.

`docs/notes/README.md`: add `| [`open_H1.md`](open_H1.md) | Board facts from public documents: connectors, pins, part leads |`.
