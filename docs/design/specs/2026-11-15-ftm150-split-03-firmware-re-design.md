# Project 3 — FTM-150 firmware reverse-engineering repo (design)

> Design history, kept for context. `<workspace>` is the maintainer's private working directory and is not published; `<yaesu-sfl>`, `<ftm150-firmware>`, `<ftm150-backup>` and `<rx-proc-ghidra>` stand for local clones of those repositories.

Part of the split described in `2026-11-15-ftm150-split-00-overview-design.md`. Working name: **`ftm150-firmware`**.
Public on GitHub.

## 1. Intent and audience

The user's reverse engineering of the FTM-150 MAIN and SUB firmware is the largest body of knowledge in the workspace: every function in both images named (MAIN 1,762, SUB 1,595), ~1,050 globals, data types, a subsystem map and two headline answers (where settings live; how backups reach the SD card). It currently only exists inside the user's
private Ghidra projects and an agent-oriented workspace.

**Readers:** people who want to understand or continue reversing the FTM-150 (hams, RE hobbyists, CHIRP-style tool authors) and the AI agents they use. **After reading**, a reader can (a) understand how the radio's firmware is organised and what is known, (b) set up a local environment — download the firmware from Yaesu, install Ghidra, the RX extension and the decoder — and rebuild the same annotated Ghidra projects, and (c) continue the work and contribute names, types and findings back by pull request.

## 2. Goals

- R1. A human-first `README.md`: what this is, the headline findings, a 10-minute setup path, how to contribute.
- R2. A curated **write-up** (`docs/`) that explains the firmware architecture and findings in prose, with C/I tags and address citations, readable without Ghidra.
- R3. **Annotations as source:** names (TSV), types (spec) and function-entry fixups in git, applied by scripts to a freshly analysed project. Text, diffable, reviewable.
- R4. **One-command rebuild** from the downloaded firmware to named, typed Ghidra projects, native or Flatpak Ghidra.
- R5. A **round-trip** path for GUI work: export a contributor's GUI edits back into annotation rows.
- R6. Provider-agnostic agent documentation (`AGENTS.md` + `agents/` briefs) so agents can be used for parallel naming work as the user did.
- R7. CI that validates contributions without firmware.

## 3. Non-goals

- New findings or upgrading `I` names to `C` (open questions are carried over as issues).
- Firmware versions other than MAIN V01.03 / SUB V01.02. Tooling refuses others by hash.
- The backup file format (project 4) beyond a summary + link; the SFL format beyond a summary + link (project 1).

## 4. Anti-goals

Publishing any of: `.SFL`/decoded images, `.gpr`/`.rep`, `bundle*/` exports, long decompiled excerpts, the owner's own backup file or anything about the owner's radio, home paths or email, Claude-specific instructions. (See §8.)

## 5. Repository layout

```
ftm150-firmware/
  README.md                 humans: overview, headline findings, quick setup, contributing, legal note
  AGENTS.md                 agents: briefing (from CONTEXT.md, current facts only), rules, workflow, gotchas
  LICENSE                   MIT (code)  +  LICENSE-docs: CC BY 4.0 (docs/, annotations/)
  firmware.lock             expected SHA-256 of each .SFL and of each decoder output, plus Yaesu download page URL
  docs/
    setup.md                full environment setup (native + Flatpak Ghidra, extension, decoder, rebuild)
    workflow.md             naming/typing workflow, TSV/spec formats, apply order, checks, round-trip
    contributing.md         PR rules: C/I honesty, evidence in comments, ownership boundaries, CI checks
    open-questions.md       hand-off §2.6 + §1 decompiler items, each with addresses (mirrored as GitHub issues)
    writeup/
      00-overview.md        the radio, the two CPUs, how they talk, the map below
      01-firmware-files.md  .SFL summary, MAIN byte-swapped code, BE language (links to yaesu-sfl FORMAT.md)
      02-main-platform.md   RXv3 core, clocks, timers, scheduler super-loop
      03-main-subsystems.md range table A–F + per-subsystem sections (VFO/PLL/RF, UI/menus, tones, FVS-2, …)
      04-settings-storage.md headline answer 1 (EEPROM, write-through/write-back, boot magic)
      05-main-sub-link.md   SCI6 frame protocol, PC command set, cable clone
      06-sub-platform.md    RX64M/RX71M class, boot chain, LCD, BT, USB
      07-sd-and-backup.md   headline answer 2 (backup stream, SUB FS, SDHI); summary + link to the format repo
      08-tooling-history.md how the RE was done: decoder, extension fixes (numbers), agent fan-out, lessons
    notes/rx-extension/     the extension design/plan docs and FTM-150 regression numbers (here, not in the fork)
    notes/                  lightly cleaned per-range findings (main_rA–F, sub_rS1–S7, main_core, sub_core, topics)
                            kept as the evidence layer the write-up cites; agent scaffolding removed
  annotations/
    SPEC.md                 TSV and type-spec formats (from names/SPEC.md + README §5a)
    apply-order.toml        the exact order of type specs and name tables per program
    main/*.tsv  sub/*.tsv   names tables (moved from names/, file names kept)
    main/*.spec sub/*.spec  type specs (moved from types/)
    main/functions.tsv sub/functions.tsv   function entries + bodies required for equivalence (see §6.3)
  ghidra_scripts/           FTM150*.java + EnableParamId.java (from ~/ghidra_scripts, minus .bak files)
  tools/
    rebuild.py              orchestrates verify → decode → import/analyse → fixups → types → names → export
    names_check.py          (moved) + used in CI
    unlabelled_classify.py  (moved)
    privacy_scan.py         forbidden-content scanner (used in CI and before release)
    regress/regress.sh, regress/bundle_metrics.py   whole-firmware regression for the RX extension (fork path as argument)
  agents/
    README.md               how to fan out naming work with any agent tool
    range-brief.md  range-brief-sub.md  variable-brief.md  open-items-brief.md   (rewritten, provider-neutral)
  .github/workflows/ci.yml  names_check, privacy_scan, ruff, javac syntax check of scripts (optional)
  .gitignore                work/, *.SFL, *.bin, bundle*/, *.gpr, *.rep/, *.dat
```

## 6. Design details

### 6.1 Setup path (README quick start; detail in `docs/setup.md`)

1. Install Ghidra 12.1.3 (native or Flatpak) and Python ≥ 3.11.
2. Install the RX extension release zip (project 2) via *File → Install Extensions*.
3. `pip install git+https://github.com/aaronjbrown/yaesu-sfl`.
4. Download the FTM-150 firmware update from Yaesu's support page (link in `firmware.lock`), unzip into `work/firmware/`.
5. `python3 -I tools/rebuild.py --work work` → verifies hashes, decodes, analyses both images headless, applies fixups, types and names, exports a local text bundle into `work/bundle/{main,sub}` (git-ignored). ~20 min.
6. Open `work/ghidra/ftm150_main.gpr` / `ftm150_sub.gpr` in Ghidra (or grep `work/bundle/`).

### 6.2 `tools/rebuild.py`

- Stdlib only. Detects Ghidra via `GHIDRA_INSTALL_DIR` (native: `support/analyzeHeadless`) or `--flatpak` (wraps `flatpak run --env=JAVA_TOOL_OPTIONS=-XX:-UsePerfData --command=/app/lib/ghidra/support/analyzeHeadless`).
- Refuses: a work dir outside `$HOME` or with dot-prefixed elements when Flatpak; a firmware hash not in `firmware.lock`; an existing project unless `--force` (never re-imports or deletes a project it did not create).
- **`--apply-to <project dir> <project name>`** (the maintainer's path, since the repo clone is the live copy): runs only fixups, types (in `apply-order.toml` order), names, `CheckTypes` and optionally `ExportBundle` on an *existing* project, `-process -noanalysis`, never import/analysis. Before writing it checks the project's `.lock` files and that no `ghidraRun` process is running (`ps -eo args | grep '[g]hidraRun'`), and refuses otherwise. This is how the user updates `ghidra_v2/ftm150_be` and `ftm150_sub` in place — no copies.
- Steps encode README §5 and §5a exactly: pass 1 (import, `EnableParamId`, seed script, `FixSignatures`), pass 2 (`OrphanFunctions`, `FixSignatures`), fixups (`SubFixups`, function-entry file §6.3), types in `apply-order.toml` order, `ApplyNames` with every table in order, `CheckTypes`, `ExportBundle`.
- `--steps` to run a subset (e.g. re-apply names only after editing a TSV), so the inner contributor loop is minutes.
- Writes a run log to `work/logs/`.

### 6.3 Equivalence with the user's projects

The user's projects contain manual work beyond what the TSVs encode: functions created by hand or by one-off scripts (`FTM150MakeFunction`, `FTM150SubFixups`), GUI types, GUI names. `FTM150ApplyNames` does **not** create functions. So:

- Export from the user's projects (read-only) the full function entry list with bodies' start/end, into `annotations/<prog>/functions.tsv`. `rebuild.py` creates/re-bounds functions from it after analysis, before names.
- Harvest step (§6.4) captures `USER_DEFINED` content.
- **Equivalence test** (`tools/rebuild.py --compare <exported-reference-dir>`): compare function entries, names, prototypes, typed globals and plate-comment tags between the rebuilt projects and a reference export taken read-only from the user's projects. Target 0 differences; any remaining difference is listed in a report and accepted by the user. The reference export is private (contains no more than the bundle) and stays in the workspace.

### 6.4 Round-trip: `FTM150ExportState.java` + `tools/state.py` (new)

*Planning refinement (builder's call):* one read-only exporter dumps the whole program state to TSV; `tools/state.py` derives the function list, the GUI harvest and the equivalence comparison from it. The behaviour below is unchanged.

Read-only script: for each program, write every symbol, function signature and plate comment whose source is `USER_DEFINED`, or whose value differs from the annotation tables, as rows in `SPEC.md` format into `<out>/<prog>_gui_<date>.tsv`; GUI-defined data types into a `.spec` fragment (reusing `FTM150DumpTypes` logic). Used (a) once in phase 0 to harvest the user's GUI work, (b) by contributors to turn GUI edits into a PR. `names_check.py` then flags clashes with existing tables.

### 6.5 Write-up rules

- Prose for humans; each claim tagged **C**/**I** and cited `MAIN fff…`/`SUB ffe…`. Tables over lists where it helps.
- Source material: `PROJECT_HANDOFF.md` §2–§3, `CONTEXT.md`, `findings/*.md`, `README.md` §6–§9. Where those disagree, the newest dated statement wins and the conflict is noted in `notes/` (e.g. CONTEXT's "FatFs-like FAT/exFAT" is superseded by "proprietary FAT12/16/32, no exFAT").
- `docs/notes/` is the evidence layer: the per-range findings, cleaned of agent instructions, private paths and owner data, otherwise unedited, so the write-up stays short and the detail stays citable.
- Format findings (hand-off §4) are summarised in `07-sd-and-backup.md` and linked to the format repo, not duplicated.

### 6.6 Agent documentation

- `AGENTS.md`: provider-neutral; current facts from `CONTEXT.md` (corrected), hard rules (cite addresses, tag C/I, never name MAIN `0x3017C`–`0x30187`, single writer per Ghidra project, apply with Ghidra closed, analyse the text bundle rather than Ghidra when fanning out, emit TSV and append incrementally), the Flatpak gotchas, and the contribution loop.
- `agents/*.md`: the four briefs, generalised (no fixed agent IDs, no workspace paths; ownership by address range or topic as a parameter). They describe a pattern, not a vendor tool.

### 6.7 Collaboration model

- PRs change `annotations/` and/or `docs/`. CI (no firmware needed): `names_check.py` (malformed rows, cross-table clashes, duplicate names), privacy scan, lint. Entry-address validity needs firmware, so it runs locally via `rebuild.py --steps check` and the PR template asks for its output.
- Ownership: new work goes into new topic tables (`main_<topic>.tsv`) rather than editing range tables, to keep diffs reviewable; promoting `I`→`C` edits the row in place with the evidence in the comment.
- Open questions are GitHub issues labelled `main`/`sub`/`decompiler`, seeded from `docs/open-questions.md`.

## 7. Constraints

- The user's Ghidra projects stay in place; the harvest and reference export run read-only, with Ghidra closed and the lock files checked (`ps -eo args | grep '[g]hidraRun'`).
- Ghidra 12.1.3; `rx62t:BE:32:default` for MAIN (base `FFF80000`, `*.ghidra.bin`), `rx62t:LE:32:default` for SUB (base `FFE00000`, `*.flash.bin`).
- Ghidra scripts keep their names (`FTM150*`) so existing docs and logs stay meaningful; their hard-coded paths (if any) become arguments.

## 8. Privacy and legal

- The repo is published under the user's real name and GitHub account (overview §8), so the name itself is not a forbidden string.
- `tools/privacy_scan.py` fails on: files > 1 MiB, binary files, `*.SFL/*.bin/*.dat/*.gpr/*.rep` (this catches any backup file such as the owner's own backup file), and in text: names of **specific** backup files, regex `(CLN|SYS|MEM)FTM150[0-9]{2}` (the generic `CLNFTM150nn.dat` used in prose stays allowed), `/home/`, `/var/home/`, plus extra strings from an optional untracked `.privacy-extra.txt` (git-ignored), and long runs of decompiler output
  (heuristic: > 15 consecutive lines matching decompiler patterns in `docs/`). Known hits today: `findings/open_OA.md`,
  `settings_menu_map.md` and the briefs mention a specific backup file or home paths.
- The TSV comments are the user's prose about addresses: publishable. The 355 SUB peripheral register names are
  Renesas datasheet names: publishable as facts.
- README legal note: no firmware is distributed; readers download it from Yaesu; the work is interoperability research.
  **Builder: the user confirms the legal note and the decision to publish the SFL key before the first push.**

## 9. Done when

1. Equivalence test passes (or differences accepted) on a clean rebuild from the repo.
2. A dry run of `docs/setup.md` on a fresh scratch `$HOME`-based dir (native or Flatpak) succeeds end to end.
3. Privacy scan clean; CI green; user approved the README and the legal note.
4. Pushed to GitHub with the user's go-ahead; issues seeded.

## 10. Left to the builder

Write-up wording and exact chapter split, whether `functions.tsv` merges into the name tables or stays separate, the
privacy-scan heuristics, CI details, how much of each `notes/` file is trimmed (rule: remove agent scaffolding and private
data, keep evidence).
