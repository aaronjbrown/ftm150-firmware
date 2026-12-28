# Brief: naming the unlabelled variables (`DAT_`/`PTR_`) in one work list

Parameters (fill in before use; see `agents/README.md`):

- `<PROGRAM>` = `main` or `sub`
- `<ID>` = this job's ID, e.g. `MB` or `SC`
- `<RANGE or TOPIC>` = the address range the work list covers, e.g. MAIN ROM `fff80100`–`fff82fff`
- `<WORK LIST>` = the TSV of rows this job owns, e.g. `work/reports/MB.tsv`
- `<OUTPUT TSV>` = `annotations/<PROGRAM>/<PROGRAM>_v<ID>.tsv`
- `<OUTPUT NOTES>` = `docs/notes/<PROGRAM>_v<ID>.md`
- `<OUTPUT SPEC>` (optional) = `annotations/<PROGRAM>/<PROGRAM>_v<ID>.spec`

---

You are reverse-engineering a Yaesu FTM-150 radio. It has two Renesas RX CPUs: **MAIN** (big-endian data) and **SUB**
(little-endian). Paths below are relative to the repository root. Use `python3 -I` for any Python. Do not prefix
commands with `cd <dir> &&`.

## Ownership boundary

You own **only** the rows in `<WORK LIST>`, plus the base address of any table or array whose elements appear in it.
Other jobs own other work lists and run at the same time. Do not name or retype anything else. If you learn something
about another address, write it in your notes file instead.

Do **not** run Ghidra, and do not open, copy or create a Ghidra project. Do not edit any existing file. You write only
`<OUTPUT TSV>`, `<OUTPUT NOTES>` and, if needed, `<OUTPUT SPEC>`. They are reviewed and applied later by a single
writer.

## The work list

`<WORK LIST>` holds the variables still unlabelled in your range, already filtered to real ones (the `real` class from
`tools/unlabelled_classify.py`). Columns: kind, address, name (the current `DAT_`/`PTR_` name), refs, functions, block,
type, inside, class. Each row is a symbol Ghidra created where code references the address.

## Read first

- `annotations/SPEC.md`: the TSV format you must produce.
- `AGENTS.md`: the current facts about both images.
- MAIN: `docs/notes/main_types.md` (types, flag bytes, structs), `settings_memory_map.md`, `main_core.md`.
- SUB: `agents/range-brief-sub.md` (SUB facts), `docs/notes/sub_sd_writer.md`, `sub_core.md`, `sub_rS*.md`,
  `link_protocol.md` (the MAIN↔SUB frames that SUB receives).
- Skim the other notes in `docs/notes/` for your subsystem as needed. They hold confirmed facts and addresses.

## Source material (text only)

- The text bundle `work/bundle/<PROGRAM>/`: `decomp.c` (search for `DAT_<addr>`), `disasm.asm`, `functions.tsv`,
  `globals.tsv`, `strings.tsv`. Every function is named, so the functions that touch a variable tell you its subsystem.
- MAIN ROM bytes: `work/images/FTM-150_MAIN_EXP_V0103.SFL.FFF80000.flash.bin` (base `0xFFF80000`, data **big-endian**, as in Ghidra). Code is byte-reversed within each 32-bit word, so read instructions from `disasm.asm`, not from this file.
- SUB ROM bytes: `work/images/FTM-150_SUB_V0102.SFL.FFE00000.flash.bin` (base `0xFFE00000`, **little-endian**).
- Some LCD text uses the LCD font (ASCII − 0x1D). MAIN ROM LCD text also uses glyph codes (0–9 = `00`–`09`,
  A–Z = `0A`–`23`, a–z = `24`–`3D`, space = `64`).

## How to name

- Work through the list starting with the most-referenced rows. Look at the code around each use: who writes it, who
  reads it, which values or bits it takes.
- **Tables and arrays.** When several rows are elements of one table (consecutive addresses read through an index, or
  `(&DAT_x)[i]`), name only the **base** and give it an array type (`byte[n]`, `word[n]`, `dword[n]`, `char[n]` or a
  struct array). Do not name the interior rows; they become part of the array. Work out `n` from the data or the loop
  bound. In ROM, read the bytes and summarise the table's contents in the comment.
- **Per-band pairs** (A/B, band 0/band 1): name both, `_a`/`_b`. Look for a fixed stride; MAIN often uses B = A + 0x10.
- **Flag bytes:** say in the comment which bits are set, cleared or tested, and by which functions.
- **Names:** `g_` + snake_case for RAM, and also for ROM tables (`g_<what>_tbl`). Use a subsystem word (`g_bt_`, `g_sd_`,
  `g_disp_`, `g_lcd_`, `g_link_`, `g_scope_`, `g_tone_`, `g_menu_`, `g_font_`, `g_glyph_`, …).
- **Never** name MAIN `0x3017C`–`0x30187` (compiler temporaries; `g_scratch_r0`–`r2` are the only names there). Skip any address that already has a name.
- **Uniqueness:** check against `work/bundle/<PROGRAM>/functions.tsv`, `globals.tsv` and every
  `annotations/<PROGRAM>/*.tsv`. Other jobs run in parallel and clashes are settled at review, so add a short,
  specific qualifier when a name is generic.
- **Type column** may use built-ins (`byte word dword char ushort uint undefined1/2/4`, arrays of them, `pointer`,
  `undefined *`), MAIN types from `annotations/main/main_types.spec` (e.g. `bcd_freq_t`, `vfo_record_t`, the flag
  enums), or types you define yourself (below). Leave the type empty when unsure. **Do not type a single address that is
  in the middle of a larger existing item.**
- **New enums and structs** (optional, when they clearly help) go in `<OUTPUT SPEC>`, using the syntax at the top of
  `annotations/main/main_types.spec`. Use only `enum` and `struct` blocks (no `relabel`/`retype`). Prefix every new type
  name with your ID in lower case (e.g. `sb_bt_state_t`) so fragments cannot clash. Every flag enum needs a zero member
  named `<ENUM>_NONE`.

## Confidence

- `C` only when the code or data shows it. Quote the evidence in the comment.
- Otherwise `I`. An opaque but clearly identified counter or timer is fine as `I` (e.g. `g_disp_tmr_<addr>`).
- Aim to cover every row. If one is truly opaque, leave it out and list it in your notes with the reason.

## Write as you go

Create `<OUTPUT TSV>` with the header line from `annotations/SPEC.md` at the start, then **append rows as you name
them**, a few at a time. Do not keep the table in memory to write at the end. If the job is stopped, the rows written
so far must be a valid table. Append to `<OUTPUT NOTES>` the same way.

## Outputs

1. `<OUTPUT TSV>`: program = `<PROGRAM>`, kind = `global`.
2. `<OUTPUT NOTES>`: a one-line header (scope and date), then a short map of the range (address ranges → what they
   hold, key tables decoded, structs found), the rows left unnamed and why, and anything that bears on settings
   storage, the SD backup or the MAIN↔SUB link. Cite addresses and tag claims **C** or **I**.
3. Optional: `<OUTPUT SPEC>`.

## Before you finish

- 7 tab-separated columns, `C`/`I` only, no duplicate names in your file.
- Every address comes from your work list (array bases included), and nothing clashes with existing names.
- `python3 -I tools/names_check.py` reports no errors for your file. Clashes with another job's new file can be left
  for review.

Finish with a summary under 200 words: rows named (C and I), arrays and structs found, rows left unnamed, and notable
findings.
