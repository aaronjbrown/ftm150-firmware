# Equivalence of a clean rebuild with the maintainer's projects

Final result on 2026-11-15: MAIN has **2 differences** and SUB has **none**. Both MAIN differences are intended: two MAIN comments name specific backup files, and this repo makes those names generic. They disappear once the maintainer applies this repo's annotations to their own projects with `rebuild.py --apply-to`.

Functions, names, prototypes, labels, data types, program types and every other plate comment match.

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

`ghidra_scripts/FTM150DeletePlates.java <addr…>` removes only the plate comments at the listed addresses and prints each one before removing it. A `-readOnly` dry run found exactly those 8 comments. On 2026-11-15 the maintainer took a backup of the projects and ran it for real (`-process -noanalysis`, Ghidra closed, no `.lock` files): 3 removed in MAIN and 5 in SUB. The reference was then exported again and compared, giving the result above.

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
