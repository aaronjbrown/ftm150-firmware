# Open questions

These are the firmware questions that are still open as of 2026-12-27. They come from the project hand-off (§1, the decompiler items, and §2.6, the firmware items) and from the open-question sections of the notes in `docs/notes/`. Each question becomes a GitHub issue with the label in its heading line: `main`, `sub` or `decompiler`.

Tags: **C** = confirmed in code or data, **I** = inferred. Addresses are `MAIN fff…` or `SUB ffe…`. RAM and EEPROM addresses carry their program name.

Each note in `docs/notes/` also ends with its own list of smaller open questions. The questions below are the ones that block a headline answer or affect many names.

Numbers are stable: a resolved question keeps its number in the table at the end, and new ones are added after the last.

Contents:

| # | Question | Label |
|---|---|---|
| 13 | [The PC-command set on hardware](#13-the-pc-command-set-on-hardware) | main |
| 19 | [Every name tagged I](#19-every-name-tagged-i) | main, sub |
| 20 | [Board-level facts the firmware cannot show](#20-board-level-facts-the-firmware-cannot-show) | main, sub |
| 23 | [A downward memory scan with no eligible channel](#23-a-downward-memory-scan-with-no-eligible-channel) | main |
| 28 | [Likely firmware bugs to confirm on a radio](#28-likely-firmware-bugs-to-confirm-on-a-radio) | main, sub |
| | [Resolved questions](#resolved-questions) | |

---

## 13. The PC-command set on hardware

Label: `main`

- **Addresses:** the PC-command handler table `g_pccmd_handler_tbl` `MAIN fff85d0c` (31 entries).
- **Known:** all 31 handlers, the framing and the entry gate are documented from the code (**C**, `notes/open_OJ.md`; summary in `writeup/05-main-sub-link.md` §5.7). `0xF1` has no address check and `0xF4` checks only its start address (**C**).
- **Settled from code:** the registers give 9615 bit/s, that is 9600, with a 16 MHz crystal (crystal **I**). `0xFB` turns off FM modulation for the next transmission. `0xFD` selects the receive setting S, S-DX or ASP (`notes/open_OM.md`).
- **Unknown:** the EEPROM page size. MAIN's own writes need at least 256 bytes; if it is exactly 256, a `0xF4` write starting at `0x4C1`–`0x4FF` wraps into `0x400` (**I**). PA.2 raises the RF amplifier gain (Super DX) and PB.7 is low when the optional SPU-1 board is fitted (`notes/open_H1.md`).
- **Approach:** listen for the `0x20` probe byte at power-up to confirm the speed, which needs no reply and changes nothing. Read the EEPROM marking for the page size. Do not test the write commands on a radio whose alignment block has not been saved.

## 19. Every name tagged I

Label: `main`, `sub`

- **Known:** every range and variable table has been reviewed, and 21 names are still tagged `I`. The peripheral registers are settled against the Renesas manuals (`notes/open_H3.md`) and the fan and DATA jack functions against the Yaesu manuals (`notes/open_H1.md`).
- **MAIN (11):** `dial_evt_393fd_handler`, `bt_evt6_set_vox_latch` and nine RAM cells have no setter, reader or meaning in this version.
- **SUB (10):** all in code or data that nothing uses: `rt_lowlvl_lseek`, three emptied flash driver stubs, four spare lock stubs and two copies of a file name template (`notes/open_G1.md`, `notes/open_G3.md`).
- **Approach:** another firmware version that uses them. Nothing more can be shown from V01.03 and V01.02.

## 20. Board-level facts the firmware cannot show

Label: `main`, `sub`

- **Known from the manuals:** PORTB.6 is the EXT SP jack switch, PORT7.5 is PKS and PE3 is PK SQL of the DATA jack, PORTA.3 is the fan; PD3 and PD6 select the transmit audio source and P62/P64 the 9600 bps path; SUB P62/P63 set the display colour, PC5 the PMG key light, P34 the clock shift, P54 and P83 the microphone. The radio has no USB connector (**C** by function, no board trace seen, `notes/open_H1.md`).
- **Unknown:** the exact MAIN part number (RX65N/RX651 register map; the sibling FTM-500D is listed with an R5F5651CDDFB, **I**), the audio ADC (TLV320ADC3100 or ADC3101, **I**) and the EEPROM; the circuit between PC0 and the DC input; whether SUB's USB pins reach test pads.
- **Approach:** read the chip markings and trace the board, or use the service manual. See `notes/open_OE.md`, `open_OG.md`, `open_OI.md` and `open_QT.md`. `notes/open_H1.md` lists what public documents show; no public schematic was found.

## 23. A downward memory scan with no eligible channel

Label: `main`

- **Known:** in `mem_step_next_used` `MAIN fffa4251` an upward search gives up after 2000 tries, but the downward loop has no limit while a scan runs (**C**). With no eligible channel it would never end, and the firmware does not refresh a watchdog (`notes/open_OE.md`). A scan cannot start with an empty list, and the reload at start-up stops one, so the radio should not hang again after the supply was removed (**C**, `notes/open_H2.md`).
- **Known:** the memory recall list on the other band does not check for a running scan. A confirmed long press of V/M there clears the M-GRP bit of the selected channel, which can empty a running M-GRP scan (each step **C**, the whole sequence **I**, `notes/open_OL.md`).
- **Unknown:** whether the radio really hangs.
- **Approach:** the steps are in `notes/open_H2.md` §10. The test is not recommended: recovery needs the supply to be removed.

## 28. Likely firmware bugs to confirm on a radio

Label: `main`, `sub`

Read from the code (**C**) and checked a second time (`notes/open_H2.md`, with test steps); the effect on a real radio is **I**.

- **Failed close shown as "Completed":** `bk_check_link_abort` `MAIN fffad896` does not set the error flag for the closing step of a backup, and SUB ignores the result of `fclose` (`notes/open_OM.md`). The data was already synced after each write, so the file is normally complete.
- **Card removed while "Saving..." is shown:** if this happens between two writes, the loop at `MAIN fffb3ecb` may never end, and only removing the supply helps (`notes/open_H2.md`). The restore loop at `MAIN fffb4053` has the same two exits. Do not test this.
- **Oldest backup lost first:** with ten backups of the same type (ALL, MEM or SYS) on the card, the oldest of that type is deleted when the new file is opened, so it is lost if the card is pulled or the power fails after that (`notes/open_OM.md`, `notes/open_H2.md`).
- **Second FAT not updated:** normal writes to the card update only the first FAT (`notes/open_QSD.md`).
- **8.33 kHz steps:** stepping down in `vfo_step_freq` `MAIN fff873ae` overwrites the code rounded to the grid. `vfo_align_to_step` `MAIN fff875bc` repairs this for the VFO, except that a fast turn can land one channel too low (120.0333 down by 2 gives 120.0083). The band scope skips the repair, so its sweep is up to 5 kHz off (`notes/open_H2.md`).
- **Dual receive:** `dual_rx_hold_key_filter` `MAIN fff9e4ac` always raises band A's event, so mic UP/DWN does not end a hold on band B. `dual_rx_check_home` `MAIN fffa1cea` writes the flags of `0x30504` into `0x30503`, so each look at Home cancels the 1 MHz and 10-channel steps (`notes/open_QC.md`, `notes/open_H2.md`).
- **PMG level bars:** `pmg_levels_restore` `MAIN fff9f2ff` reads the start index of the other band when band B is the main band, so the bars are blank or misplaced until the next sweep (`notes/open_QC.md`, `notes/open_H2.md`).
- **Bluetooth command wait without a timeout:** the timeout of `g_bt_at_wait` (`bt_at_wait_tick` `SUB ffe6f7ce`) is not called, so a lost answer to AT+SCAN=0 blocks connecting by address, module reset and a further search stop until any later OK or ERROR (`notes/open_G6.md`).

## Resolved questions

**C** unless marked otherwise. The evidence is in the linked note.

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Unreachable-block warnings in MAIN dispatchers | The code waits on a variable that an interrupt changes. The rebuild now marks it volatile (`firmware.lock`), which clears 135 of 142 warnings. The other 7 hide nothing that can run. | [open_OD](notes/open_OD.md) |
| 2 | SUB functions that show `in_stack_*` | Their prototypes lacked stack arguments; none was data. All 34 are fixed. One leftover: the only call of `sprintf` (in `bt_fmt_decimal` `SUB ffe6fd42`) is still shown without its stack arguments. | [open_OD](notes/open_OD.md) |
| 3 | Decompiler Parameter ID is off by default | A general Ghidra rule: only small PE programs get it by default. The RX Raw Binary loader turns it on. | [open_OD](notes/open_OD.md) |
| 4 | The R1 offset in `vfo_freq_out_of_range` | A byte offset into both band tables. The TX check uses `(region & 0xF)*3`, plus `0x30` for UHF. | [open_OH](notes/open_OH.md) |
| 5 | The physical source of IRQ14 | Pin PC0, the pin also read as `PIDRC.0`. No LVD register is used. The circuit behind the pin is question 20. | [open_OE](notes/open_OE.md) |
| 6 | The power-off paths at fff8f9ab and fffa4251 | Fail-safes for a memory search that finds no channel. | [open_OE](notes/open_OE.md) |
| 7 | The power-on key combinations | They arm the number codes, toggle cross-band repeat, and choose whether SETUP opens at the category screen. The key names (F+V/M, F+PMG, F+BAND) are **I**. | [open_OF](notes/open_OF.md) |
| 8 | The audio IC at I2C address 0x30 | A TI TLV320ADC3101-family stereo ADC for the transmit audio (exact part **I**). | [open_OG](notes/open_OG.md) |
| 9 | The PLL part number | Two TI LMX2571. | [open_OG](notes/open_OG.md) |
| 10 | The region nibble | It equals the destination code. Even codes have wide TX windows, odd codes narrow ones. The two variants of one region are (1,2), (3,4) … (13,14), selected by a strap on P21. Market names are **I**. | [open_OH](notes/open_OH.md) |
| 11 | The X-RPT banner | MAIN `0x39843` bit 6 is cross-band repeat: a signal on one band keys the other. | [open_OF](notes/open_OF.md) |
| 12 | The contents of the status frames | Every byte of frames A and B is mapped from both sides. | [open_OI](notes/open_OI.md) |
| 14 | The last unlabelled MAIN variables | One was a real table, `g_rf_path_handler_tbl` `MAIN fff85aa0`. The rest are false references. | [open_OK](notes/open_OK.md) |
| 15 | SUB→MAIN reply byte 0x41, bit 1 | Card full. SD backups never set it; question 21 says what the user sees instead. | [open_OK](notes/open_OK.md) |
| 16 | SUB SD states 4 and 5 | 5 = card ready. SUB V01.02 never sends 4. | [open_OK](notes/open_OK.md) |
| 17 | The USB vendor request 0xD1 | A complete but dormant PC-to-card file path. MAIN V01.03 never enables it. | [open_OK](notes/open_OK.md) |
| 18 | The last unlabelled SUB variables | All false or interior references. Another 1019 SUB ROM addresses are pointer targets only (glyph bitmaps) and are not named on purpose. | [open_OK](notes/open_OK.md) |
| 21 | A backup to a full SD card | The user sees "Error" for about 3 s, not "SD Card Full". A truncated file stays on the card but fails the index's size check, so it is not offered for restore. There is no free-space check. The card must be re-inserted, or the radio restarted, before SD functions work again. Not tried on a radio. | [open_OM](notes/open_OM.md) |
| 22 | Cross-band repeat and the external PTT | The external PTT still transmits: nothing on its path tests the mode bit. It uses the repeater audio path. Not tried on a radio. | [open_OL](notes/open_OL.md) |
| 24 | The CTCSS minimum-period check | It has no useful effect, but a wrong tone still fails the ±1 % check. At most, tone squelch drops out more easily on a noisy signal (**I**). | [open_OL](notes/open_OL.md) |
| 25 | Who clears 0x3984B bit 7 | The reset to defaults. A SETUP or ALL restore, a clone or a PC write can set or clear it for the next start. | [open_OL](notes/open_OL.md) |
| 26 | Dormant recorder and append paths in SUB | Confirmed: every start path begins with a job type (2, 5, 6), a folder number or a frame kind that MAIN V01.03 never sends. The recorder, the WAV player and the append stream never run with this firmware pair. The append stream also has no live data source in SUB (`notes/open_G6.md`). | [open_OM](notes/open_OM.md) |
| 27 | Code in SUB that Ghidra did not disassemble | 272 functions, 65 KB, that nothing calls: mostly unused parts of the file system library, plus a full SD card format and the producer side of the dormant append stream. MAIN had 47 (unused beeps, a 5 MHz dial step). All are named, and the rebuild creates them. | [open_G1](notes/open_G1.md), [G2](notes/open_G2.md), [G3](notes/open_G3.md), [G4](notes/open_G4.md), [G5](notes/open_G5.md), [G6](notes/open_G6.md), [G7](notes/open_G7.md) |
