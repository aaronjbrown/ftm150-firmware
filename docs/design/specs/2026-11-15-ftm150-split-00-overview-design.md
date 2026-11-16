# FTM-150 workspace split — overall design (orchestration)

> Design history, kept for context. `<workspace>` is the maintainer's private working directory and is not published; `<yaesu-sfl>`, `<ftm150-firmware>`, `<ftm150-backup>` and `<rx-proc-ghidra>` stand for local clones of those repositories.

Date: 2026-11-15. Status: draft for approval. Source: `PROJECT_HANDOFF.md` (2026-11-14/15) and the conversation of
2026-11-15.

This document coordinates four focused projects. Each has its own design:

| # | Project | Design | Output form |
|---|---|---|---|
| 1 | SFL decoder | `…-01-sfl-decoder-design.md` | Python package + CLI (MIT), on GitHub |
| 2 | RX Ghidra extension | `…-02-rx-extension-design.md` | the existing fork repo, pushed, with a release zip and an upstream PR |
| 3 | FTM-150 firmware RE | `…-03-firmware-re-design.md` | **public** GitHub repo: write-up + annotations + Ghidra scripts + tools |
| 4 | Backup format | `…-04-backup-format-design.md` | the existing `ftm150` Python package, repo renamed `FTM-150_format` → **`ftm150-backup`**, reconciled with the firmware findings |

## 1. Intent

Today everything learned about the FTM-150 lives in one non-git workspace (`<workspace>`),
`~/ghidra_scripts`, an unpushed Ghidra-extension branch and the separate `FTM-150_format` repo. Knowledge is spread over
~33 findings files, briefs, logs and a hand-off note, some of it stale (e.g. `CONTEXT.md` still says "FatFs-like FAT/exFAT").

The goal is to **group, centralise and focus** that knowledge so that each concern has one home, in the form that suits it:
code where the knowledge is executable (decoder, format editor, extension), a curated write-up where it is understanding
(the firmware). The firmware project must let a stranger **set up their own environment and continue the reverse
engineering**, and must let them **contribute back**.

## 2. Goals

- G1. One home per concern; every fact in `PROJECT_HANDOFF.md` lands in exactly one project (or is deliberately dropped, listed in §7).
- G2. The public RE repo lets a newcomer go from `git clone` to the same named, typed Ghidra projects the user has today, using only public downloads (Yaesu firmware, Ghidra, the decoder, the extension).
- G3. Collaboration through plain-text, diffable annotations (sharing approach **A**, chosen by the user): names, types and findings in git; the analysed firmware is never published.
- G4. Agent documentation is provider-agnostic (`AGENTS.md`, not `CLAUDE.md`), alongside human-first READMEs.
- G5. The confirmed/inferred discipline and address-level citations survive every move.

## 3. Non-goals

- New reverse-engineering findings. This is consolidation; open questions are carried, not answered.
- Changing the `ftm150` editor's behaviour beyond what the reconciliation needs (project 4 decides the small set).
- Supporting firmware versions other than MAIN V01.03 / SUB V01.02 in the annotations (the tooling must *refuse* other versions, not adapt to them).

## 4. Anti-goals (failure even if it "works")

- Publishing vendor firmware bytes, decoded images, Ghidra project files, the text bundles (`decomp.c`, `disasm.asm`), or long decompiled excerpts. Short snippets (a few lines) in the write-up to illustrate a point are acceptable.
- Publishing the owner's private data: the owner's own backup file, its contents, home paths, the email address, or anything derived from the owner's radio configuration.
- Breaking or copying the user's working Ghidra projects (`ghidra_v2/ftm150_be`, `ftm150_sub`). They are edited in place only, never copied; the public rebuild produces *new* projects in a location of the reader's choice.
- Losing the user's GUI-only work: names, types or comments typed in the Ghidra GUI (`USER_DEFINED`) that are not in any TSV must be harvested into the annotations before the public rebuild is declared equivalent.
- Any GitHub push, repo creation or upstream PR without the user's explicit go-ahead at that moment.

## 5. Approaches considered (sharing the RE effort)

| Approach | Trade-off | Decision |
|---|---|---|
| **A. Recipe repo**: annotations (TSV names, type specs), scripts, write-up; readers fetch firmware from Yaesu, decode and rebuild headless | ~20 min first-time rebuild; no redistribution risk; PR-reviewable text | **Chosen** |
| B. A + prebuilt bundles / `.gpr` | instant start, grep without Ghidra; redistributes vendor-derived code, takedown risk for the whole repo | rejected |
| C. Shared Ghidra Server | live collaboration; needs hosting, invite-only, same redistribution issue | rejected |

## 6. Dependencies and order

```
 (1) SFL decoder ───────┐
                         ├──► (3) firmware RE repo ──► (4) format reconciliation (cites 3)
 (2) RX extension ──────┘
```

Phases (each ends with a check the user can see):

0. **Freeze and harvest.** With Ghidra closed: export every `USER_DEFINED` symbol, prototype, comment and type from both projects into annotation files (new script, project 3 §6.4). Take a backup tarball of `ghidra_v2/` as today (`main_output/analysis/backups/`). Check: `names_check.py` clean; the harvest file count reported.
1. **Decoder** (project 1) and **extension** (project 2), independent, may run in parallel. Check: decoder reproduces today's `*.flash.bin`/`*.ghidra.bin` byte-for-byte (SHA-256 recorded in project 3's `firmware.lock`); extension vector tests green and release zip installs into a clean Ghidra settings dir.
2. **RE repo** (project 3) built locally (git init, no push). Check: **equivalence test** — a clean rebuild from the repo into a scratch project dir under `$HOME` yields the same function entry set, names, prototypes and typed globals as the user's current projects (exported and diffed by script; 0 differences, or every difference explained and accepted).
3. **Privacy and legal pass** over projects 1–3 before any push (project 3 §8). Check: scan script clean; user reviews.
4. **Publish** 1, 2 and 3 to GitHub, one at a time, each after explicit confirmation.
5. **Format reconciliation** (project 4), citing the RE repo by URL + address.
6. **Cut-over.** **The RE repo clone becomes the live copy** (user's decision): `names/`, `types/` and `~/ghidra_scripts` are replaced by the repo's `annotations/` and `ghidra_scripts/` (`~/ghidra_scripts` becomes a symlink into the clone so the GUI Script Manager keeps working; `main_output/analysis/names` and `types` become pointer notes, their old contents kept in a tarball under `main_output/analysis/backups/`). The user's `ghidra_v2` projects stay where they are and are updated with `rebuild.py --apply-to` (project 3 §6.2). The rest of the workspace becomes a private archive; `PROJECT_HANDOFF.md` gets a pointer table to the new homes; the maintainer's assistant notes `project-split-handoff` updated; workspace README points to the RE repo. `tmp/` deleted (hand-off §2.1 says it is byte-identical). Nothing else is deleted.

**Freeze rule (builder's call, recorded here).** Harvest is repeatable, not one-shot: phase 0 harvests, and phase 2 **re-harvests and re-exports the reference immediately before the equivalence comparison**, so GUI work between phases is picked up rather than reported as a difference. The user only needs to close Ghidra for those two short windows.

**Before publication (builder's call).** Phases 1–3 and 5 use local installs (`pip install -e <path>`, the locally built extension zip). Project 4 writes citations as `<RE-repo>/docs/...` placeholders, replaced with URLs once project 3 is published. Nothing on the critical path waits for a push.

## 7. Placement of every hand-off item

| Hand-off item | Goes to |
|---|---|
| §1 extension fixes, open items, backup-location lesson, install script | 2 |
| `tools/regress.sh`, `tools/bundle_metrics.py` (FTM-150-specific firmware regression) | 3 (`tools/regress/`), called with the fork path. *Deviation from hand-off §5: the fork contains no FTM-150 references at all (user's decision); FTM-150 evidence for the fixes goes only in the upstream PR description.* |
| `docs/2026-11-13-rx-sleigh-gap-fixes*.md`, `findings/rx_extension_regression.md` | 3 (`docs/notes/rx-extension/`), since they are written around the FTM-150 images |
| §2.1 SFL format, `tools/sfl_decode.py` | 1 (code + format doc); 3 links to it |
| §2.1 MAIN byte-swap explanation | 1 (decoder doc) and summarised in 3 |
| §2.2–2.6, §3 lessons | 3 |
| §4 backup format, format-only findings, `dealer_codes.md` | 4 (with citations into 3) |
| Agent briefs (`names/*BRIEF*.md`) | 3 (`agents/`), rewritten provider-agnostic |
| Logs (`*.log`, `bundle_v3_*.apply.log`), `done.txt`, `reports/agent_inputs/`, `legacy/`, old `ghidra/`, `bundle/`, `bundle_v2/` | **not published**; stay in the private workspace |
| `AH024_V0244.SFL`, `FSW006_V203.exe`, Renesas PDFs, Yaesu manuals | not published; 3 links to public sources |
| the owner's own backup file | private; never leaves the workspace |

## 8. Cross-project conventions

- **Confidence tags.** The RE repo keeps **C** (confirmed in code/data) / **I** (inferred). The format repo keeps its `CONFIRMED` / `LIKELY (firmware)` / `PARTIAL` / `UNKNOWN`; firmware-only **C** maps to `LIKELY (firmware)` unless also tested on a radio (hand-off §4.3).
- **Citations.** Firmware evidence is cited as `MAIN fffad8d2` / `SUB ffe6796e` (program + hex address). The format repo cites the RE repo document and address, never a private workspace path.
- **Agent docs.** Each repo that has agent guidance uses `AGENTS.md` at the root (provider-neutral). No `CLAUDE.md`, no tool-specific skill folders in the public repos — except `FTM-150_format`, which already has `.claude/skills/ftm150/`; project 4 adds a neutral `AGENTS.md` and keeps the skill as an optional extra.
- **Licences.** Decoder GPL-3.0-or-later (decided 2026-11-15: the Python decoder was written for this project, and sparerib, which has no Python, is thanked for the inspiration). Extension: upstream states no licence, so the fork shares source and pull requests only, with no prebuilt zip (decided 2026-11-15). RE repo: code (scripts, tools) MIT; write-up and annotations CC BY 4.0 (my call; lets others reuse names with attribution). Format repo stays GPL-3.0-or-later.
- **Identity (user's decision).** Public repos use the user's real name and normal GitHub account for LICENSE copyright lines, and commits use the existing git configuration (the email address is already public on the account; it is not a forbidden string). The builder asks the user for the exact name string and account at the first publish.
- **Python.** Stdlib-only runtimes, minimum **3.11** (`tomllib`) for all new code; a project may raise its minimum when a later feature clearly warrants it (say which feature in `pyproject.toml`). `python3 -I` in all docs, no `cd … &&` in instructions (user preference).
- **Ghidra.** Target Ghidra 12.1.3. Docs and scripts must support both a **native** install (`GHIDRA_INSTALL_DIR`) and the **Flatpak** (the user's setup), with the Flatpak gotchas (no `/tmp`, `$HOME` only, no dot-dirs, `-XX:-UsePerfData`, `-Dapplication.settingsdir`) documented once in project 3.

## 9. Where the documents live

The five designs are in this workspace under `docs/design/specs/`, with the orchestration plan in `docs/design/plans/`. Each project's own design and plan live **in that project** under `docs/design/{specs,plans}/` (originally `docs/design/`), except project 2, whose plan stays in this workspace (the fork carries no FTM-150 material, and the plan is about publishing it).

## 10. Left to the builders

Repo names are settled: `yaesu-sfl`, `ftm150-firmware`, `ftm150-backup`; the RX extension fork keeps upstream's name `rx-proc-ghidra`. Local checkouts: `<yaesu-sfl>`, `<ftm150-firmware>`, `<ftm150-backup>` (after the rename), `<rx-proc-ghidra>` (unchanged). CI provider details, exact file names inside each repo, the wording of the write-up.
