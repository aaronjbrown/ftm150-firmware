# AGENTS.md

Guidance for AI coding agents working in this repo, whatever tool runs them. Humans: start with [`README.md`](README.md); everything here also applies to you.

## 1. Briefing: current facts

The repo documents the firmware of the Yaesu **FTM-150** (model code `AH086`): MAIN V01.03 and SUB V01.02. No firmware is in the repo; it is downloaded from Yaesu and rebuilt locally ([`docs/setup.md`](docs/setup.md)).

**Images and languages**

| Image | CPU | Flash | Ghidra input | Language | Base |
|---|---|---|---|---|---|
| MAIN | RX, **big-endian** (RXv2 with FPU, RX65N/RX651-class, **I**) | `FFF80000`–`FFFF9FFB` | `FTM-150_MAIN_EXP_V0103.SFL.FFF80000.flash.bin` (*RX Raw Binary* loader) | `RX:BE:32:RXv3` | `0xFFF80000` |
| SUB | RX, little-endian (RXv2, RX64M/RX71M-class, **I**) | `FFE00000`–`FFFD7FFB` (code and data up to about `FFE8FF30`) | `FTM-150_SUB_V0102.SFL.FFE00000.flash.bin` (*RX Raw Binary* loader) | `RX:LE:32:RXv2` | `0xFFE00000` |

- MAIN code is byte-swapped within each 32-bit word in flash; its data is plain big-endian. The rebuild imports `flash.bin` with the extension's *RX Raw Binary* loader (the rx-proc-ghidra 0.5.0 release, with the loader jar: the `-local` zip or `install_extension.sh`), which loads it as stored; the `RX:BE` languages fetch each instruction word byte-reversed, as the CPU does. So the bytes in the MAIN project are exactly `flash.bin`, and a MAIN data value reads big-endian in Ghidra and in the file alike. The decoder's `ghidra.bin` (code un-swapped into fetch order) was for the old `rx62t:BE:32:default` language, which 0.5.0 removed; do not import it.
- The extension's *RX Platform Setup* analyzer runs in the rebuild. It lays INTB/EXTB as `pointer[256]`/`pointer[31]` arrays and labels their slots `int_vect_NNN`/`exc_vect_NN`, lays detected pointer runs one `pointer` per slot, and makes functions at the code targets of pointer tables in non-executable blocks (which the seed scripts' block split provides). Annotate those with the types it lays (`pointer[256]`, `pointer[31]`, `pointer`): `FTM150ApplyNames` does not replace defined data of another type, and reports `Could not create Data`. Extension 0.3.0 laid pointer runs as arrays and lost references; do not use it.
- RX calling convention (Renesas CC-RX): arguments in R1–R4, then the stack (caller pops); return in R1; R15 holds the address for a returned struct and is **not** an argument register; R6–R13 are callee-saved.
- Peripheral I/O is at `0x80000`–`0xFFFFF`. SCI channel n has its registers at `0x8A000 + 0x20*n` (SMR +0, BRR +1, SCR +2, TDR +3, SSR +4, RDR +5).

**Who does what**

- **MAIN** runs the radio: VFO and band limits, two bit-banged PLLs, RF switching, keys and menus, tones, CTCSS/DCS, FVS-2, backup/restore, the MAIN↔SUB link (SCI6, 500 kbit/s), cable clone and the PC command set.
- **Settings live in one external I2C EEPROM on MAIN** (bit-banged, SCL = P7.7, SDA = PC2; two 64 KiB spaces, control byte `0xA0`/`0xA2`), **C**. Nothing is stored in on-chip flash or data flash on either CPU, **C**. (Older notes that say "external/data-flash settings memory" are wrong.) Write-through for settings (EE `0x280`, `MAIN fffb4d84`); write-back only for the operating-state block EE `0x80`–`0xFF` (`MAIN fff981e3`); boot magic at EE `0xFF`.
- **SUB** owns the front panel, the 192×54 LCD, the SD card, Bluetooth and USB. Its file system is a **proprietary FAT12/16/32 implementation** (SJIS, drive letters, an `LMREPAIR` metadata journal, set up on every index rebuild), **not FatFs, and with no exFAT support**, **C**. (Older notes that say "FatFs-like FAT/exFAT" are wrong.) The SD host is the on-chip SDHI (`0x8AC00`, 4-bit, DMAC3).
- An SD backup is MAIN streaming 4 × 128-byte EEPROM blocks per group (`MAIN fffad8d2`) as hex-ASCII frames to SUB, which writes them to a file with an `AH086$` header. The 131-byte `[u16 addr][128 data][sum8]` packets (`MAIN fffae7da`) are the **cable-clone** protocol, not the SD backup.

**Naming state.** Every function in both images is named (MAIN 1,808, SUB 1,869; no `FUN_` left), including 47 and 272 that nothing calls, with about 2,300 globals and peripheral registers. Names tagged `I` (21 are left) are hypotheses. The subsystem map is in [`docs/writeup/00-overview.md`](docs/writeup/00-overview.md); the open questions are in [`docs/open-questions.md`](docs/open-questions.md).

## 2. Hard rules

1. **Cite addresses** for every claim (`MAIN fffad8d2`, `SUB ffe6796e`) and **tag it C or I**: C = seen in code or data, I = reasoned. Use I honestly; prefer fewer correct names to many guesses.
2. **Never name MAIN `0x3017C`–`0x30187`.** They are compiler virtual registers (temporaries), not globals. The only names there are `g_scratch_r0`, `g_scratch_r1` and `g_scratch_r2` (`0x3017C`, `0x30180`, `0x30184`), which say just that; add no others. `g_band_ofs` is the dword at `0x30188`; its low byte `0x3018B` is the per-band array offset.
3. **One writer per Ghidra project.** Only one process may write a project at a time.
4. **Apply with Ghidra closed.** Before any headless run that writes, check that `ps -eo args | grep '[g]hidraRun'` prints nothing and that no `*.lock` file exists in the project dir. If either check fails, stop. (`pgrep -f ghidra` matches its own command line; do not use it.) Read-only runs use `-readOnly`. Never copy someone's Ghidra project to work on it; rebuild your own. Keep one current set of outputs, in the standard places under `work/` ([`docs/setup.md`](docs/setup.md) §6): no dated or `-before` copies. If a check or a branch needs its own `--work` directory, harvest anything worth keeping, move the result into `work/` and delete the rest when it is done.
5. **When fanning out work to several agents, let them analyse the text bundle** (`work/bundle/<prog>/`), not Ghidra. Each agent gets an explicit ownership boundary (an address range or a topic) and emits **TSV rows** in the [`annotations/SPEC.md`](annotations/SPEC.md) format. One single writer applies the result afterwards.
6. **Append results incrementally.** Write rows to the output file as you go, not at the end: a run that is cut off must leave its work behind.
7. **Expect clashes on boundaries** (ISRs, power functions, RAM mirrors). Settle them with `names_check.py` and verify the disputed role in the disassembly; never pick a winner by guessing.
8. **Never commit or publish** firmware, decoded images, Ghidra projects, bundles, decompiler output longer than 15 lines, radio backup files or anything from a particular radio, home paths or email addresses. Run `python3 -I tools/privacy_scan.py` before every commit.
9. Run Python as `python3 -I`. Run commands from the repo root and pass paths as arguments; do not prefix commands with `cd <dir> &&`.

## 3. Flatpak gotchas

If Ghidra is the Flatpak (`org.ghidra_sre.Ghidra`):

- It cannot see `/tmp`. Every path given to Ghidra must be under `$HOME`, with no `.`-prefixed path element.
- Headless runs need `--env=JAVA_TOOL_OPTIONS=-XX:-UsePerfData` while a GUI runs.
- To test an extension without touching the install, use `-Dapplication.settingsdir=<dir>/config` in `JAVA_TOOL_OPTIONS`; `XDG_CONFIG_HOME` does not work under the Flatpak.
- Ghidra loads every `.ldefs` under an extension's `data/`; never keep a backup of the language files inside the extension directory.

More in [`docs/setup.md`](docs/setup.md) §9.

## 4. Repo map

| Path | What |
|---|---|
| `annotations/<prog>/*.tsv` | names tables (source of truth), format in `annotations/SPEC.md` |
| `annotations/<prog>/*.spec` | type specs |
| `annotations/<prog>/functions.tsv` | function entries and bodies |
| `annotations/apply-order.toml` | apply order of specs and tables |
| `ghidra_scripts/` | `FTM150*.java` (seed, fixups, apply, check, export, RE helpers; `docs/workflow.md` §8) |
| `tools/rebuild.py` | headless rebuild and apply pipeline |
| `tools/names_check.py`, `tools/privacy_scan.py` | checks run in CI |
| `tools/state.py` | state export → function list, GUI harvest (names, comments; `harvest-types` for types, `--rewrite` edits changed types in place), comparison |
| `tools/unlabelled_classify.py` | filters the `FTM150Unlabelled` report |
| `tools/regress/` | whole-firmware regression for RX extension changes: stages a fork revision's `-local` zip and runs `rebuild.py` |
| `docs/writeup/` | the curated write-up (chapters 00–08) |
| `docs/notes/` | per-range evidence the write-up cites |
| `docs/open-questions.md` | what is still unknown |
| `docs/design/` | specs and plans for earlier tooling changes (historical) |
| `agents/` | briefs for parallel naming work |
| `firmware.lock` | expected hashes, languages, base addresses, download page |

## 5. Commands

```bash
python3 -I tools/names_check.py                                     # check all tables (no firmware)
python3 -I tools/privacy_scan.py                                    # privacy scan (no firmware)
python3 -I -m pytest tests -q                                       # unit tests
ruff check .                                                        # lint
python3 -I tools/rebuild.py --work work --flatpak --dry-run         # print the Ghidra commands
python3 -I tools/rebuild.py --work work --flatpak                   # full rebuild (a few minutes)
python3 -I tools/rebuild.py --work work --flatpak --steps names,check,export   # re-apply after a TSV edit
```

Use `--ghidra DIR` (or `$GHIDRA_INSTALL_DIR`) instead of `--flatpak` for native Ghidra. The full CLI and the steps are in [`docs/setup.md`](docs/setup.md) §6.

Searching the bundle: each function in `decomp.c` starts with `//@@ FUNC <entry> <name>`, in `disasm.asm` with `;@@ FUNC <entry> <name>`:

```bash
grep -n '^//@@ FUNC fffad8d2' work/bundle/main/decomp.c
```

## 6. The contribution loop

1. Pick an owned range or topic (an issue, or a brief from `agents/`).
2. Read the bundle; write rows into a new topic table (`annotations/<prog>/<prog>_<topic>.tsv`), adding it to `apply-order.toml`.
3. `python3 -I tools/names_check.py` until clean.
4. With Ghidra closed: `python3 -I tools/rebuild.py --work work --flatpak --steps names,check,export`.
5. Check the result in the refreshed bundle; update `docs/notes/` and the write-up if a finding changed.
6. Run the privacy scan and open a PR with the `--steps names,check` output.

Details: [`docs/workflow.md`](docs/workflow.md), [`docs/contributing.md`](docs/contributing.md).

## 7. Briefs for parallel work

[`agents/`](agents/) holds provider-neutral briefs. Each takes its ownership boundary as a parameter:

- [`agents/README.md`](agents/README.md): how to fan out naming work and merge the results;
- [`agents/range-brief.md`](agents/range-brief.md) (MAIN) and [`agents/range-brief-sub.md`](agents/range-brief-sub.md)
  (SUB): name every function in an address range;
- [`agents/variable-brief.md`](agents/variable-brief.md): name and type the remaining variables;
- [`agents/open-items-brief.md`](agents/open-items-brief.md): resolve a list of open items.
