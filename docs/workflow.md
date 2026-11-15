# Naming and typing workflow

How the annotations are written, applied and checked, and how work done in the Ghidra GUI gets back into the repo.
Setup comes first: [`setup.md`](setup.md). The examples use `work` as the work dir and `--flatpak`; use
`--ghidra DIR` for native Ghidra.

## 1. What the annotations are

The annotations in [`annotations/`](../annotations/) are the source of truth. A Ghidra project is a build product made
from them: you can delete it and rebuild it.

| File | What it holds |
|---|---|
| `annotations/<prog>/*.tsv` | **Names tables.** One row per function, global or comment: name, optional prototype or data type, `C`/`I`, one-line evidence |
| `annotations/<prog>/*.spec` | **Type specs.** Enums and structs, plus `relabel`, `retype` and `delabel` lines |
| `annotations/<prog>/functions.tsv` | **Function list.** Every function entry and its body ranges (`entry name size body`), exported from the reference projects |
| `annotations/<prog>/<prog>_gui_harvest.tsv` | Names harvested from GUI work (§5) |
| `annotations/apply-order.toml` | The order in which specs and tables are applied, per program |
| `annotations/SPEC.md` | The TSV format |

### Names tables

The format is in [`annotations/SPEC.md`](../annotations/SPEC.md). Each row is

```text
program	address	kind	name	type	confidence	comment
```

with `kind` = `func`, `global`, `comment` or `local` (a label inside a function body, see SPEC.md), `confidence` = `C` (seen in code or data) or `I` (inferred), and a
one-line comment that gives the evidence. The comment becomes the plate comment, prefixed `[C]` or `[I]` and followed by
a tag naming the table. Lines starting with `#` are comments.

Tables are either **range tables** (`main_rA`–`main_rF`, `sub_rS1`–`sub_rS7`: everything in one address range, from
the first naming pass), **variable tables** (`main_vM?`, `sub_vS?`), **open-item tables** (`*_o??`) or **topic tables**
(`main_core`, `main_eeprom`, `main_settings`, `main_backup`, `sub_sd`, …). New work goes into a new topic table; see
[`contributing.md`](contributing.md).

### Type specs

The syntax is at the top of [`annotations/main/main_types.spec`](../annotations/main/main_types.spec):

```text
enum   <name> <size>  <description…>
  <MEMBER> <value> <C|I|?> <comment…>
struct <name> <size>  <description…>
  <offset> <type> <field> <C|I|?> <comment…>
relabel <addr> <expected current name> <new name>
retype  <addr> <type> <bytes to clear first>
delabel <addr> <name>
```

`FTM150ApplyTypes.java` creates or replaces only the types a spec lists (existing uses keep pointing at them), then runs
the `relabel`, `retype` and `delabel` lines. Types a spec does not list are left alone. A `retype` clears every code
unit it overlaps, including one that starts before the address, so always run the check (§4) after changing one.

## 2. Apply order, and why types come first

[`annotations/apply-order.toml`](../annotations/apply-order.toml) fixes the order. Entries are paths relative to
`annotations/`; wildcards are expanded and sorted.

| Program | Types (in order) | Names (in order) |
|---|---|---|
| MAIN | `main_types`, `main_vMA`, `main_vMB`, `main_vMC`, `main_merge`, `main_gui_types` | `main_core`, `main_eeprom`, `main_settings`, `main_backup`, `main_state_flags`, `main_ui_flags`, `main_timers_popup`, `main_band_evt`, `main_structs`, then `main_r?`, `main_v??`, `main_o??`, `main_gui_*` |
| SUB | `sub_vSB`, `sub_vSC`, `sub_vSD`, `sub_vSE`, `sub_merge` | `sub_sd`, then `sub_rS?`, `sub_v??`, `sub_o??`, `sub_gui_*` |

Before both comes `functions.tsv` (`FTM150ApplyFunctions.java`): `FTM150ApplyNames.java` renames functions but never
creates them, so the function entries and bodies must exist first.

**Types before names**, because names rows use type names (`vfo_record_t`, `ee_state_block_t`, the flag enums) in their
prototypes and global types. Applied the other way round, those types could not be resolved. Among the specs, the
`*_merge.spec` files come after the variable fragments: they hold the coordinator's retypes and fixes on top of them.
For MAIN, `main_gui_types.spec` comes last: it holds the types made in the Ghidra GUI that no other spec lists.

Two tables must not name the same address differently: the checker (§4) reports such clashes, and they are settled
before applying (§7). The fixed order keeps runs reproducible.

## 3. The inner loop

1. Read the code: in the GUI, or in the text bundle (`work/bundle/<prog>/decomp.c`, `disasm.asm`, `functions.tsv`,
   `strings.tsv`, `globals.tsv`). In `decomp.c` each function starts with `//@@ FUNC <entry> <name>`; in
   `disasm.asm` with `;@@ FUNC <entry> <name>`.
2. Write or edit rows in a table.
3. Check the tables (no firmware needed):
   ```bash
   python3 -I tools/names_check.py
   ```
4. Close the project in Ghidra, then apply and check:
   ```bash
   python3 -I tools/rebuild.py --work work --flatpak --steps names,check,export
   ```
   After a type-spec change, use `--steps types,names,check,export`.
5. Reopen the project, or grep the refreshed bundle, and look at the result.

To apply the annotations to an existing project of your own instead of the rebuilt one:

```bash
python3 -I tools/rebuild.py --apply-to ~/my-ghidra-projects ftm150_main --program main --flatpak --steps types,names,check
```

## 4. Checks

**`tools/names_check.py`** (CI runs it on every PR). Usage:
`python3 -I tools/names_check.py [--annotations DIR] [--bundle DIR] [TSV …]`. By default it checks every
`annotations/*/*.tsv` except `functions.tsv`. It reports malformed rows, `func` rows whose address is not a function
entry in `annotations/<prog>/functions.tsv` (or in a bundle given with `--bundle`), `local` rows whose address is not
inside a function body there, the same address with two names, the same name at two addresses (for `local` labels:
the same name twice in one function; the same label in different functions is fine), and clashes between tables. Exit 1 on errors.

**`FTM150CheckTypes.java`** (the `check` step, read-only) checks every typed `global` row against the project: missing
data, a different type, or a row that falls inside another item. The reference projects report every typed row
matching (MAIN 913/913, SUB 1119/1119 when this repo was built).

**What is still unnamed.** `FTM150Unlabelled.java <out.tsv>` (run with `-readOnly`) lists every default-named
function and variable with its reference count. Most of the list is noise, which `unlabelled_classify.py` separates
out:

```bash
python3 -I tools/unlabelled_classify.py <report.tsv> work/bundle/main/disasm.asm <out.tsv> main
```

It splits off spurious references from base-register offsets (for example `ADD #0x9647,R6,R14` with R6 = `0x3018B`),
MAIN "addresses" below `0x30000` that are really immediate constants, and references into already-labelled data. When
this repo was built, MAIN had 5 and SUB 18 real unlabelled variables left.

## 5. GUI work and the round-trip

### IMPORTED vs USER_DEFINED

`FTM150ApplyNames.java` writes names with source type **`IMPORTED`**. Re-running it updates its own names, but it
**never overwrites a name you typed in the GUI** (`USER_DEFINED`). That makes re-applying safe, and it also means a GUI
name hides any later change to the same address in the tables. Plate comments carry `[C]`/`[I]` and the table tag;
re-runs replace them.

### Harvesting GUI edits into a PR

Your GUI names, prototypes and types exist only in your local project until you turn them into rows:

1. Close the project, then export its state read-only with `FTM150ExportState.java` (here the clone is at
   `~/ftm150-firmware`):
   ```bash
   flatpak run --env=JAVA_TOOL_OPTIONS=-XX:-UsePerfData \
     --command=/app/lib/ghidra/support/analyzeHeadless org.ghidra_sre.Ghidra \
     ~/ftm150-firmware/work/ghidra ftm150_main \
     -process FTM-150_MAIN_EXP_V0103.SFL.FFF80000.ghidra.bin -readOnly -noanalysis \
     -scriptPath ~/ftm150-firmware/ghidra_scripts -postScript FTM150ExportState.java ~/ftm150-state/main_state.tsv
   ```
   (Native: `$GHIDRA_INSTALL_DIR/support/analyzeHeadless` with the same arguments. Flatpak paths must be absolute,
   under `$HOME`, without dot-dirs. The SUB program is `FTM-150_SUB_V0102.SFL.FFE00000.flash.bin` in `ftm150_sub`.)
2. Turn the state into annotation rows:
   ```bash
   python3 -I tools/state.py harvest …
   ```
   (run `python3 -I tools/state.py harvest --help` for the arguments). It emits SPEC.md rows for every
   `USER_DEFINED` item that differs from the existing tables, with confidence `I` and the comment
   `harvested from GUI <date>`.
3. Review the rows: fix the confidence, write real evidence into the comments, and move them into the right topic
   table (or keep them in `<prog>_gui_harvest.tsv`).
4. Run `names_check.py`, apply with `--steps names,check`, and open a PR.

`python3 -I tools/state.py compare …` diffs two state exports; `rebuild.py --compare REF_DIR --work DIR` uses it to
prove that a clean rebuild matches a reference project.

## 6. Firmware quirks that affect naming

**MAIN virtual registers.** The MAIN compiler keeps working "registers" in RAM `0x3017C`–`0x30187`. Decompiler output
shows them as `_DAT_0003017e`, `_DAT_00030180`, `CONCAT22(…)` and so on. They are loop counters and temporaries, not
globals: **never name them.** Right after them, `g_band_ofs` is the dword at `0x30188`; its low byte `0x3018B` is the
per-band array offset (0 or 0x10 when indexing the per-band pairs of the state block). Base-register arithmetic
such as `ADD #0x9647,R6,R14` produces references that look like addresses but are offsets; check the disassembly
before naming anything such a reference points at.

**LCD text is sometimes ASCII − 0x1D.** Some MAIN status text uses the LCD font's code, so it does not show up as a
string: `203/(7('` is `OMPLETED`. To search for such text, subtract 0x1D from each character first.

**Menu strings are drawn by index.** Strings such as `BACKUP` sit in fixed-width tables and are drawn by index, so
they usually have no XREFs. To find the code behind a menu item, search for file names and magic values (`$Index`,
`AH086$`, `I:\FTM150\BACKUP`) instead; the code does reference those.

**Data byte order.** In the Ghidra projects MAIN data reads big-endian, as on the CPU. Outside Ghidra, read MAIN data
values from the `flash.bin` image, big-endian; the `ghidra.bin` image has its code words un-swapped and is meant only
for Ghidra.

## 7. `#dup-resolved` rows

When two tables named the same address differently, the conflict was settled once, by reading the disassembly, and
the losing row was kept as a comment line:

```text
#dup-resolved main	fffabf9b	func	link_sm_set_state	…
```

Its text survives in the winning row's comment. Leave these lines in place: they record which names were rejected and
why. If you overturn a resolution, swap the rows and say why in the winner's comment.
