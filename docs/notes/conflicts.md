# Source conflicts

Where the source notes disagree, the newest dated statement wins. Each row records one conflict and the ruling.
Sources: the project hand-off (2026-11-14/15), the older context briefing, the per-range findings in this directory,
and the workspace README.

Append new rows at the end. Keep one row per conflict.

| # | Topic | Older statement (source, date) | Newer statement (source, date) | Ruling | Recorded by |
|---|---|---|---|---|---|
| C3-1 | SUB file system | "FatFs-like FAT/exFAT code" (context briefing, before 2026-11-14) | Proprietary FAT12/16/32, not FatFs, no exFAT allocator (hand-off §2.4, 2026-11-14/15) | Newer wins; `AGENTS.md` states the corrected fact | C3 |
| C3-2 | Where settings are stored | "external/data-flash settings memory" (context briefing) | One external I2C EEPROM; no on-chip or data-flash storage on either CPU (hand-off §2.5) | Newer wins; `AGENTS.md` and `README.md` state the EEPROM | C3 |
| C3-3 | Running extra Ghidra queries | "Work on a private copy" (`cp -r` of the projects; context briefing) | Never copy the projects; edit in place, single writer, `-readOnly` for queries (hand-off §2.2, §3) | Newer wins; `AGENTS.md` says rebuild your own project, never copy one | C3 |
| C3-4 | 131-byte `[addr][128][sum8]` packets (`MAIN fffae7da`) | Described alongside the SD backup (context briefing, early README notes) | Cable-clone protocol, not the SD backup (workspace README §9 correction) | Newer wins; `AGENTS.md` says cable clone | C3 |
| C3-5 | Validating `func` entry addresses | Needs firmware, so only local via `rebuild.py --steps check` (design spec §6.7) | CI checks them against the committed `annotations/<prog>/functions.tsv` (plan Task 1) | Plan refinement wins for CI; `docs/contributing.md` still asks for local `--steps names,check` output | C3 |
