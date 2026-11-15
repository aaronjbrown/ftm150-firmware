# Equivalence of a clean rebuild with the maintainer's projects

Result on 2026-11-15: MAIN has **5 differences** and SUB has **5**. None of them is a pipeline fault:

- **2 are intended.** Two MAIN comments name specific backup files, and this repo makes those names generic.
- **8 are stale plate comments in the maintainer's projects.** Deleting them needs a write to those projects, which is
  pending (see below). After that, only the 2 intended differences are left.

Functions, names, prototypes, labels, data types and program types all match.

## How it was measured

1. A read-only reference export of the maintainer's projects (`FTM150ExportState`, `-readOnly`, with Ghidra closed and no
   `.lock` files). It is private and is never committed.
2. A clean rebuild from this repo: `python3 -I tools/rebuild.py --work ~/ftm150-rebuild --flatpak --force`. This runs
   every step for both programs, and its `export` step writes `state/<prog>_state.tsv`.
3. `python3 -I tools/rebuild.py --compare <reference dir> --work ~/ftm150-rebuild`. This compares function entries,
   names, prototypes and bodies; labels, including function-local ones; defined data (type and length); plate-comment
   text; and the program's data types (a hash of each layout, and the size). Source types are not compared: a rebuilt
   name is `IMPORTED`, while the same name typed in the GUI is `USER_DEFINED`.

The compare ignores one thing: plate-comment lines that FTM150ApplyNames wrote from a `*_gui_*` harvest table
(29 MAIN lines). They carry the `[I] harvested from GUI <date>` text that the harvest rows need, and the reference holds
the same items with no plate. Every other plate line is compared exactly.

## What matches

| | MAIN | SUB |
|---|---|---|
| Functions (entry, name, prototype, body) | 1,761 / 1,761 | 1,597 / 1,597 |
| Labels (global and function-local) | all | all |
| Defined data (type, length) | all | all |
| Program data types (identical layout) | 79 / 79 | 27 / 27 |
| `FTM150CheckTypes` typed rows | 940 match, 0 mismatches | 1,192 match, 0 mismatches |

`FTM150ApplyFunctions` in the clean rebuild: MAIN created 0, rebounded 0, unchanged 1,761. SUB created 4, rebounded 0,
unchanged 1,593. A second run creates and rebounds nothing.

Two `FTM150ApplyTypes` problems are expected in the log on a clean rebuild: `main_types.spec` uses `sql_mode_word_t`
and `pmg_entry_t` before `main_gui_types.spec` defines them. `main_gui_types.spec` then sets that field and retypes
that data, so the end result is correct.

## Remaining differences

| # | Program | Count | What | Cause | Status |
|---|---|---|---|---|---|
| 1 | MAIN | 2 | Plate text at 38152 and fff83a9e | The backup file names in these two comments were made generic for publication (`CLNFTM150nn`) | Intended |
| 2 | MAIN | 3 | Plates at fff81b3c, fff84fe0 and fff85bf0 exist only in the reference | Stale comments in the maintainer's project. A later `delabel` in `main_merge.spec`/`main_types.spec` moved these rows (for example `g_beep_seq_ptrs` moved to fff85bf4), and ApplyNames never removes a comment at an address it no longer writes | To delete in the project (below) |
| 3 | SUB | 5 | Plates at ffe37494, ffe379d4, ffe37c74, ffe3c238 and ffe3c2bc exist only in the reference | Stale glyph-table comments. `sub_merge.spec` (open_OB item 1) delabels these addresses | To delete in the project (below) |

### Deleting the 8 stale plates

`ghidra_scripts/FTM150DeletePlates.java <addr…>` removes only the plate comments at the listed addresses, and prints
each one before it removes it. A `-readOnly` dry run on 2026-11-15 found exactly the 8 comments, each a single line and
each stale. A backup was taken first: `backups/ghidra_v2_before_plate_cleanup_20261115-1438.tar.gz`. The real run, with
`-process -noanalysis`, has **not** been made yet. The agent's tool permissions refused that write, so the maintainer
has to run it or allow it. With Ghidra closed and no `.lock` files:

```
G="flatpak run --env=JAVA_TOOL_OPTIONS=-XX:-UsePerfData --command=/app/lib/ghidra/support/analyzeHeadless org.ghidra_sre.Ghidra"
$G <ghidra_v2> ftm150_be  -process FTM-150_MAIN_EXP_V0103.SFL.FFF80000.ghidra.bin -noanalysis -scriptPath ghidra_scripts \
   -postScript FTM150DeletePlates.java fff81b3c fff84fe0 fff85bf0
$G <ghidra_v2> ftm150_sub -process FTM-150_SUB_V0102.SFL.FFE00000.flash.bin -noanalysis -scriptPath ghidra_scripts \
   -postScript FTM150DeletePlates.java ffe37494 ffe379d4 ffe37c74 ffe3c238 ffe3c2bc
```

Then re-export the reference and compare again. The expected result is MAIN 2 differences (row 1) and SUB 0.

## History of the result

| Stage | MAIN | SUB |
|---|---|---|
| First clean rebuild | 65 | 8 |
| ApplyTypes `relabel`/`unfunc` work on a clean project; `retype fff823ff`; harvest keeps the types of relabel targets | 47 | 5 |
| `main_gui_types.spec`: the nine GUI-only types, `vfo_working_t.sql_mode_word` and the 15 retypes that use them | 10 | 5 |
| `local` rows for the five function-local labels | 5 | 5 |

Pipeline faults fixed along the way:

- **`relabel` chains.** `FTM150ApplyTypes` renamed only when the current name was the expected old name, which existed only
  in the maintainer's project. Now `relabel` also names an address that has only a default name.
- **`unfunc`.** It removed a function only under its old project name. Now it also removes a function at that address
  that still has a default or analysis name.
- **MAIN fff823ff.** Analysis puts a pointer at fff82401, so `bcd_freq_t[37]` did not fit. `main_merge.spec` now retypes
  the address.

## Harvest

`annotations/main/main_gui_harvest.tsv` has 29 rows: 3 function prototypes, 21 globals and 5 local labels.
`annotations/sub/sub_gui_harvest.tsv` has 0 rows. The reference export taken after the final rebuild was byte-identical
to the earlier one, so the harvest did not change.
