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
| C2-1 | SUB CPU class | "RXv3 class, RX65N-family peripherals" (SUB range brief, 2026-11-14) | RXv2, RX64M/RX71M class: software double library, 512 KB contiguous RAM at 0 (`sub_core.md` §4; hand-off §2.4) | Newer wins; `agents/range-brief-sub.md` says RX64M/RX71M class | C2 |
| C2-2 | Restore and RF alignment | "Restoring a backup from another radio would carry over its RF alignment" (`main_rA.md`, range A pass, 2026-11-14) | Restore never writes EE `0x0400`–`0x047F`, and the PC poke refuses that range (`main_rA.md` and `settings_writeback.md` corrections, 2026-11-14; hand-off §3) | Newer wins; the old sentence stays in `main_rA.md` with the correction below it | C2 |
| C2-3 | `MAIN fffb3dae` | One of nine "dispatcher functions" that still raise unreachable-block warnings (`rx-extension/regression.md`, 2026-11-13) | `bk_menu_backup`, the SET-menu BACKUP handler (`link_protocol.md`; `annotations/main/main_backup.tsv`) | Not a contradiction: the regression note predates the names. `docs/open-questions.md` #1 uses both | C2 |
| C2-4 | `fff90555` | `boot_sub_handshake`, a handshake with SUB (first settings pass) | `pccmd_probe_at_boot`, a probe on SCI1, the PC/clone port (`settings_writeback.md` correction, 2026-11-14; hand-off §3) | Newer wins; the applied name is `pccmd_probe_at_boot` | C2 |
| C2-5 | The table at `MAIN fff85cc8`/`fff85cdc` | A per-item menu handler table (`settings_menu_map.md`, format repo) | `g_link_state_handler_tbl`, followed by the PC-command, voice-unit and BT task tables (`open_OA.md` §1, 2026-11-15) | Newer wins; `main_rE.md` already carries the corrected text | C2 |
| C2-6 | Text bundle versions | Notes cite `bundle_v2` (fixed extension, unnamed) or `bundle_v3` (fixed extension, named) | The repo has one bundle, `work/bundle/`, written by `tools/rebuild.py` | The notes now cite "the text bundle (`work/bundle/`)"; `bundle/` (unfixed extension) is named only in `rx-extension/` | C2 |
