# 8. How this was done: tooling, numbers and lessons

This chapter is for people who want to continue the work, or repeat it on another firmware. It records the pipeline, the decompiler fixes that made the results trustworthy, how the naming was parallelised, and what went wrong along the way.

## 8.1 The pipeline

```
.SFL  ──yaesu-sfl──▶  flash.bin / ghidra.bin  ──Ghidra headless──▶  analysed projects
                                                 (seed, analyse, orphans, signatures)
annotations/*.spec ──FTM150ApplyTypes──▶  typed projects
annotations/*.tsv  ──FTM150ApplyNames──▶  named projects  ──FTM150ExportBundle──▶  text bundle
```

- **Decoding.** The Node.js decoder in the `sparerib` project did not decode these files, but it showed the idea: the payload is S-record text under a repeating additive key. A new Python decoder was written for this project and grew key recovery, checksum verification and MAIN's code/data un-swapping ([chapter 1](01-firmware-files.md)). It now lives in the [`yaesu-sfl`](https://github.com/aaronjbrown/yaesu-sfl) repo (GPL-3.0-or-later).
- **Analysis.** Two headless passes per image: (1) import, seed and analyse; (2) create functions for unreferenced code (`RxOrphanFunctions`), fix signatures (`RxFixSignatures`) and export, both scripts from the extension. The extension's loader turns on Decompiler Parameter ID, which is off by default for this language.
- **Annotations as source.** Names, types and function-entry fixes are text in `annotations/`, applied by scripts. Names are written with source type `IMPORTED`, so re-runs update them but **never overwrite a name a person typed in the GUI**. Plate comments carry the `[C]`/`[I]` tag and the source table.
- **The text bundle.** `FTM150ExportBundle` writes grep-friendly files: `functions.tsv`, `decomp.c`, `disasm.asm`, `strings.tsv` and `globals.tsv`. Every function starts with a `//@@ FUNC <entry> <name>` marker. Most of the analysis, by people and by agents, was done on this bundle rather than in the GUI.

`tools/rebuild.py` runs the whole chain in one command; see [`../setup.md`](../setup.md) and [`../workflow.md`](../workflow.md).

## 8.2 Fixing the decompiler first

The RX processor module (Tim--- `rx-proc-ghidra`) decoded nearly every instruction, but its p-code semantics and calling convention had bugs that made the decompiler print **plausible but wrong C**: comparisons against truncated constants, phantom peripheral writes, inverted conditional moves, phantom arguments. For reverse engineering that is worse than an obvious failure. The guiding question for every fix was: *does the decompiler's C now mean what the CPU does?* Every encoding claim was checked against binutils' `rx-decode.opc`.

The fixes are in the fork: 18 commits, each green on the fork's own test suite (vector tests, both languages). The design, plan and regression numbers are in [`../notes/rx-extension/`](../notes/rx-extension/).

| Defect                                                               | Effect before the fix                                                        |
| -------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| register-register compares, masks and arithmetic truncated to a byte | wrong constants and masks (193 MAIN / 510 SUB functions use such operations) |
| `SCcnd.L` decoded as a memory store                                  | wrong boolean results, fake peripheral writes                                |
| R15 treated as an argument register                                  | a phantom 5th argument `in_R15` on SUB calls                                 |
| `RTSD #imm,Rd-Rd2` frame size computed from register values          | stack-depth artifacts                                                        |
| `SHAR` flags, `SUNTIL`/`SWHILE`, `XCHG` memory forms, `STNZ`/`STZ`   | various wrong semantics or decodes                                           |
| no big-endian-data language                                          | MAIN data read little-endian; fixed by `rx62t:BE:32:default` (`RX:BE` since 0.5.0) |

Whole-firmware regression, old module (MAIN loaded little-endian) against the fixed one: **C**

| Metric | MAIN old | MAIN new | SUB old | SUB new |
|---|---|---|---|---|
| functions | 1,762 | 1,761 | 1,574 | 1,595 |
| `in_R15` | 8 | 0 | 1,295 | 5 |
| all `in_*` / `unaff_*` artifacts | 23 | 10 | 4,163 | 334 |
| "Removing unreachable block" warnings | 625 | 142 | 655 | 36 |

MAIN's disassembly is identical (0 of 74,485 addresses differ). SUB differs at 3 addresses, all intended (`STNZ` → `STZ`). **C** One bogus MAIN function in the `FF` fill, seeded from the linker table, disappeared.

Settled later ([`../notes/open_OD.md`](../notes/open_OD.md)): 135 of the 142 unreachable-block warnings came from seven MAIN functions that wait on a timer byte changed by an interrupt, so `decomp.c` stopped at the wait. The rebuild now marks such variables volatile (`FTM150SetVolatile.java`), which leaves 7 warnings in MAIN and 29 in SUB. **C** SUB's remaining `in_stack_*` came from prototypes without their stack arguments; with those added, none is left. **C**

**Later: the un-swap moved into the extension.** Version 0.3.0 of the fork (2026-11-20) added an *RX62T Raw Binary* loader that un-swaps a raw big-endian image during import, using the same kind of code/data classifier as the decoder. On MAIN V01.03 its result is byte-identical to the decoder's `ghidra.bin`. **C** The rebuild now imports both raw `flash.bin` images with it. 0.3.0 also added an *RX62T Platform Setup* analyzer for the reset entry, vector tables and pointer tables. It laid each pointer run as one array, and annotations that typed the first entry of a run then cleared the rest, losing 52 MAIN and 13 SUB references; it also found no vector tables in MAIN, whose blocks are split before analysis, and sized EXTB one entry too long. Version 0.4.0 (2026-11-22) fixed all three: pointer runs one pointer per slot, vector tables found across blocks, EXTB 31 entries. The rebuild runs it, and keeps every reference of the 0.2.0 rebuild ([`../notes/equivalence.md`](../notes/equivalence.md#rebuild-with-extension-040)). **C** The 0.4.0 release (2026-11-23) also took over the vector slot labels and the functions at code-pointer targets, so the seed scripts now keep only the FTM-150 block layout and labels. The regression numbers above predate 0.3.0.

**Later: converged with upstream.** Version 0.5.0 of the fork (2026-12-20) follows upstream (redballoonsecurity/rx-proc-ghidra), which had meanwhile added RXv3 and its own big-endian languages. It takes upstream's language IDs (`RX:BE:32:RXv3` for MAIN, `RX:LE:32:RXv2` for SUB), its separate C/Z/S/O flag registers and its indirect-branch `JMP Rn`, and ports this fork's SLEIGH fixes onto upstream's instruction file. Upstream's `RX:BE` languages fetch the instruction byte at address A from A ^ 3, so big-endian images load exactly as stored: the classifier and the un-swap are gone, and the MAIN project now holds `flash.bin` byte for byte. The loader and analyzer were renamed *RX Raw Binary* and *RX Platform Setup*. A clean rebuild gives the same functions, names, types and CheckTypes results as with 0.4.0; 16 of about 85,000 references differ, all inferred from tracked register values, and most decompiler differences are in how 8- and 16-bit register pieces are shown ([`../notes/equivalence.md`](../notes/equivalence.md#rebuild-with-extension-050)). **C** Projects made with the `rx62t:` languages cannot be opened by 0.5.0 and are rebuilt.

**Practical consequence.** Anything concluded from an older, unfixed export that rests on register compares, masks, booleans or 5+-argument calls must be re-checked. The notes in this repo were made with the fixed module.

## 8.3 Parallel naming with agents

All naming was done by **many agents in parallel, each with an explicit ownership boundary**, followed by a single writer that applied the results. The briefs are in [`../../agents/`](../../agents/).

| Round      | Agents                    | Boundary                                       | Output                                 |
| ---------- | ------------------------- | ---------------------------------------------- | -------------------------------------- |
| topics     | one per topic             | core, EEPROM, settings, backup/link, SD writer | topic tables and findings              |
| ranges     | 13 (MAIN A–F, SUB S1–S7)  | an address range each                          | every remaining `FUN_` named           |
| variables  | 8 (MAIN MA–MC, SUB SA–SE) | a RAM or ROM window each                       | `DAT_`/`PTR_` names and type fragments |
| open items | 3 (OA, OB, OC)            | a list of questions each                       | answers, new rows, type fixes          |

**The rules that made it work:**

- Agents read **only the text bundle**, never the Ghidra projects, and emit TSV rows. Exactly one writer applies them, with Ghidra closed.
- Each agent has an explicit boundary (a topic or an address range) and must not name anything outside it.
- Agents **append results incrementally**. A usage limit once stopped all 13 range agents before any of them had written anything; incremental output is cheap insurance.
- `tools/names_check.py` catches malformed rows, non-entry addresses and clashes between tables. Clashes are settled by reading the disassembly; the losing row is kept as `#dup-resolved` and its text survives in the winner's comment.

The result, as of 2026-11-15: **C**

| | MAIN | SUB |
|---|---|---|
| functions named | 1,762 of 1,762 | 1,595 of 1,595 |
| with prototypes | 1,064 | 841 |
| globals and registers named | ~540 | ~510 (355 of them Renesas peripheral registers) |
| real unlabelled variables, before → after the variable round | 666 → 14 | 1,908 → 90 |
| … after the open-items round | 5 | 18 |
| … regenerated with extension 0.5.0, then settled (2026-12) | 6 → 0 | 3 → 0 |
| typed rows matching the project (`FTM150CheckTypes`) | 913 / 913 | 1,119 / 1,119 |

Another 1,019 SUB ROM addresses are pointer targets inside glyph bitmaps and are deliberately left unnamed.

**Quality.** 30–60 % of function names per range are `I`. The agents aimed for full coverage, so an opaque function gets a subsystem prefix and its address rather than a guess. A cross-check caught real factual errors, for example:

- MAIN fff90555 is a PC/SCI1 probe, not a handshake with SUB;
- SUB ffe7347a is a one-shot timer ISR, not a periodic tick;
- SUB ffe43ca1 enters deep standby; it does not set up pins;
- a restore does **not** carry over RF alignment.

Expect such errors at boundaries (ISRs, power functions, RAM mirrors), and verify disputed roles in the disassembly.

## 8.4 Lessons and gotchas

**Ghidra and Flatpak**

- Flatpak Ghidra cannot see `/tmp`. Everything passed to headless scripts must be under `$HOME`, and project paths must have no `.`-prefixed elements.
- Run headless with `JAVA_TOOL_OPTIONS=-XX:-UsePerfData` while a GUI is open, or a JVM lock warning lands on stdout.
- **One writer per project.** Check for a running Ghidra (`ps -eo args | grep '[g]hidraRun'`; `pgrep -f ghidra` matches its own command line) and for `*.lock` files before any write.
- To test a modified extension without touching the installed one, pass `-Dapplication.settingsdir=<dir>/config`. `XDG_CONFIG_HOME` does not work under Flatpak.
- **Never keep an extension backup inside the extension.** Ghidra loads every `.ldefs` under `data/`, so a backup copy there redefined `rx62t:LE` (as the language was then called) and the old, unfixed language could win.

**Reading this firmware**

- MAIN `0x3017C`–`0x30187` are compiler temporaries, not globals. `g_band_ofs` is the dword at `0x30188`; its low byte `0x3018B` is the per-band offset.
- The decompiler hides many return values in SUB's FS code (functions shown as `void` that return in R1), and in MAIN range D it sometimes drops a `return` after an `if`. Check the disassembly when control flow or a return value matters.
- MAIN LCD text is sometimes ASCII − 0x1D, and menu strings are drawn by index. Search for file names and magic values instead.
- Firmware-only evidence is not radio testing. A **C** here means "seen in code or data", not "tested on a radio".

Evidence: [../notes/rx-extension/regression.md](../notes/rx-extension/regression.md), [../notes/rx-extension/design.md](../notes/rx-extension/design.md), [../notes/README.md](../notes/README.md) ·
Open questions: [../open-questions.md](../open-questions.md) #2 (what is left of the decompiler items)
