# Equivalence of a clean rebuild with the maintainer's projects

Final result on 2026-11-15: MAIN has **2 differences** and SUB has **none**. Both MAIN differences are intended: two MAIN comments name specific backup files, and this repo makes those names generic. They no longer matter: the maintainer now works from a clean rebuild, so the projects that held the specific names have been retired.

Functions, names, prototypes, labels, data types, program types and every other plate comment match.

This result was measured with the RX extension from before 0.3.0. The rebuild now uses the extension's loader and platform analyzer, from the 0.5.0 release. [Rebuild with extension 0.4.0](#rebuild-with-extension-040) checks that moving to them loses nothing, and [Rebuild with extension 0.5.0](#rebuild-with-extension-050) compares 0.5.0 with 0.4.0.

## How it was measured

1. A read-only reference export of the maintainer's projects (`FTM150ExportState`, `-readOnly`, with Ghidra closed and no `.lock` files). It is private and is never committed.
2. A clean rebuild from this repo: `python3 -I tools/rebuild.py --work ~/ftm150-rebuild --flatpak --force`. This runs every step for both programs, and its `export` step writes `state/<prog>_state.tsv`.
3. `python3 -I tools/rebuild.py --compare <reference dir> --work ~/ftm150-rebuild`. This compares function entries, names, prototypes and bodies; labels, including function-local ones; defined data (type and length); plate-comment text; and the program's data types (a hash of each layout, and the size). Source types are not compared: a rebuilt name is `IMPORTED`, while the same name typed in the GUI is `USER_DEFINED`.

The compare ignores one thing: plate-comment lines that FTM150ApplyNames wrote from a `*_gui_*` harvest table (29 MAIN lines). They carry the `[I] harvested from GUI <date>` text that the harvest rows need, and the reference holds the same items with no plate. Every other plate line is compared exactly.

## What matches

| | MAIN | SUB |
|---|---|---|
| Functions (entry, name, prototype, body) | 1,761 / 1,761 | 1,597 / 1,597 |
| Labels (global and function-local) | all | all |
| Defined data (type, length) | all | all |
| Program data types (identical layout) | 79 / 79 | 27 / 27 |
| `FTM150CheckTypes` typed rows | 940 match, 0 mismatches | 1,192 match, 0 mismatches |
| Plate comments | all but the 2 intended | all |

`FTM150ApplyFunctions` in the clean rebuild: MAIN created 0, rebounded 0, unchanged 1,761. SUB created 4, rebounded 0, unchanged 1,593. A second run creates and rebounds nothing.

Two `FTM150ApplyTypes` problems are expected in the log on a clean rebuild: `main_types.spec` uses `sql_mode_word_t` and `pmg_entry_t` before `main_gui_types.spec` defines them. `main_gui_types.spec` then sets that field and retypes that data, so the end result is correct.

## Remaining differences

| Program | Count | What | Cause | Status |
|---|---|---|---|---|
| MAIN | 2 | Plate text at 38152 and fff83a9e | The backup file names in these two comments were made generic for publication (`CLNFTM150nn`) | Intended |

## Stale plates removed from the maintainer's projects

Eight plate comments existed only in the maintainer's projects: MAIN fff81b3c, fff84fe0 and fff85bf0, and SUB ffe37494, ffe379d4, ffe37c74, ffe3c238 and ffe3c2bc. Later `delabel` lines in `main_merge.spec`, `main_types.spec` and `sub_merge.spec` (open_OB item 1) had moved or removed the items they described (for example `g_beep_seq_ptrs` moved to fff85bf4), and ApplyNames never removes a comment at an address it no longer writes.

The maintainer removed them from the projects on 2026-11-15 with a one-off script (`-readOnly` dry run first, which found exactly those 8 comments; then 3 removed in MAIN and 5 in SUB, from a backup, Ghidra closed), then exported the reference again and compared, giving the result above.

## History of the result

| Stage | MAIN | SUB |
|---|---|---|
| First clean rebuild | 65 | 8 |
| ApplyTypes `relabel`/`unfunc` work on a clean project; `retype fff823ff`; harvest keeps the types of relabel targets | 47 | 5 |
| `main_gui_types.spec`: the nine GUI-only types, `vfo_working_t.sql_mode_word` and the 15 retypes that use them | 10 | 5 |
| `local` rows for the five function-local labels | 5 | 5 |
| The 8 stale plates deleted in the maintainer's projects | 2 | 0 |

Pipeline faults fixed along the way:

- **`relabel` chains.** `FTM150ApplyTypes` renamed only when the current name was the expected old name, which existed only in the maintainer's project. Now `relabel` also names an address that has only a default name.
- **`unfunc`.** It removed a function only under its old project name. Now it also removes a function at that address that still has a default or analysis name.
- **MAIN fff823ff.** Analysis puts a pointer at fff82401, so `bcd_freq_t[37]` did not fit. `main_merge.spec` now retypes the address.

## Harvest

`annotations/main/main_gui_harvest.tsv` has 29 rows: 3 function prototypes, 21 globals and 5 local labels. `annotations/sub/sub_gui_harvest.tsv` has 0 rows.

## Rebuild with extension 0.3.0

On 2026-11-21 three clean rebuilds were made with rx-proc-ghidra 0.3.0 (loader jar installed) and compared with a clean rebuild from 2026-11-18 made with the 0.2.0 extension, with no changes to the annotations, scripts or tools in between. Besides `--compare`, a read-only script listed every memory reference in each program of B and C, and the lists were compared with the 0.2.0 rebuild's. A was compared with `--compare` only.

| Rebuild | Import | MAIN | SUB |
|---|---|---|---|
| A | MAIN `ghidra.bin`, SUB `flash.bin`, Ghidra's *Raw Binary* loader, Platform Setup analyzer on | data as B; extra label `__reset_vector` instead of `reset` | data as B; extra labels `reset`, `INTB`, `EXTB`, `__reset_vector` |
| B | both `flash.bin` with *RX62T Raw Binary*, analyzer on | 52 pointer data items and their 52 references lost; extra label `reset` at fff80000 | 1,756 single pointers merged into 5 `pointer[N]` arrays, plus 1 new array; 13 references lost, 1 gained; extra labels `reset`, `INTB`, `EXTB` |
| C (used until 0.4.0) | both `flash.bin` with *RX62T Raw Binary*, analyzer off (`DisableRxPlatformSetup.java`) | 1 extra label, `reset` at fff80000 | 1 extra label, `reset` at ffe00000 |

In every rebuild, functions (entry, name, prototype, body), program data types and `FTM150CheckTypes` (MAIN 940, SUB 1,192 match, 0 mismatches) were the same as with 0.2.0. Rebuild C also has the same defined data, plate comments and all 45,012 MAIN and 39,647 SUB references. Its one difference per program is the loader's entry label `reset` at the image base, a second label beside `reset_entry`. **C**

The losses in A and B come from the *RX62T Platform Setup* analyzer. It lays each run of in-image pointers as one array. An annotation that types the first entry of such a run then clears the whole array: MAIN `g_beep_seq_ptrs` (fff85bf4, 53 entries) kept 1 of its 53 references, and in SUB the pointers after `g_hex_digits_uc_ptr` (ffe36fa4) and `g_sd_index_file_name_ptr` (ffe37460) lost theirs. The seed scripts lay one pointer per entry, which an annotation on the first entry does not disturb. The `__reset_vector` label in A comes from the 0.3.0 pspec; Ghidra's *Raw Binary* loader creates it even though no memory exists at `FFFFFFFC`, and the extension's loader does not.

`--compare` with a rebuild as the reference also reports the 29 MAIN `*_gui_*` harvest plate lines as missing or changed, because it drops those lines only on the rebuild side. They were checked separately and are identical.

## Rebuild with extension 0.4.0

Version 0.4.0 of rx-proc-ghidra (2026-11-22) changed the *RX62T Platform Setup* analyzer: pointer runs one `pointer` per slot instead of one array, INTB/EXTB found from the reset entry across memory blocks, and EXTB sized 31 entries (ExtBase+00h to +78h, RXv2/RXv3 manuals §1.7.1). On 2026-11-22 two clean rebuilds were made with it installed and the analyzer on (`DisableRxPlatformSetup.java` removed), and compared with the same 2026-11-18 rebuild (0.2.0) as above, by `--compare` and by the reference census.

| Rebuild | Annotations | Result |
|---|---|---|
| D | unchanged | No reference lost (MAIN 45,012 of 45,012; SUB 39,647 of 39,647, plus 1). `FTM150ApplyNames` could not apply 4 MAIN rows, because they type data the analyzer had already laid as something else; `FTM150CheckTypes` reported those 4 as mismatches |
| E (adopted) | the 4 rows in `main_core.tsv` typed as the analyzer lays them: `int_vect_000` `pointer[256]`, `exc_vect_00` `pointer[31]`, `g_beep_seq_ptrs` and `g_section_addr_tbl` `pointer` | No reference lost, 0 `FTM150ApplyNames` problems, `FTM150CheckTypes` MAIN 940 / SUB 1,192 match with 0 mismatches |

In rebuild E, functions (entry, name, prototype, body) and the loaded bytes of both programs are identical to the 0.2.0 rebuild. **C** The remaining `--compare` differences are all in how data is shaped, not in what it is:

| Difference | MAIN | SUB |
|---|---|---|
| INTB and EXTB are one array each (`pointer[256]`, `pointer[31]`) instead of 256 and 31 single pointers; every `int_vect_NNN`/`exc_vect_NN` label is kept, inside the array | 285 entries | 285 entries |
| Single pointers typed `pointer` (the analyzer's type) instead of `undefined *` | 65 | 1,473 |
| New single pointer where the 0.2.0 rebuild had undefined bytes (`ffe3f8e8` → `ffe8ff24`, the first slot of a 9-pointer run), with its reference | 0 | 1 |
| Labels `INTB`, `EXTB` at the tables and `reset` at the image base (beside `reset_entry`) | 3 | 3 |

EXTB now stops at ExtBase+78h, so MAIN's `image_reset_ptr` (ffff9ff4, ExtBase+7Ch) stays a separate pointer as annotated.


### Seed work moved into the extension (0.4.0 release)

The 0.4.0 release of rx-proc-ghidra (2026-11-23; tested at fork commit `4aee296`) took over the vector slot labels (`int_vect_NNN`, `exc_vect_NN`), the slot pointers and handler functions, and the functions at code-pointer targets. The seed scripts now keep only the FTM-150 block layout, `RAM`/`PERIPH` and the labels `reset_entry`, `image_reset_ptr` and `image_checksum`, created with source `ANALYSIS`. The rebuild calls the extension's `RxFixSignatures` and `RxOrphanFunctions`. On 2026-11-25 a clean rebuild with this pipeline was compared with rebuild E by `--compare` and by the reference census (`FTM150RefCensus`, `comm -3`).

| Must match | MAIN | SUB |
|---|---|---|
| Functions (entry, name, prototype, body) | identical | identical |
| Memory references | identical, 45,012 | identical, 39,648 |
| Initialized-bytes hash | identical | identical |
| Program data types | identical | identical |
| `FTM150CheckTypes` | 940 match, 0 mismatches | 1,192 match, 0 mismatches |
| `FTM150ApplyNames` problems | 0 | 0 |

| Shape-only difference | MAIN | SUB |
|---|---|---|
| EXTB slot labels renamed `exc_vect_000`…`exc_vect_030` → `exc_vect_00`…`exc_vect_30` (the analyzer's names, as on MAIN) | 0 | 31 |
| ExtBase+7Ch labelled `image_reset_ptr` (holds the reset entry) instead of `exc_vect_031` | 0 | 1 |
| `ptr_table_FFF85AA0` label gone (the ROM table of `rf_path_select`; the notes cite it by address) | 1 | 0 |
| Label sources: slot labels `ANALYSIS`; seed labels `ANALYSIS` (`IMPORTED` where a table row names them) instead of `USER_DEFINED` (not compared by `--compare`) | all | all |
| EOL comments on the named EXTB slots, from the analyzer (not compared by `--compare`) | 6 | 6 |

`--compare` also lists the 29 known MAIN plate lines that come from `*_gui_*` harvest tables, as for E.

**The loader's own `RAM`/`PERIPH` blocks lost references, until a loader fix.** With the loader option *Add RX RAM and peripheral I/O blocks* on, the first version of this pipeline made about 4,700 fewer MAIN and 7,300 fewer SUB references, all from instruction operands. Ghidra turns its *Scalar Operand References* analyzer off by default when a program's minimum address is 0, and the loader's `RAM` block at 0 made it 0; blocks a pre-script adds come too late to change that default. The fork's loader now turns the analyzer on in that case (rx-proc-ghidra 0.4.0, 2026-11-25), and `rebuild.py` checks the installed jar for it. With the fix, a clean rebuild with the loader's blocks (and `-loader-rxMemoryMap false` dropped from `firmware.lock`) matches rebuild E exactly: 45,012 MAIN and 39,648 SUB references with `comm -3` empty, the same bytes, CheckTypes 940 / 1,192 with 0 mismatches, 0 ApplyNames problems. Its `--compare` against E's older state export also lists the 6 analyzer EOL comments per program and the type `layout` rows as extra, because E's export predates those kinds.

## Rebuild with extension 0.5.0

Version 0.5.0 of rx-proc-ghidra (2026-12-20; tested at fork commit `774c640` and again at the `v0.5.0` tag, `c8f4154`, with identical references, disassembly and decompiler output) converges with upstream: languages `RX:BE:32:RXv3` (MAIN) and `RX:LE:32:RXv2` (SUB) instead of `rx62t:BE`/`rx62t:LE`, big-endian images loaded as stored with the instruction words fetched byte-reversed, separate C/Z/S/O flag registers, and `JMP Rn` as an indirect branch. On 2026-12-20 a clean rebuild with only the language IDs in `firmware.lock` changed (the extension staged with `--settings-dir`) was compared with the 0.4.0 rebuild above by `--compare`, the reference census and the bundles.

| Check | MAIN | SUB |
|---|---|---|
| Functions (entry, name, prototype, body), globals, program data types | identical | identical; one analysis-only signature differs: `rt_dadd` (ffe8eeab) parameters `int` → `uint` |
| `FTM150ApplyNames` problems | 0 | 0 |
| `FTM150CheckTypes` | 940 match, 0 mismatches | 1,192 match, 0 mismatches |
| Memory references | 45,014 (was 45,012): 5 changed, 2 new | 39,652 (was 39,648): 4 new |
| Initialized-bytes hash | `13c13652…`, the SHA-256 of `flash.bin` (was `85495900…`, that of the un-swapped `ghidra.bin`) | identical |

All 16 reference differences are references Ghidra infers by tracking register values, none from immediates. **C** The 5 changed MAIN ones (from fff86a7c to fff86aad) read a stack slot that four branches fill with different addresses in the same table; 0.5.0 follows a different branch where they meet, so the targets move by 0x34 within the table. Both values are reachable. The 2 new MAIN ones (fff98de6, fff98f99) and the 4 new SUB ones (ffe4d7b0 to ffe4d971) come from register values 0.5.0 now knows.

The disassembly differs only in display: upstream prints `ADD #imm,Rd` as `ADD #imm,Rd,Rd` (332 MAIN and 1,706 SUB addresses). The decompiler output differs in about 425 MAIN and 762 SUB places, mostly in how 8- and 16-bit register pieces and the flags are shown (for example `5 < g_scratch_r1.word.lo16` instead of `5 < (g_scratch_r1.u32 & 0xffff)`); the bundle metrics (`in_*`/`unaff_*` artefacts, unreachable blocks, `switch` statements) are unchanged apart from one fewer `in_*` in SUB. Neither image contains `JMP Rn`, and upstream's *RX Vector Tables* analyzer adds nothing here. `--compare` also lists the 29 known `*_gui_*` plate lines.

MAIN under `RX:BE:32:RXv2` gives exactly the same references, disassembly and decompiler output as under `RX:BE:32:RXv3`, so it uses no RXv3-only instruction. `firmware.lock` uses RXv3, which the loader prefers and chapter 2 infers for MAIN.

## Working projects checked on 2026-12-28

The projects used for the open-questions work (commit `ccbe107`) had been re-applied many times, so before they became the only copy in `work/ghidra/` they were compared with a clean rebuild from `main` (`3cfd3bd`), using fresh read-only `FTM150ExportState` exports. `state.py harvest` and `harvest-types` found nothing to harvest in either program.

| | MAIN | SUB |
|---|---|---|
| Functions, labels, data, types, EOL/pre/post comments | identical | identical |
| Plate comments | 1 differs (`fff97982`) | identical |

The difference is a leftover, not a GUI edit: the working project still has the plate line of a `main_eeprom.tsv` row that `ccbe107` replaced with one in `main_gG7.tsv`. `FTM150ApplyNames` does not remove the line of a row that has since moved to another table; a clean rebuild does not have it. `--compare` also lists the 29 `*_gui_*` plate lines it ignores on one side; the raw exports agree on them.

The older project copies (2026-11-18, 2026-12-27 and the snapshots made during that work) held no unharvested edits and were deleted.
