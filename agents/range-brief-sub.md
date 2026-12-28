# Brief: naming the unnamed `FUN_` functions in one SUB address range

Parameters (fill in before use; see `agents/README.md`):

- `<PROGRAM>` = `sub`
- `<ID>` = this job's ID, e.g. `S3`
- `<RANGE or TOPIC>` = the address range this job owns, e.g. `ffe73000`–`ffe79fff`
- `<OUTPUT TSV>` = `annotations/sub/sub_r<ID>.tsv`
- `<OUTPUT NOTES>` = `docs/notes/sub_r<ID>.md`

---

You are reverse-engineering the SUB CPU of a Yaesu FTM-150 radio. It is a Renesas RX part and **little-endian**. Paths
below are relative to the repository root. Use `python3 -I` for any Python. Do not prefix commands with `cd <dir> &&`.

## Ownership boundary

You own **only** the function entries inside `<RANGE or TOPIC>`, and the RAM globals that are used **mostly** by code
in that range. Other jobs own the neighbouring ranges and run at the same time. Do not name anything outside your
range. If you learn something about an address outside it, write it in your notes file instead.

Do **not** run Ghidra, and do not open, copy or create a Ghidra project. Do not edit any existing file. You write
exactly two files: `<OUTPUT TSV>` and `<OUTPUT NOTES>`. The tables are reviewed and applied later by a single writer.

## Read first

- `annotations/SPEC.md`: the TSV format you must produce (program column = `sub`).
- `AGENTS.md`: the current facts about both images.
- `docs/notes/sub_sd_writer.md` (the SD job layer, file system and SDHI driver, already named) and
  `docs/notes/link_protocol.md` (the MAIN↔SUB link frames that SUB receives).
- `docs/notes/sub_core.md` (runtime routines, boot sequence, vector map) and the notes for the ranges next to yours.

SUB facts:
- RXv2 core, **RX64M/RX71M class**: no double-precision FPU (doubles are done in software), 512 KB RAM from address 0,
  SCIFA unit. 12 MHz crystal, 96 MHz CPU, 48 MHz peripherals.
- Flash `0xFFE00000`–`0xFFFD7FFB`. The vector table (INTB) is at `0xFFE3D96C` (256 × 4-byte little-endian pointers);
  EXTB is at `0xFFFD7F78`.
- Peripherals sit at `0x80000`–`0xFFFFF`; the SDHI host is at `0x8AC00`. **RAM is below `0x80000`**, mostly
  `0x2xx`–`0x5Axxx`. (MAIN's RAM window `0x30000`–`0x3FFFF` does not apply here.)
- SUB owns the SD card, the **Bluetooth** module (driven with `AT+…` strings on SCI6), USB, the LCD and the front-panel
  keys and encoders, which it reports to MAIN. Existing names such as `strcpy`/`memcpy`/`memcmp` (`ffe8d2xx`) are the
  C library.

## Source material (text only)

- The text bundle `work/bundle/sub/`: `decomp.c`, `disasm.asm`, `functions.tsv`, `globals.tsv`, `strings.tsv`. Many
  functions and globals are already named. Use them (callers, callees, globals) as anchors.
- ROM bytes: `work/images/FTM-150_SUB_V0102.SFL.FFE00000.flash.bin` (base `0xFFE00000`, little-endian).
- Many functions are reached only through ROM pointer tables in SUB's const data (for example the SD op and job tables
  in `sub_sd_writer.md`). Find the table that holds a function's address to learn its role.

## The job

Name every `FUN_xxxxxxxx` whose entry lies in `<RANGE or TOPIC>` (from `functions.tsv`, names starting with `FUN_`).

1. **Survey the range first.** Group the functions into subsystems: display/LCD renderers, keys/encoders/ADC, link to
   MAIN, SD and file system, Bluetooth (AT commands, headset audio), USB, voice recorder and WAV player, timers, C
   library, and so on. Use string references, peripheral addresses (`globals.tsv`, `0x8xxxx`) and named neighbours.
2. **Prefix every name with its subsystem** (`disp_`, `key_`, `lnk_`, `sd_`, `fs_`, `bt_`, `usb_`, `rec_`, `play_`,
   `tmr_`, `rt_`, …). Choose prefixes from what you find.
3. **Opaque functions.** When the subsystem is clear but the purpose is not, give the prefix and a role guess with
   confidence `I`, for example `disp_s24_draw_icon_<address>`. Keeping an address suffix is fine for genuinely opaque
   ones. The aim is full coverage of the range, with honest tags.
4. **Prototypes.** Give one only when the argument use is clear from the disassembly (R1–R4 read before written).
   Otherwise leave `type` empty. A wrong prototype is worse than none.
5. **Globals.** Also name `DAT_` RAM globals (below `0x80000`) that are used mostly by your range. Skip any address that
   already has a name.
6. **Uniqueness.** Check every name against `work/bundle/sub/functions.tsv` and every `annotations/sub/*.tsv`. Other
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

- `<OUTPUT TSV>`, program **`sub`**.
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
