# Brief: naming the unnamed `FUN_` functions in one MAIN address range

Parameters (fill in before use; see `agents/README.md`):

- `<PROGRAM>` = `main`
- `<ID>` = this job's ID, e.g. `D`
- `<RANGE or TOPIC>` = the address range this job owns, e.g. `fffa2000`–`fffabfff`
- `<OUTPUT TSV>` = `annotations/main/main_r<ID>.tsv`
- `<OUTPUT NOTES>` = `docs/notes/main_r<ID>.md`

---

You are reverse-engineering the MAIN CPU of a Yaesu FTM-150 radio. It is a Renesas RX part with **big-endian data**.
Paths below are relative to the repository root. Use `python3 -I` for any Python. Do not prefix commands with
`cd <dir> &&`.

## Ownership boundary

You own **only** the function entries inside `<RANGE or TOPIC>`, and the RAM globals that are used **mostly** by code
in that range. Other jobs own the neighbouring ranges and run at the same time. Do not name anything outside your
range. If you learn something about an address outside it, write it in your notes file instead.

Do **not** run Ghidra, and do not open, copy or create a Ghidra project. Do not edit any existing file. You write
exactly two files: `<OUTPUT TSV>` and `<OUTPUT NOTES>`. The tables are reviewed and applied later by a single writer.

## Read first

- `annotations/SPEC.md`: the TSV format you must produce.
- `AGENTS.md`: the current facts about both images.
- `docs/notes/main_core.md`: boot, scheduler, interrupt handlers, timers, helpers.
- As needed: `docs/notes/settings_writeback.md`, `settings_memory_map.md`, `link_protocol.md`, and the notes for the
  ranges next to yours.

## Source material (text only)

- The text bundle `work/bundle/main/`: `decomp.c`, `disasm.asm`, `functions.tsv`, `globals.tsv`, `strings.tsv`. Many
  functions and globals are already named. Use those names (callers, callees, globals) as anchors. A `FUN_` that only
  calls `snd_beep_*`/`disp_*` and reads `g_menu_item` tells you its subsystem.
- ROM bytes: `work/images/FTM-150_MAIN_EXP_V0103.SFL.FFF80000.flash.bin` (base `0xFFF80000`). Data is big-endian; code is byte-reversed within each 32-bit word, so read instructions from `disasm.asm`, not from this file.
- Some LCD text uses the LCD font, ASCII − 0x1D. Menu strings are drawn by index, so search for magic values and file
  names rather than menu text.
- Many functions are reached only through ROM pointer tables in `0xFFF80100`–`0xFFF86317` (for example the menu
  handler table at `0xFFF85DDC`). Find the table that holds a function's address to learn its role.

## The job

Name every `FUN_xxxxxxxx` whose entry lies in `<RANGE or TOPIC>` (from `functions.tsv`, names starting with `FUN_`).

1. **Survey the range first.** Group the functions into subsystems: display/LCD, keypad/encoder, PLL/synth, RX/TX
   control, squelch and CTCSS/DCS tones, scan, memory UI, menu handlers, DTMF/beeps, Bluetooth via SUB, band scope,
   S-meter/ADC, and so on. Use string references, peripheral addresses (`globals.tsv`, `0x8xxxx`) and named neighbours.
2. **Prefix every name with its subsystem** (`disp_`, `key_`, `pll_`, `txrx_`, `sql_`, `tone_`, `scan_`, `mem_`,
   `menu_`, `ui_`, `bt_`, `sub_`, `meter_`, …). Choose prefixes from what you find.
3. **Opaque functions.** When the subsystem is clear but the purpose is not, give the prefix and a role guess with
   confidence `I`, for example `disp_draw_unk_fffa1234`. Keeping the address suffix is fine for genuinely opaque ones.
   The aim is full coverage of the range, with honest tags.
4. **Prototypes.** Give one only when the argument use is clear from the disassembly (R1–R4 read before written).
   Otherwise leave `type` empty. A wrong prototype is worse than none.
5. **Globals.** Also name `DAT_` RAM globals (`0x30000`–`0x3FFFF`) that are used mostly by your range. Skip any address
   that already has a name. **Never** name `0x3017C`–`0x30187`: these are compiler temporaries, not globals
   (`g_scratch_r0`–`r2` are the only names there).
6. **Uniqueness.** Check every name against `work/bundle/main/functions.tsv` and every `annotations/main/*.tsv`. Other
   jobs run in parallel and clashes are settled at review, so add a specific qualifier when a name is generic.

## Confidence

- `C`: the code or data shows it. Quote the evidence in the comment (callers, constants, table entries).
- `I`: inferred from context. Say what the inference rests on.
- Never mark a name `C` because it sounds right. When in doubt, use `I`.

## Write as you go

Create `<OUTPUT TSV>` with the header line from `annotations/SPEC.md` at the start, then **append rows as you name
them**, a few at a time. Do not keep the table in memory to write at the end. If the job is stopped, the rows written
so far must be a valid table. Append to `<OUTPUT NOTES>` the same way, one section per subsystem.

## Outputs

- `<OUTPUT TSV>`, program `main`.
- `<OUTPUT NOTES>`: a one-line header (scope and date), then the subsystem map of the range: a table of sub-ranges →
  subsystem, key functions, globals and ROM tables. Add anything that bears on settings storage or the SD backup.
  Cite addresses for every claim and tag each with **C** or **I**.

## Before you finish

- Every row has 7 tab-separated columns, and every `func` address is a `FUN_` entry in your range.
- No name repeats, and every prototype contains its own name.
- `python3 -I tools/names_check.py` reports no errors for your file. Clashes with another job's new file can be left
  for review.
- Report how many `FUN_` entries in the range you left unnamed (target 0).

Finish with a summary under 250 words: the subsystems found, the count named (C and I), and anything relevant to
settings storage or the SD backup.
