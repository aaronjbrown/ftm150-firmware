# Fanning out naming work to parallel agents

This directory holds brief templates for naming work that is split across several agents running at the same time. The
pattern works with any agent tool, or with several people. The briefs are plain prompts: fill in the parameters,
give one brief to each worker, and collect the TSV files they write.

Every function in both images already has a name. Use these briefs to redo a range on a new firmware version, to name
what is still unlabelled, or to settle a batch of open items.

| Brief | Use it for | Writes |
|---|---|---|
| [`range-brief.md`](range-brief.md) | naming the unnamed `FUN_` functions in one MAIN address range | `annotations/main/main_r<ID>.tsv` + a notes file |
| [`range-brief-sub.md`](range-brief-sub.md) | the same for SUB | `annotations/sub/sub_r<ID>.tsv` + a notes file |
| [`variable-brief.md`](variable-brief.md) | naming the unlabelled `DAT_`/`PTR_` variables in one work list | `annotations/<prog>/<prog>_v<ID>.tsv`, notes, optional spec fragment |
| [`open-items-brief.md`](open-items-brief.md) | checking open items and proposing exact edits | `annotations/<prog>/<prog>_o<ID>.tsv` + a notes file with verdicts |

## Parameters

Each brief uses the same placeholders:

| Placeholder | Meaning | Example |
|---|---|---|
| `<PROGRAM>` | `main` or `sub` | `main` |
| `<ID>` | a short job ID, unique in this run | `D`, `S3`, `MB`, `OA` |
| `<RANGE or TOPIC>` | the ownership boundary: an address range, a work list or a topic | `fffa2000`–`fffabfff` |
| `<OUTPUT TSV>` | the one names table the job writes | `annotations/main/main_rD.tsv` |
| `<OUTPUT NOTES>` | the one notes file the job writes | `docs/notes/main_rD.md` |
| `<WORK LIST>` | (variable and open-item jobs) the TSV of rows to handle | `work/reports/MB.tsv` |

## How a run works

1. **Prepare the inputs.** Run `tools/rebuild.py` so that `work/bundle/<prog>/` and `work/images/` exist. For variable
   jobs, export the unlabelled report with `ghidra_scripts/FTM150Unlabelled.java`, classify it with
   `tools/unlabelled_classify.py`, and split the `real` rows into one work list per job.
2. **Split the work.** Give each job an ownership boundary that does not overlap any other: an address range, a work
   list, or a topic. Write the boundary into the brief. A job names only what is inside its boundary.
3. **Fan out.** Start one worker per brief. Workers read the text bundle and the ROM images only. They never run Ghidra
   and never open a Ghidra project, so any number can run at once.
4. **Collect.** Each worker writes its own TSV and its own notes file, and nothing else.
5. **Check.** Run `python3 -I tools/names_check.py`. It reports malformed rows, addresses that are not function entries,
   and name clashes across tables. Expect clashes on the boundaries (interrupt handlers, power functions, RAM mirrors).
   Settle each one by reading the disassembly, not by picking the more confident-sounding job.
6. **Apply once, with a single writer.** Close Ghidra. Then apply all tables in one run, in the order given in
   `annotations/apply-order.toml` (`tools/rebuild.py --steps names`, or `--apply-to` for an existing project). Only one
   process may write to a Ghidra project at a time.
7. **Re-export and review.** Export the bundle again and spot-check the `I` rows.

## Why results are appended incrementally

Each brief tells the worker to append rows to its TSV as it goes, not to write the file at the end. In one run, a usage
limit stopped all 13 range jobs at once, before any of them had written anything, and all of that work was lost. With
incremental output, a stopped job leaves a valid partial table, and a new job can continue from the last row.

## Rules every brief repeats

- Text bundle and ROM images only. No Ghidra, no project copies.
- Stay inside the ownership boundary. Leave anything outside it alone, and mention it in the notes file instead.
- **C** only when the code or data shows it; otherwise **I**. A wrong confident name is worse than an honest guess.
- Cite addresses for every claim (`MAIN fff…`, `SUB ffe…`).
- Never name MAIN `0x3017C`–`0x30187`. These are compiler temporaries ("virtual registers"), not globals. The only names there are `g_scratch_r0`, `g_scratch_r1` and `g_scratch_r2` (`0x3017C`, `0x30180`, `0x30184`), which say just that; add no others.
- Names must be unique per program, across every table in `annotations/<prog>/`.

## Lessons from earlier runs

Workers made factual errors that the cross-check caught. For example, `MAIN fff90555` was named as a SUB handshake
but is a probe on the PC port; `SUB ffe7347a` was named as a tick but is a one-shot timer interrupt. Verify any role
that two jobs disagree on in the disassembly before applying.
