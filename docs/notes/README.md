# Evidence notes

These are the per-range and per-topic findings from the naming passes over both images. The write-up in
`docs/writeup/` cites them for the address-level detail. Each file keeps the name it had in the workspace, so the
links stay stable.

The notes are lightly cleaned copies. Private paths became repo paths, agent instructions and process wording were
removed or reworded, references to specific backup files became the generic `CLNFTM150nn`, and the owner's data was
removed. Everything else, including all evidence and addresses, is as written. Each file starts with a one-line header
that gives its scope and date.

Conventions:
- **C** or CONFIRMED = seen in code or data; **I** or INFERRED = reasoned. Some older files use the long words.
- "The text bundle" is the grep-friendly export that `tools/rebuild.py` writes to `work/bundle/<prog>/`
  (`decomp.c`, `disasm.asm`, `functions.tsv`, `globals.tsv`, `strings.tsv`).
- Names tables and type specs are in `annotations/main/` and `annotations/sub/`. A citation such as
  `annotations/sub/sub_rS2.tsv:75` points at a line in a table as it was when the note was written.
- "Work list" means one parallel naming job (see `agents/README.md`). Range jobs are A–F (MAIN) and S1–S7 (SUB).
  Variable jobs are MA–MC and SA–SE. Open-item jobs are OA–OM; the Q jobs reviewed names tagged `I`.
- "Review" or "integration" marks a correction made when the job results were cross-checked and applied.

Where notes disagree, the newest dated statement wins. The conflicts are listed in [`conflicts.md`](conflicts.md).

## MAIN

| File | Scope |
|---|---|
| [`main_core.md`](main_core.md) | startup, clocks, scheduler super-loop, vector table, helpers, peripherals |
| [`main_rA.md`](main_rA.md) | range A `fff86718`–`fff8ffff`: VFO and BCD frequency maths, band limits, PLLs, RF switching, band tasks |
| [`main_rB.md`](main_rB.md) | range B `fff90000`–`fff99fff`: boot, defaults, power, tones, keypads, meters, audio, EEPROM driver area |
| [`main_rC.md`](main_rC.md) | range C `fff9a000`–`fffa1fff`: two more I2C buses, key handling, direct entry, band scope, memory UI |
| [`main_rD.md`](main_rD.md) | range D `fffa2000`–`fffabfff`: UI event dispatch, scan, service adjust items, display frames for SUB |
| [`main_rE.md`](main_rE.md) | range E `fffae000`–`fffb3fff`: FVS-2 voice unit, Bluetooth via SUB, SET-menu navigation |
| [`main_rF.md`](main_rF.md) | range F `fffb4000`–end: the SET-menu handler tables, menu screens, CTCSS/DCS engine |
| [`main_types.md`](main_types.md) | data types: records, working state, flag bytes, structs |
| [`main_vMA.md`](main_vMA.md) | variables in RAM `0x30000`–`0x3FFFF`, low RAM and peripherals |
| [`main_vMB.md`](main_vMB.md) | ROM const tables `fff80100`–`fff82fff` |
| [`main_vMC.md`](main_vMC.md) | ROM const tables `fff83000`–`fff86317` |
| [`open_OA.md`](open_OA.md) | MAIN open items after the variable pass |
| [`open_OE.md`](open_OE.md) | MAIN IRQ14 source, part number, power-off callers, tick rates |
| [`open_OF.md`](open_OF.md) | power-on key combinations and cross-band repeat |
| [`open_OG.md`](open_OG.md) | the TX audio ADC and the two PLLs |
| [`open_OH.md`](open_OH.md) | band limits, region codes and the strap |
| [`open_OI.md`](open_OI.md) | byte tables of status frames A and B (both programs) |
| [`open_OJ.md`](open_OJ.md) | the 31 PC commands |
| [`open_QA.md`](open_QA.md) | review of the `I` names in range A |
| [`open_QD.md`](open_QD.md) | review of the `I` names in range D |
| [`open_QE.md`](open_QE.md) | review of the `I` names in range E and the settings table |
| [`open_QT.md`](open_QT.md) | timers, tick rates and state variables |
| [`open_QB.md`](open_QB.md) | review of the `I` names in range B |
| [`open_QC.md`](open_QC.md) | review of the `I` names in range C: dual receive, SUB BAND, PMG |
| [`open_QF.md`](open_QF.md) | review of the `I` names in range F, core, backup and settings: tone decoders |
| [`open_QG.md`](open_QG.md) | review of the remaining MAIN `I` names: variables, ranges A, D and E, GUI harvest |
| [`open_OL.md`](open_OL.md) | external PTT in cross-band repeat, downward scan, CTCSS minimum period, `0x3984B` bit 7 |
| [`open_OM.md`](open_OM.md) | full card during a backup, dormant recorder, PC-command details (both programs) |
| [`settings_memory_map.md`](settings_memory_map.md) | the settings EEPROM map (headline answer 1) |
| [`settings_writeback.md`](settings_writeback.md) | when settings are written back, and the boot load |
| [`link_protocol.md`](link_protocol.md) | the MAIN↔SUB SCI6 link, the backup stream, cable clone, PC commands |

## SUB

| File | Scope |
|---|---|
| [`sub_core.md`](sub_core.md) | range S7 `ffe8f000`–end: runtime routines, boot sequence, vector map, RX variant |
| [`sub_rS1.md`](sub_rS1.md) | range S1 `ffe00000`–`ffe66fff`: runtime and init, serial drivers, file system, SDHI, front panel |
| [`sub_rS2.md`](sub_rS2.md) | range S2 `ffe67000`–`ffe72fff`: SD jobs, voice recorder, soft timers, Bluetooth, USB, main loop |
| [`sub_rS3.md`](sub_rS3.md) – [`sub_rS6.md`](sub_rS6.md) | ranges S3–S6 `ffe73000`–`ffe8efff`: LCD renderers, clock, C library |
| [`sub_sd_writer.md`](sub_sd_writer.md) | the SD job layer, file system and SDHI host (headline answer 2) |
| [`sub_vSA.md`](sub_vSA.md) | variables in RAM below `0x8000` |
| [`sub_vSB.md`](sub_vSB.md) | variables in RAM `0x8000`–`0xBFFF` |
| [`sub_vSC.md`](sub_vSC.md) | variables in RAM `0xC000`–`0x7FFFF` and peripherals |
| [`sub_vSD.md`](sub_vSD.md) | const data `ffe30000`–`ffe3ffff` (fonts, glyphs, tables) |
| [`sub_vSE.md`](sub_vSE.md) | ROM const data outside `ffe30000`–`ffe3ffff` |
| [`open_OB.md`](open_OB.md), [`open_OC.md`](open_OC.md) | SUB open items after the variable pass |
| [`open_OD.md`](open_OD.md) | decompiler artefacts in both programs: volatile waits, stack arguments |
| [`open_OK.md`](open_OK.md) | SD states, card-full flag, the dormant USB path, last unlabelled variables |
| [`open_QS1.md`](open_QS1.md) | review of the `I` names in range S1 |
| [`open_QS2.md`](open_QS2.md) | review of the `I` names in range S2 |
| [`open_QS3.md`](open_QS3.md) | review of the `I` names in ranges S3 and S4: icons, redraw predicates |
| [`open_QS5.md`](open_QS5.md) | review of the `I` names in ranges S5 and S6 |
| [`open_QSD.md`](open_QSD.md) | review of the `I` names in the SD tables and range S7: FAT copies, journal |
| [`open_QSV.md`](open_QSV.md) | review of the SUB `I` variables; undisassembled gaps |
| [`open_G1.md`](open_G1.md) | uncalled SUB code before ffe480da: C library stdio, character file calls, CRC-16 |
| [`open_G2.md`](open_G2.md) | uncalled SUB code: UCS-2 open/rename/remove, volume check and repair, FAT copy |
| [`open_G3.md`](open_G3.md) | uncalled SUB code: UCS-2 paths, move, file times, file system shutdown |
| [`open_G4.md`](open_G4.md) | uncalled SUB code: the UCS-2 half of the file system calls |
| [`open_G5.md`](open_G5.md) | uncalled SUB code: file split, cluster insert, file concatenate |
| [`open_G6.md`](open_G6.md) | uncalled SUB code: full SD card format, append stream producer, Bluetooth timeout |
| [`open_G7.md`](open_G7.md) | uncalled MAIN code: beeps, 5 MHz dial step; delay times |
| [`open_H1.md`](open_H1.md) | board facts from public documents: connectors, pins, part leads |
| [`open_H2.md`](open_H2.md) | second check of the likely firmware bugs, with test steps for an owner |
| [`open_H3.md`](open_H3.md) | the last names tagged `I`: registers against the Renesas manuals |

## The RX Ghidra extension

| File | Scope |
|---|---|
| [`rx-extension/design.md`](rx-extension/design.md) | the SLEIGH and cspec gaps found, and the fix design |
| [`rx-extension/plan.md`](rx-extension/plan.md) | the implementation plan for the fixes |
| [`rx-extension/regression.md`](rx-extension/regression.md) | before/after numbers over both images |

## Rebuild checks

| File | Scope |
|---|---|
| [`equivalence.md`](equivalence.md) | a clean rebuild compared with the maintainer's projects, and the results with extension 0.3.0, 0.4.0 and 0.5.0 |
| [`conflicts.md`](conflicts.md) | where notes disagree, and which statement wins |

## Not here

The format-only files belong to the backup-format project (the ftm150-backup repo):
`main_backup_content.md`, `settings_menu_map.md` and the format spec `CLNFTM150nn_dat_format.md`. Some notes here still
cite them by name.

Open questions collected from these notes are in [`../open-questions.md`](../open-questions.md).
