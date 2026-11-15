# Open questions

These are the firmware questions that are still open as of 2026-11-15. They come from the project hand-off (§1, the
decompiler items, and §2.6, the firmware items) and from the open-question sections of the notes in `docs/notes/`. Each
question becomes a GitHub issue with the label in its heading line: `main`, `sub` or `decompiler`.

Tags: **C** = confirmed in code or data, **I** = inferred. Addresses are `MAIN fff…` or `SUB ffe…`. RAM and EEPROM
addresses carry their program name.

Each note in `docs/notes/` also ends with its own list of smaller open questions. The questions below are the ones that
block a headline answer or affect many names.

Contents:

| # | Question | Label |
|---|---|---|
| 1 | [Unreachable-block warnings in nine MAIN dispatchers](#1-unreachable-block-warnings-in-nine-main-dispatchers) | decompiler |
| 2 | [SUB functions that still show `in_stack_*` or `in_R15`](#2-sub-functions-that-still-show-in_stack_-or-in_r15) | decompiler |
| 3 | [Decompiler Parameter ID is off by default](#3-decompiler-parameter-id-is-off-by-default) | decompiler |
| 4 | [The lost R1 offset in `vfo_freq_out_of_range`](#4-the-lost-r1-offset-in-vfo_freq_out_of_range) | decompiler |
| 5 | [The physical source of IRQ14 (power fail)](#5-the-physical-source-of-irq14-power-fail) | main |
| 6 | [What triggers the power-off paths at fff8f9ab and fffa4251](#6-what-triggers-the-power-off-paths-at-fff8f9ab-and-fffa4251) | main |
| 7 | [The purpose of the power-on key combinations](#7-the-purpose-of-the-power-on-key-combinations) | main |
| 8 | [The audio IC at I2C address 0x30](#8-the-audio-ic-at-i2c-address-0x30) | main |
| 9 | [The PLL part number](#9-the-pll-part-number) | main |
| 10 | [The region nibble: jumper bits and wide/ham bit](#10-the-region-nibble-jumper-bits-and-wideham-bit) | main |
| 11 | [The X-RPT banner and the "single band" flag](#11-the-x-rpt-banner-and-the-single-band-flag) | main |
| 12 | [The contents of the status frames built at fffa7170 and fffa79fc](#12-the-contents-of-the-status-frames-built-at-fffa7170-and-fffa79fc) | main |
| 13 | [Most PC-command handlers](#13-most-pc-command-handlers) | main |
| 14 | [The last five unlabelled MAIN variables](#14-the-last-five-unlabelled-main-variables) | main |
| 15 | [SUB→MAIN reply byte 0x41, bit 1](#15-submain-reply-byte-0x41-bit-1) | sub |
| 16 | [SUB SD states 4 and 5](#16-sub-sd-states-4-and-5) | sub |
| 17 | [The USB vendor request 0xD1, end to end](#17-the-usb-vendor-request-0xd1-end-to-end) | sub |
| 18 | [The last 18 unlabelled SUB variables](#18-the-last-18-unlabelled-sub-variables) | sub |
| 19 | [Every name tagged I](#19-every-name-tagged-i) | main, sub |

---

## 1. Unreachable-block warnings in nine MAIN dispatchers

Label: `decompiler`

- **Addresses:** nine MAIN dispatcher functions, the `fffb3dae` family. `MAIN fffb3dae` is `bk_menu_backup`, a SET-menu
  handler.
- **Known:** with the fixed extension, MAIN still has 142 "Removing unreachable block" warnings (down from 625). All of
  them sit in these nine functions, on plain `CMP`/`BNE` over RAM bytes. No instruction-internal branches are involved
  (**C**, `notes/rx-extension/regression.md`). Nobody has looked into them yet.
- **Approach:** take one of the nine functions and compare the decompiler's output with the disassembly branch by
  branch. Check whether the compared RAM byte is typed as a constant (for example a `const` global or a read-only
  memory block), which would let the decompiler fold the branch away. Then check the SLEIGH flag semantics of the `CMP`
  form used. If it is a typing problem, fix it in `annotations/`; if it is a SLEIGH problem, it belongs in the
  extension fork.

## 2. SUB functions that still show `in_stack_*` or `in_R15`

Label: `decompiler`

- **Addresses:** 33 SUB functions with `in_stack_*` and 5 with `in_R15`. The list comes from `tools/regress/bundle_metrics.py`
  run on the SUB bundle.
- **Known:** the fixed calling convention removed most of these artifacts (`in_stack_*` functions went from 158 to 33,
  `in_R15` from 1295 to 5). The rest are mostly tables decoded as code. That is a seeding issue, not a SLEIGH one
  (**I**, `notes/rx-extension/regression.md`).
- **Approach:** list the functions, then check each entry against the ROM pointer tables and the disassembly. Where a
  "function" is really data, remove it in `ghidra_scripts/FTM150SubFixups.java` (as was done for `SUB ffe3fd38`) and
  re-run the rebuild. Any that remain after that are real decompiler cases and go to the extension fork.

## 3. Decompiler Parameter ID is off by default

Label: `decompiler`

- **Known:** the `Decompiler Parameter ID` analyser is off by default for the `rx62t` languages.
  `ghidra_scripts/EnableParamId.java` turns it on for headless runs (**C**, hand-off §1).
- **Approach:** find out why the analyser is off by default for this processor (the language or `.pspec` settings in the
  extension fork). Decide whether the fork should turn it on, so that GUI imports get the same prototypes as the
  headless rebuild.

## 4. The lost R1 offset in `vfo_freq_out_of_range`

Label: `decompiler`

- **Addresses:** `vfo_freq_out_of_range` `MAIN fff88517`, called via `tx_freq_out_of_band` `MAIN fff884ba` (only for VFO
  bands 1 and 3). ROM tables `g_band_upper_freq_lut` `MAIN fff82390` and `g_band_lower_freq_lut` `MAIN fff823ff`.
- **Known:** the function checks a frequency against the ROM band tables. Its table offset arrives in R1, which the
  decompiler loses (it shows `in_R1`). So which entry it uses for the TX check is not known (**I**,
  `notes/main_rA.md`).
- **Approach:** read the disassembly of both callers and trace what they load into R1 before the call. Then fix the
  prototype in `annotations/main/main_rA.tsv` so that the decompiler keeps the argument.

## 5. The physical source of IRQ14 (power fail)

Label: `main`

- **Addresses:** `isr_irq14_power_fail` `MAIN fff8fd7a` (falling edge). It defers the save if the I2C bus is busy, then
  calls `ee_write_resume_block` `MAIN fff981e3`. Pin set-up is in `port_init` (PFS writes).
- **Known:** IRQ14 is the power-fail interrupt that triggers the write-back of the operating-state block, EE
  `0x80`–`0xFF` (**C**, `notes/settings_writeback.md`). The PFS writes suggest PC6/PC0 for IRQ13/14, but that comes from
  the RX65N pin tables, not from this board (**I**, `notes/main_core.md`). `PIDRC.0` (`MAIN 0x8C04C` bit 0) is read as
  "supply present" everywhere (**I**). The low-voltage detector (LVD) was not checked.
- **Approach:** decode the PFS value written for IRQ14 against the pin function table of the right RX part. Check
  whether any code touches the LVD registers. Board-level confirmation needs the service manual or a probe.

## 6. What triggers the power-off paths at fff8f9ab and fffa4251

Label: `main`

- **Addresses:** callers of `pwr_off_sequence` `MAIN fff90e73` at `MAIN fff8f9ab` and `MAIN fffa4251` (the second is
  in the scan code).
- **Known:** both set the mode to VFO, mark the state dirty and then power off (**I**). The likely trigger is a timer or
  a scan count (`MAIN 0x39A92` > 1999), but it has not been traced (`notes/settings_writeback.md`).
- **Approach:** find who writes the counter or timer that each path tests, and whether it maps to a menu setting such as
  an auto power-off timer. Then name the two paths.

## 7. The purpose of the power-on key combinations

Label: `main`

- **Addresses:** `boot_scan_poweron_keys` `MAIN fff9038c`, `boot_key_toggle_band_mode` `MAIN fff9048d` (EE `0xE9` bits
  5/6 together with `MAIN 0x39843` bit 6), `boot_key_toggle_fb_bit6` `MAIN fff90529` (EE `0xFB` bit 6). They run only
  when `MAIN 0x393CC` bit 1 is set.
- **Known:** the code paths and the bits they toggle are known (**C**). What each combination means to the user is not.
  `pccmd_probe_at_boot` `MAIN fff90555` may force region `0x30` on a `'0'` reply (**I**). See
  `notes/settings_writeback.md` §7 and the boot sequence diagram there.
- **Approach:** decode which keys each combination tests (key codes from the SUB front-panel report). Then match the
  toggled bits to the SET-menu items that read them (`notes/main_types.md`). The radio's manual may name the
  combinations.

## 8. The audio IC at I2C address 0x30

Label: `main`

- **Addresses:** bit-banged I2C driver `MAIN fff9a610`–`fff9a944` (SDA = P67, SCL = P61), `aic_write_reg(reg, val)`.
  Initialisation in `MAIN fff8af36`. Register `0x1A` comes from ROM `MAIN fff806ba` indexed by EE block 2 byte `0x2F`
  (`g_aic_reg1a_cal_tbl`); register `0x34` is switched between `0x0C` and `0x0D`.
- **Known:** the chip is an audio IC on MAIN's second bit-banged I2C bus (**C**). Its identity is unknown
  (`notes/main_rC.md`, `notes/main_vMB.md`).
- **Approach:** collect every register address and value written to it, then compare that register map with the
  datasheets of candidate audio codecs and processors. If `0x30` is the 8-bit address byte (as `0xA0` is for the
  EEPROM), the 7-bit address is `0x18`. A board photo would settle it.

## 9. The PLL part number

Label: `main`

- **Addresses:** the two bit-banged PLL drivers in MAIN range A (`MAIN fff86718`–`fff8ffff`, see `notes/main_rA.md`).
- **Known:** MAIN drives two PLLs over bit-banged serial lines. The register layout looks like a TI LMX2571, but that is
  a guess (**I**).
- **Approach:** list the register words written at init and per frequency change. Check them against the LMX2571 map
  (register numbers, field widths, the order of the writes). If they do not fit, try other fractional-N synthesisers
  with a similar serial interface.

## 10. The region nibble: jumper bits and wide/ham bit

Label: `main`

- **Addresses:** the band tables `g_band_upper_freq_lut` `MAIN fff82390` and `g_band_lower_freq_lut` `MAIN fff823ff`.
  The destination code is EE `0x47D`, mapped by ROM `MAIN fff808c4` to the region byte at EE `0xA0`.
- **Known:** the firmware indexes the tables by the region low nibble (0–15). The ROM bytes are **C**. The reading that
  bits 1–3 are the region jumper and bit 0 selects wide (even) or ham (odd) TX ranges is the author's interpretation
  (**I**, `notes/main_rA.md`).
- **Approach:** find every reader of the region byte and check whether any of them tests bit 0 on its own or masks
  bits 1–3. Also trace how the jumper strap (`MAIN 0x8C042`) becomes the destination code at boot
  (`boot_read_dest_code` `MAIN fff99302`).

## 11. The X-RPT banner and the "single band" flag

Label: `main`

- **Addresses:** SUB banner bitmap `SUB ffe3d324` ("X-RPT"), selected when `SUB 0xB03A` = 4 by the status-banner code
  at `SUB ffe7ce39`. MAIN sets it from frame-B flag bit 6, which is `MAIN 0x39843` bit 6, `BAND_FLAG1_SINGLE_BAND` in
  `annotations/main/main_types.spec`. `boot_key_toggle_band_mode` `MAIN fff9048d` toggles it with a power-on key
  combination.
- **Known:** the other three banners read M-ADJ, A-ADJ and FCTRY (**C**). Because the banner literally reads "X-RPT",
  the mode is very likely cross-band repeat, not "single band" (**I**, `notes/open_OB.md`).
- **Approach:** find what else bit 6 changes in MAIN (audio routing, PTT handling, band B behaviour). If it routes band
  A RX audio to band B TX, rename the flag and the toggle function and update the comment in `main_types.spec`.

## 12. The contents of the status frames built at fffa7170 and fffa79fc

Label: `main`

- **Addresses:** builders of the SCI6 status frames A (`MAIN fffa7170`, sources `MAIN 0x36AA0`/`0x36C44`) and B
  (`MAIN fffa79fc`, sources `MAIN 0x36B68`/`0x36D0C`). `MAIN fffa6a53` copies 0xDC bytes per frame.
- **Known:** SUB renders the LCD from these frames and diffs them to redraw (**C**). The frame layout is known in part:
  bytes 0..0x85 and 0xBE..0xC6 (radio and UI state) are not analysed (`notes/link_protocol.md` §7,
  `notes/main_rD.md`, `notes/sub_vSB.md`).
- **Approach:** walk each builder and record which RAM variable goes to which byte. On the SUB side, check which
  renderer reads each byte. Then add a byte table to `notes/link_protocol.md`.

## 13. Most PC-command handlers

Label: `main`

- **Addresses:** the PC-command handler table `g_pccmd_handler_tbl` `MAIN fff85d0c` (31 entries). The raw EEPROM poke is
  PC command `0xF4` at `MAIN fffad635`.
- **Known:** the handlers are named `pccmd_XX_handler` by command byte. Only a few are understood. The raw EEPROM poke
  refuses start addresses `0x400`–`0x47F` (**C**), but the 2-byte poke `0xF1` (`MAIN fffad4e8`) has no address check and can write the identity block (**I**, static reading; worth confirming on a radio). The raw peek and poke (`MAIN fffad415`, `MAIN fffad4e8`) end with
  `i2c_stop` rather than `ee_stop_finish` (**C**, `notes/settings_memory_map.md`).
- **Approach:** go through the table one handler at a time: what it parses from the SCI1 frame, what it reads or writes,
  what it replies. Rename the handlers in a new topic table, e.g. `annotations/main/main_pccmd.tsv` (not created yet), rather than in the range
  tables.

## 14. The last five unlabelled MAIN variables

Label: `main`

- **Known:** after the variable and open-item passes, five real MAIN variables are still unlabelled (hand-off §2.6).
- **Approach:** regenerate the list with `ghidra_scripts/FTM150Unlabelled.java` and
  `tools/unlabelled_classify.py`, keep the rows classed `real`, and name them following `agents/variable-brief.md`.

## 15. SUB→MAIN reply byte 0x41, bit 1

Label: `sub`

- **Addresses:** reply byte `0x41` is SUB `[0x9640]` (SD flags), copied by MAIN into `MAIN 0x395C2` (via `MAIN 0x37199`).
  Built by `link_build_reply` `SUB ffe41051`.
- **Known:** the byte carries SD flags (**C**, `notes/link_protocol.md`). The meaning of bit 1 is unknown.
- **Approach:** find the writers of bit 1 of `SUB 0x9640` and the MAIN readers of bit 1 of `MAIN 0x395C2`.

## 16. SUB SD states 4 and 5

Label: `sub`

- **Addresses:** SUB `g_sd_state` `0x963F`, sent in reply byte `0x40`. MAIN follows it in `link_sm_poll` and
  `link_wait_sub_ready` (link-state table `MAIN fff85cc8`).
- **Known:** state 5 is set after `sd_index_rebuild` (`SUB ffe6667b`) succeeds on the card-mount edge; state 1 is set on
  failure or removal. MAIN goes to link state 4 when SUB reports 4, and starts the `$Index` read when SUB reports 5
  (**C**, `notes/open_OB.md`). Which SUB code sets state 4, and what 4 means on the SUB side, is still open.
- **Approach:** list every write of `SUB 0x963F` with its value. For 4, read the surrounding `sd_task` (`SUB ffe6b412`)
  code to see which card or job condition it reports.

## 17. The USB vendor request 0xD1, end to end

Label: `sub`

- **Addresses:** USB0 device code `SUB ffe70cf1`–`ffe7195f`; vendor requests `0xD1`–`0xD4`. Callbacks `SUB ffe41728`
  and `SUB ffe4173e`. Receive buffer in external RAM `0x070E1000` (up to `0x19000` bytes), length in `SUB 0x5A1D8`.
- **Known:** request `0xD1` is accepted only when `SUB 0xAB17` = 1, which MAIN sets via `usb_set_report_level` bit 6.
  It arms a bulk-OUT transfer into the buffer, and `0xD2` ends it and calls back `ffe4173e` (**C**,
  `notes/sub_rS2.md`). The buffer is the one that SD op `0x12` writes to a file (**C**), so this may be a PC→card path,
  but the whole flow is **I**.
- **Approach:** follow `ffe4173e` to see what it queues. Check whether MAIN then sends SD op `0x12` and with which file
  name. Find out which MAIN code sets bit 6 of the report level.

## 18. The last 18 unlabelled SUB variables

Label: `sub`

- **Known:** 18 real SUB variables are still unlabelled (hand-off §2.6). Another 1019 SUB ROM addresses are pointer
  targets only (glyph bitmaps) and are not named on purpose.
- **Approach:** as for question 14, with `sub` as the program.

## 19. Every name tagged I

Label: `main`, `sub`

- **Known:** every function in both images has a name, but about 30–60 % of the names in each range are tagged `I`
  (the worst are MAIN range A, 113 of 194, and range D, 115 of 195). An opaque function keeps a subsystem prefix and its
  address, for example `disp_s24_draw_icon_afc4b6`. Treat the `I` names as hypotheses.
- **Approach:** pick one subsystem at a time. Confirm or correct each `I` row from the code, and promote it to `C` in
  place with the evidence in the comment (`docs/contributing.md`).
