# Naming and typing workflow

How the annotations are written, applied and checked, and how work done in the Ghidra GUI gets back into the repo. Setup comes first: [`setup.md`](setup.md). The examples use `work` as the work dir and `--flatpak`; use `--ghidra DIR` for native Ghidra.

## 1. What the annotations are

The annotations in [`annotations/`](../annotations/) are the source of truth. A Ghidra project is a build product made from them: you can delete it and rebuild it.

| File | What it holds |
|---|---|
| `annotations/<prog>/*.tsv` | **Names tables.** One row per function, global or comment: name, optional prototype or data type, `C`/`I`, one-line evidence |
| `annotations/<prog>/*.spec` | **Type specs.** Enums and structs, plus `relabel`, `retype` and `delabel` lines |
| `annotations/<prog>/functions.tsv` | **Function list.** Every function entry and its body ranges (`entry name size body`), exported from the reference projects |
| `annotations/<prog>/seed_entries.txt` | **Seed list.** Entries of functions that nothing calls; `FTM150SeedCode.java` disassembles them before the first analysis |
| `annotations/<prog>/<prog>_gui_harvest.tsv` | Names harvested from GUI work (§5) |
| `annotations/apply-order.toml` | The order in which specs and tables are applied, per program |
| `annotations/SPEC.md` | The TSV format |

### Names tables

The format is in [`annotations/SPEC.md`](../annotations/SPEC.md). Each row is

```text
program	address	kind	name	type	confidence	comment
```

with `kind` = `func`, `global`, `comment` or `local` (a label inside a function body, see SPEC.md), `confidence` = `C` (seen in code or data) or `I` (inferred), and a one-line comment that gives the evidence. The comment becomes the plate comment, prefixed `[C]` or `[I]` and followed by a tag naming the table. Lines starting with `#` are comments.

Tables are either **range tables** (`main_rA`–`main_rF`, `sub_rS1`–`sub_rS7`: everything in one address range, from the first naming pass), **variable tables** (`main_vM?`, `sub_vS?`), **open-item tables** (`*_o??`) or **topic tables** (`main_core`, `main_eeprom`, `main_settings`, `main_backup`, `sub_sd`, …). New work goes into a new topic table; see [`contributing.md`](contributing.md).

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

`FTM150ApplyTypes.java` creates or replaces only the types a spec lists (existing uses keep pointing at them), then runs the `relabel`, `retype` and `delabel` lines. Types a spec does not list are left alone. A `retype` clears every code unit it overlaps, including one that starts before the address, so always run the check (§4) after changing one.

## 2. Apply order, and why types come first

[`annotations/apply-order.toml`](../annotations/apply-order.toml) fixes the order. Entries are paths relative to
`annotations/`; wildcards are expanded and sorted.

| Program | Types (in order) | Names (in order) |
|---|---|---|
| MAIN | `main_types`, `main_vMA`, `main_vMB`, `main_vMC`, `main_merge`, `main_gui_types` | `main_core`, `main_eeprom`, `main_settings`, `main_backup`, `main_state_flags`, `main_ui_flags`, `main_timers_popup`, `main_band_evt`, `main_structs`, then `main_r?`, `main_v??`, `main_o??`, `main_gui_*` |
| SUB | `sub_vSB`, `sub_vSC`, `sub_vSD`, `sub_vSE`, `sub_merge` | `sub_sd`, then `sub_rS?`, `sub_v??`, `sub_o??`, `sub_gui_*` |

Before both comes `functions.tsv` (`FTM150ApplyFunctions.java`): `FTM150ApplyNames.java` renames functions but never creates them, so the function entries and bodies must exist first.

**Types before names**, because names rows use type names (`vfo_record_t`, `ee_state_block_t`, the flag enums) in their prototypes and global types. Applied the other way round, those types could not be resolved. Among the specs, the `*_merge.spec` files come after the variable fragments: they hold the coordinator's retypes and fixes on top of them.
For MAIN, `main_gui_types.spec` comes last: it holds the types made in the Ghidra GUI that no other spec lists.

Two tables must not name the same address differently: the checker (§4) reports such clashes, and they are settled before applying (§7). The fixed order keeps runs reproducible.

## 3. The inner loop

1. Read the code: in the GUI, or in the text bundle (`work/bundle/<prog>/decomp.c`, `disasm.asm`, `functions.tsv`, `strings.tsv`, `globals.tsv`). In `decomp.c` each function starts with `//@@ FUNC <entry> <name>`; in `disasm.asm` with `;@@ FUNC <entry> <name>`.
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
`python3 -I tools/names_check.py [--annotations DIR] [--bundle DIR] [TSV …]`. By default it checks every `annotations/*/*.tsv` except `functions.tsv`. It reports malformed rows, `func` rows whose address is not a function entry in `annotations/<prog>/functions.tsv` (or in a bundle given with `--bundle`), `local` rows whose address is not inside a function body there, the same address with two names, the same name at two addresses (for `local` labels: the same name twice in one function; the same label in different functions is fine), and clashes between tables. Exit 1 on errors.

**`FTM150CheckTypes.java`** (the `check` step, read-only) checks every typed `global` row against the project: missing data, a different type, or a row that falls inside another item. The reference projects report every typed row matching (MAIN 913/913, SUB 1119/1119 when this repo was built).

**What is still unnamed.** `FTM150Unlabelled.java <out.tsv>` (run with `-readOnly`) lists every default-named function and variable with its reference count. Most of the list is noise, which `unlabelled_classify.py` separates out:

```bash
python3 -I tools/unlabelled_classify.py <report.tsv> work/bundle/main/disasm.asm <out.tsv> main
```

It splits off spurious references from base-register offsets (for example `ADD #0x9647,R6,R14` with R6 = `0x3018B`), MAIN "addresses" below `0x30000` that are really immediate constants, and references into already-labelled data. No real variable is left unlabelled. The report still classes a few false references as `real` (MAIN `400`, `386eb`, `89160`, `30193`, `3fffc`; SUB `f423f`); `docs/notes/open_OK.md` explains each one.

## 5. GUI work and the round-trip

### IMPORTED vs USER_DEFINED

`FTM150ApplyNames.java` writes names with source type **`IMPORTED`**. Re-running it updates its own names, but it **never overwrites a name you typed in the GUI** (`USER_DEFINED`). That makes re-applying safe, and it also means a GUI name hides any later change to the same address in the tables. Plate comments carry `[C]`/`[I]` and the table tag; re-runs replace them.

### Harvesting GUI edits into a PR

Your GUI names, prototypes and types exist only in your local project until you turn them into rows:

1. Close the project, then export its state read-only with `FTM150ExportState.java` (here the clone is at
   `~/ftm150-firmware`):
   ```bash
   flatpak run --env=JAVA_TOOL_OPTIONS=-XX:-UsePerfData \
     --command=/app/lib/ghidra/support/analyzeHeadless org.ghidra_sre.Ghidra \
     ~/ftm150-firmware/work/ghidra ftm150_main \
     -process FTM-150_MAIN_EXP_V0103.SFL.FFF80000.flash.bin -readOnly -noanalysis \
     -scriptPath ~/ftm150-firmware/ghidra_scripts -postScript FTM150ExportState.java ~/ftm150-state/main_state.tsv
   ```
   (Native: `$GHIDRA_INSTALL_DIR/support/analyzeHeadless` with the same arguments. Flatpak paths must be absolute, under `$HOME`, without dot-dirs. The SUB program is `FTM-150_SUB_V0102.SFL.FFE00000.flash.bin` in `ftm150_sub`. In a project built before the switch to the extension's loader, the MAIN program is named `…FFF80000.ghidra.bin`.)
2. Turn the state into annotation rows:
   ```bash
   python3 -I tools/state.py harvest …
   ```
   (run `python3 -I tools/state.py harvest --help` for the arguments). It emits SPEC.md rows for every `USER_DEFINED` item that differs from the existing tables, with confidence `I` and the comment `harvested from GUI <date>`. With `--baseline` (the state export of a clean rebuild, `rebuild.py --work DIR` then `DIR/state/<prog>_state.tsv`) it also emits `comment` rows for the EOL, pre and post comments and the plate lines you added (SPEC.md, "`comment` rows"); without it, comments are listed in `--skipped` instead.
3. Turn the types you made or changed in the GUI into type-spec lines:
   ```bash
   python3 -I tools/state.py harvest-types ~/ftm150-state/main_state.tsv --program main \
     --baseline <clean rebuild>/state/main_state.tsv --rewrite -o ~/ftm150-state/main_new_types.spec
   ```
   New enums, structs and unions are written to the `-o` file as spec blocks (dependencies first, members `I`), with a `retype` line for unlabelled data that uses them. With `--rewrite`, a changed type is edited in place in the spec file that defines it (the last one in apply order): unchanged member lines stay as they are, changed, inserted or removed members are rewritten, added or dropped, and confidence and comment come back from Ghidra's `[C]`/`[I]` member comments. Review those edits with `git diff annotations/`. Rewriting in place keeps one definition of each type, so the diff shows a change where the type is defined: `setfield` lines could not express a size change or an inserted member, and a second full definition later in the apply order would leave the first one silently out of date. The output also lists, as `#` lines, removed types, `setfield` lines that override a rewritten type, and the data that uses a type whose size changed: check those addresses with `FTM150RangeAudit` (§8) before rebuilding. Bit-fields, typedefs and function definitions have no spec form and are listed in `--skipped`.
4. Review the rows and blocks: fix the confidence, write real evidence into the comments, and move rows into the right topic table (or keep them in `<prog>_gui_harvest.tsv`) and new type blocks into the right spec (normally `<prog>_gui_types.spec`).
5. Run `names_check.py`, apply with `--steps types,names,check`, and open a PR.

`python3 -I tools/state.py compare …` diffs two state exports; `rebuild.py --compare REF_DIR --work DIR` uses it to prove that a clean rebuild matches a reference project.

## 6. Firmware quirks that affect naming

**MAIN virtual registers.** The MAIN compiler keeps working "registers" in RAM `0x3017C`–`0x30187`. Decompiler output shows them as `_DAT_0003017e`, `_DAT_00030180`, `CONCAT22(…)` and so on. They are loop counters and temporaries, not globals: **never name them.** The only names there are `g_scratch_r0`, `g_scratch_r1` and `g_scratch_r2` (`0x3017C`, `0x30180`, `0x30184`), which say just that; add no others. Right after them, `g_band_ofs` is the dword at `0x30188`; its low byte `0x3018B` is the per-band array offset (0 or 0x10 when indexing the per-band pairs of the state block). Base-register arithmetic such as `ADD #0x9647,R6,R14` produces references that look like addresses but are offsets; check the disassembly before naming anything such a reference points at.

**LCD text is sometimes ASCII − 0x1D.** Some MAIN status text uses the LCD font's code, so it does not show up as a string: `203/(7('` is `OMPLETED`. To search for such text, subtract 0x1D from each character first.

**Menu strings are drawn by index.** Strings such as `BACKUP` sit in fixed-width tables and are drawn by index, so they usually have no XREFs. To find the code behind a menu item, search for file names and magic values (`$Index`, `AH086$`, `I:\FTM150\BACKUP`) instead; the code does reference those.

**Data byte order.** In the Ghidra projects MAIN data reads big-endian, as on the CPU. The projects hold `flash.bin` exactly as stored (the extension's *RX Raw Binary* loader does not change it; the `RX:BE` language fetches code words byte-reversed, see [01 Firmware files](writeup/01-firmware-files.md#12-mains-byte-swapped-code)), so outside Ghidra read MAIN data values from `flash.bin`, big-endian, at the same offsets. The decoder's `ghidra.bin` (code words un-swapped) was for the old `rx62t:BE` language and is not used.

## 7. `#dup-resolved` rows

When two tables named the same address differently, the conflict was settled once, by reading the disassembly, and the losing row was kept as a comment line:

```text
#dup-resolved main	fffabf9b	func	link_sm_set_state	…
```

Its text survives in the winning row's comment. Leave these lines in place: they record which names were rejected and why. If you overturn a resolution, swap the rows and say why in the winner's comment.

## 8. RE helper scripts

These are Ghidra helpers for investigating before you write annotations. Run them headless with Ghidra closed, against a rebuilt project, and with `-readOnly` (MakeFunction too, for a dry run, until you are sure).

| Script and arguments | What it does | Example |
|---|---|---|
| `FTM150DataAt <addr> [...]` | Prints the data item containing each address: its start, type, length and label | Finding which struct member a decompiler `_DAT_` reference falls in |
| `FTM150DataRange <start> <end> [...]` | Lists defined data, labels, label sources and types in each range | Checking a table's extent before writing its row |
| `FTM150DumpTypes <out.txt>` | Dumps the program's own types, the data that uses them, USER_DEFINED symbols and the functions whose signatures mention them | How `main_gui_types.spec` was copied from the maintainer's GUI project |
| `FTM150MakeFunction <addr> [...]` | Disassembles and creates a function at each address, and prints the instruction count, body range and references to the entry | Testing a candidate entry before adding it to `functions.tsv` |
| `FTM150RangeAudit <in.tsv> <out.txt>` | For each `<addr>\t<type>` line, lists everything inside the new type's range that a `retype` would destroy | How every `main_merge.spec` retype was audited |
| `FTM150RefCensus <out.txt>` | Lists every memory reference and hashes the loaded bytes; diff two outputs with `comm -3` to prove two rebuilds equivalent | The 0.4.0 rebuilds in [`notes/equivalence.md`](notes/equivalence.md) |

A typical call, from the repo root with a rebuilt `work/`:

```bash
flatpak run --env=JAVA_TOOL_OPTIONS=-XX:-UsePerfData --command=/app/lib/ghidra/support/analyzeHeadless org.ghidra_sre.Ghidra \
  "$PWD/work/ghidra" ftm150_main -process FTM-150_MAIN_EXP_V0103.SFL.FFF80000.flash.bin -noanalysis -readOnly \
  -scriptPath "$PWD/ghidra_scripts" -postScript FTM150DataRange.java fff85aa0 fff85ac0
```

(Native: `$GHIDRA_INSTALL_DIR/support/analyzeHeadless` with the same arguments. Flatpak paths must be absolute and under `$HOME`.)
