## What this changes

<!-- Which tables, specs or docs, and which address range or topic. -->

## Checklist

- [ ] Every new or changed name is tagged **C** (confirmed) or **I** (inferred), honestly. Promoting **I** to **C** edits the row in place and says why.
- [ ] Each row's comment gives the evidence: addresses (`MAIN fff…` / `SUB ffe…`), callers, constants or strings that support the name.
- [ ] New work goes into a new topic table (`main_<topic>.tsv` / `sub_<topic>.tsv`) rather than into an existing range table, where possible.
- [ ] `python3 -I tools/names_check.py` and `python3 -I tools/privacy_scan.py` pass locally (CI runs them too).
- [ ] No firmware, decoded images, Ghidra projects, bundles, backup files, home paths or decompiler output longer than 15 lines.

## Local check against the firmware (when names or types change)

CI has no firmware, so it cannot check that `func` rows are real function entries in a fresh analysis.
Paste the output of:

```
python3 -I tools/rebuild.py --work work --steps names,check
```

<details><summary>output</summary>

```
(paste here)
```

</details>
