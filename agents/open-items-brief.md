# Brief: checking open items and proposing exact edits

Parameters (fill in before use; see `agents/README.md`):

- `<PROGRAM>` = `main` or `sub`
- `<ID>` = this job's ID, e.g. `OA`
- `<RANGE or TOPIC>` = the numbered list of open items this job owns (paste them below), each with who raised it and
  the notes file it came from
- `<WORK LIST>` (optional) = remaining unlabelled variables for this job, e.g. `work/reports/OA.tsv`
- `<OUTPUT TSV>` = `annotations/<PROGRAM>/<PROGRAM>_o<ID>.tsv` (new rows only)
- `<OUTPUT NOTES>` = `docs/notes/open_<ID>.md`

---

You are reverse-engineering a Yaesu FTM-150 radio: **MAIN** (Renesas RX, big-endian data) and **SUB** (RX,
little-endian). Paths below are relative to the repository root. Use `python3 -I` for any Python. Do not prefix
commands with `cd <dir> &&`.

## Ownership boundary

You own **only** the items listed in `<RANGE or TOPIC>` and the rows of `<WORK LIST>`. Other jobs own other items and
run at the same time. Do not investigate or change anything else; if you notice something, add it to the end of your
notes as a new open item.

Do **not** run Ghidra, and do not open, copy or create a Ghidra project. **Do not edit any existing file.** You write
only `<OUTPUT TSV>` and `<OUTPUT NOTES>`. Every change to an existing table, spec or note is a *proposal* in your notes
file. A single writer verifies the proposals and applies them later.

## Background

- Conventions: `agents/variable-brief.md` (naming rules, where the bundle and ROM images are), `annotations/SPEC.md`,
  `docs/notes/main_types.md`, and the notes files named in your items.
- The text bundle: `work/bundle/main/` and `work/bundle/sub/` (`decomp.c`, `disasm.asm`, `functions.tsv`,
  `globals.tsv`, `strings.tsv`).
- ROM images: MAIN `work/images/FTM-150_MAIN_EXP_V0103.SFL.FFF80000.flash.bin` (base `0xFFF80000`, data big-endian), SUB `work/images/FTM-150_SUB_V0102.SFL.FFE00000.flash.bin` (base `0xFFE00000`, little-endian). MAIN code is byte-reversed within each 32-bit word, so read instructions from `disasm.asm`, not from the image.
- Each item says which job raised it; that job's notes are in `docs/notes/`.

## For every item

Decide **confirmed**, **refuted** or **partly** from the code or data, and give the evidence: functions, addresses,
instructions, bytes. Then give the exact change that should be made. "Looks like" is not enough: quote the code, in
short excerpts (at most 15 lines each).

## Confidence

- A verdict is **confirmed** only when the code or data shows it. Tag new rows `C` on the same basis, otherwise `I`.
- If the evidence is incomplete, say **partly** and state what is still unknown.

## Write as you go

Create `<OUTPUT NOTES>` first, with its one-line header (scope and date). **Append one section per item as soon as the
item is done**, not at the end. Create `<OUTPUT TSV>` with the header line from `annotations/SPEC.md` and append new
rows as you find them. If the job is stopped, the files written so far must be valid and complete up to the last item.

## Outputs

1. `<OUTPUT NOTES>`, one section per item:
   - **Verdict** and **evidence**.
   - **Doc edits:** the file, the exact old text (copied verbatim so it can be found) and the new text.
   - **Names-table edits to existing rows:** `file:line`, address, column, old value, new value. Use this for renames
     of existing names, type fixes and comment fixes.
   - **Spec lines** for `annotations/<PROGRAM>/<PROGRAM>_merge.spec`, for example `retype <addr> <type> <bytes>`,
     `relabel <addr> <old> <new>`, `delabel <addr> <name>`, or new `enum`/`struct` blocks (prefix new type names with
     your ID in lower case). Before proposing a retype, check that its range holds no other named item: a retype
     clears everything it overlaps.
2. `<OUTPUT TSV>`: **new** rows only (addresses not yet named in any table), in the `annotations/SPEC.md` format.
3. If `<WORK LIST>` is given, name its rows too, following `agents/variable-brief.md`. False references may be left out,
   but list them in the notes with the reason.

## Before you finish

Check names for uniqueness against `work/bundle/<PROGRAM>/functions.tsv`, `globals.tsv` and every
`annotations/<PROGRAM>/*.tsv`, then run `python3 -I tools/names_check.py` (0 errors expected).

Finish with a summary under 200 words: each item's verdict in one line, and the counts of new rows and proposed edits.

## Items

<paste the numbered items here>
