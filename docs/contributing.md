# Contributing

Contributions are names, types, findings and corrections, sent as pull requests. This page says what a good PR looks
like and what is checked. The mechanics of writing and applying annotations are in [`workflow.md`](workflow.md).

## 1. Scope of a PR

- A PR changes `annotations/` and/or `docs/`. Changes to `tools/`, `ghidra_scripts/` or `tests/` are welcome too, but
  in their own PR with tests.
- Keep one PR to one topic or one address range: "name the DTMF encoder", "type the Bluetooth device record", "fix the
  PLL register names". A PR that touches a few hundred rows across unrelated subsystems is hard to review.
- If a finding changes what the write-up says, update the chapter in [`docs/writeup/`](writeup/) in the same PR, and
  put the long evidence in [`docs/notes/`](notes/).
- Open questions are tracked as GitHub issues (labels `main`, `sub`, `decompiler`), seeded from
  [`open-questions.md`](open-questions.md). Reference the issue in your PR.

## 2. New topic tables vs editing range tables

The range tables (`main_rA`–`main_rF`, `sub_rS1`–`sub_rS7`) and the variable tables (`main_vM?`, `sub_vS?`) came from
the first, coverage-oriented naming pass. Leave them alone except for promotions and corrections (§3).

- **New work goes into a new topic table**, `annotations/main/main_<topic>.tsv` or `annotations/sub/sub_<topic>.tsv`.
  This keeps diffs readable and makes ownership clear.
- **Add the new table to [`annotations/apply-order.toml`](../annotations/apply-order.toml).** Topic tables are listed
  by name; only the range, variable, open-item and `*_gui_*` tables are matched by wildcards. A table that is not in
  the apply order is never applied.
- If your name replaces one in a range table, do not leave both: either edit the range row, or delete it and add yours
  to the topic table. `names_check.py` fails on an address with two names.
- New types go into a new or existing `.spec` file; a new spec file also needs an entry in `apply-order.toml`, before
  the `*_merge.spec` of its program.

## 3. C and I, and promoting I to C

Every row is tagged:

- **C**: confirmed. You saw it in the code or data: the constant, the register write, the caller that passes the value.
- **I**: inferred. A reasonable reading that you did not verify end to end.

Be honest with `I`. About a third to more than half of each range's names are `I`, and many of those are hypotheses.
A wrong `C` is worse than a vague `I`, because later work builds on it.

**Promoting `I` to `C`** edits the row in place: change the confidence and rewrite the comment so it carries the
evidence, with addresses (the call site, the constant, the table entry). Say in the PR description what you checked.
The same goes for a name you correct: the comment says why the old reading was wrong.

The write-up follows the same rule: every claim is tagged **C** or **I** and cited as `MAIN fffad8d2` or
`SUB ffe6796e`.

## 4. Privacy and what never goes into the repo

The repo must stay free of anything that cannot be redistributed or that is private. Never commit:

- firmware files or decoded images (`*.SFL`, `*.bin`, `*.srec`), Ghidra projects (`*.gpr`, `*.rep/`), text bundles
  (`bundle*/`, `decomp.c`, `disasm.asm`) or anything else under `work/`;
- decompiler output longer than 15 lines (short snippets that illustrate a point are fine);
- radio backup files (`*.dat`) or anything taken from your own radio: its settings, channels, names or serial data.
  In prose, refer to backup files generically, e.g. `CLNFTM150nn.dat`;
- home-directory paths, user names or email addresses in docs, comments or examples (write `~/ftm150-work`).

`tools/privacy_scan.py` enforces most of this:

```bash
python3 -I tools/privacy_scan.py            # all tracked and untracked, non-ignored files
python3 -I tools/privacy_scan.py docs/x.md  # just some files
```

It prints `path:line: rule: excerpt` for each hit and exits 1. The rules: files over 1 MiB, binary files, forbidden
extensions, specific backup file names, home paths, more than 15 consecutive decompiler-like lines in `docs/`, and any
literal string listed in an untracked `.privacy-extra.txt` at the repo root (git-ignored; put your own call sign, name
or paths there). Exemptions live in `tools/privacy_allow.txt`; adding one needs a reason in the PR.

## 5. What CI checks, and what you must run locally

CI runs without firmware, on every PR:

| Check | Command |
|---|---|
| Lint | `ruff check .` |
| Tests | `python3 -I -m pytest tests -q` |
| Names tables | `python3 -I tools/names_check.py` (rows, clashes, duplicate names, and `func` addresses against the committed `functions.tsv`) |
| Privacy | `python3 -I tools/privacy_scan.py` |

Run all four locally before you push.

CI cannot run Ghidra, so it cannot see whether a name or type actually applies. **When you change names or types,
run the apply steps locally and paste the output into the PR** (the PR template asks for it):

```bash
python3 -I tools/rebuild.py --work work --flatpak --steps names,check
```

(or `--steps types,names,check` after a spec change; `--ghidra DIR` for native Ghidra). Look in
`work/logs/<prog>-names.log` for rows that did not apply and in `work/logs/<prog>-check.log` for typed rows that do
not match.

## 6. Working with agents

If you use AI agents for naming work, read [`AGENTS.md`](../AGENTS.md) and the briefs in [`agents/`](../agents/). The
same rules apply to their output as to yours: one owner per address range or topic, TSV output, honest `I`, evidence
in every comment, and a human review before the PR.
