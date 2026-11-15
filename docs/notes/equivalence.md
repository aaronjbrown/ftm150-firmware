# Equivalence of a clean rebuild with the maintainer's projects

Result on 2026-11-15: **not yet equivalent**. MAIN has 47 differences and SUB has 5. None of them comes from the
rebuild pipeline: each one is either GUI work that no annotation file holds yet, or stale content in the maintainer's
projects. The tables below list them all.

## How it was measured

1. A read-only reference export of the maintainer's projects (`FTM150ExportState`, `-readOnly`, with Ghidra closed and no
   `.lock` files). It is private and is never committed.
2. A clean rebuild from this repo: `python3 -I tools/rebuild.py --work ~/ftm150-rebuild --flatpak --force`. This runs
   every step for both programs, and its `export` step writes `state/<prog>_state.tsv`.
3. `python3 -I tools/rebuild.py --compare <reference dir> --work ~/ftm150-rebuild`. This compares function entries,
   names, prototypes and bodies; labels; defined data (type and length); plate-comment text; and the program's data
   types (a hash of each layout, and the size). Source types are not compared: a rebuilt name is `IMPORTED`, while the
   same name typed in the GUI is `USER_DEFINED`.

The compare ignores one thing: plate-comment lines that FTM150ApplyNames wrote from a `*_gui_*` harvest table
(24 MAIN lines). They carry the `[I] harvested from GUI <date>` text that the harvest rows need, and the reference holds
the same items with no plate. Every other plate line is compared exactly.

## What matches

| | MAIN | SUB |
|---|---|---|
| Functions (entry, name, prototype, body) | 1,761 / 1,761 | 1,597 / 1,597 |
| `FTM150CheckTypes` typed rows | 925 match, 15 mismatches | 1,192 match, 0 mismatches |
| Program data types (identical) | 69 / 79 (9 missing, 1 layout differs) | 27 / 27 |

`FTM150ApplyFunctions` in the clean rebuild: MAIN created 0, rebounded 0, unchanged 1,761. SUB created 4, rebounded 0,
unchanged 1,593. A second run creates and rebounds nothing.

## Remaining differences

| # | Program | Count | What | Cause | Fix |
|---|---|---|---|---|---|
| 1 | MAIN | 37 | 9 missing types, 1 type layout (`vfo_working_t`, whose `sql_mode_word` field needs `sql_mode_word_t`), 14 data types, 4 data lengths, 1 missing data item, 8 extra `undefined` items where the missing types would cover the bytes | Nine GUI types are in no spec. See [types-not-in-spec.md](types-not-in-spec.md) | Follow-up: spec lines for the nine types |
| 2 | MAIN | 5 | Local labels missing: `vfo_fix_subkhz_digit::add_khz_col_ofs` (fff879c4), `::use_other_band_lut` (fff87a22), `medit_parse_rx_freq::entry_invalid` (fffa111a), `disp_expand_text_cells::pad_remaining_cells` (fffa913e), `::apply_layout_end_mask` (fffa9167) | GUI labels inside functions. The names-table format has no way to express a function-local label | Follow-up: a `label` kind in `SPEC.md` and FTM150ApplyNames, or accept |
| 3 | MAIN | 2 | Plate text at 38152 and fff83a9e | The backup file names in these two comments were made generic for publication (`CLNFTM150nn`) | Intended; accept |
| 4 | MAIN | 3 | Plates at fff81b3c, fff84fe0 and fff85bf0 exist only in the reference | Stale comments in the maintainer's project. A later `delabel` in `main_merge.spec`/`main_types.spec` moved these rows (for example `g_beep_seq_ptrs` moved to fff85bf4), and ApplyNames never removes a comment at an address it no longer writes | Accept, or delete the three plates in the GUI |
| 5 | SUB | 5 | Plates at ffe37494, ffe379d4, ffe37c74, ffe3c238 and ffe3c2bc exist only in the reference | Stale glyph-table comments in the maintainer's project. `sub_merge.spec` (open_OB item 1) delabels these addresses | Accept, or delete them in the GUI |

## Pipeline faults found and fixed during the test

- **`relabel` chains.** `FTM150ApplyTypes` renamed an item only when its current name was the expected old name. That old
  name existed only in the maintainer's project, so on a clean rebuild `g_aux_rec_a/b` and `g_wx_rec_a/b` (MAIN
  30238–30288) and `g_memlist_page` (3881b) stayed `DAT_`. Now `relabel` also names an address that has only a default
  name.
- **`unfunc`.** It removed a function only under its old project name. The rebuild has `FUN_ffe3c284`,
  `thunk_FUN_ffe3c284` and `FUN_ffe3c760` there instead, so they stayed. Now it also removes a function at that address
  that still has a default or analysis name.
- **MAIN fff823ff.** Analysis puts a pointer at fff82401, so the `main_rA` row's `bcd_freq_t[37]` did not fit
  ("Not enough space"). A `retype fff823ff bcd_freq_t[37] 111` line in `main_merge.spec` fixes it, the same way
  `main_types.spec` already handles fff82390.
- **Harvest of relabel targets.** The four record labels above carry GUI-only `vfo_record_t` types. The harvest now emits
  the type even when a spec `relabel` supplies the name (4 rows).

Before these fixes, MAIN had 65 differences and SUB had 8.

## Harvest

`annotations/main/main_gui_harvest.tsv` has 24 rows: 3 function prototypes and 21 globals. `annotations/sub/sub_gui_harvest.tsv`
has 0 rows. A second export of the reference after the rebuild was byte-identical, so the harvest did not change.
