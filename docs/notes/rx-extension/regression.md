# RX extension fixes: whole-firmware regression (2026-11-13)

*Source: whole-firmware regression of the RX extension fixes. Dated 2026-11-13. `bundle/` = old text bundle (unfixed extension); `bundle_v2/` = text bundle with the fixed extension. Today the bundle lives in `work/bundle/`.*

**Extension:** the extension fork (`<fork>`, a clone of `Tim---/rx-proc-ghidra`), branch `rx-gap-fixes` (18 commits on Tim--- `1862cc6`; each commit is
green on its own under `test/run_tests.sh`).

**Pipeline:** `tools/regress/regress.sh <fork> <out>`, i.e. the workspace README §5:
- MAIN: `FTM-150_MAIN_EXP_V0103.SFL.FFF80000.ghidra.bin` as `rx62t:BE:32:default`
- SUB: `FTM-150_SUB_V0102.SFL.FFE00000.flash.bin` as `rx62t:LE:32:default`

Since 2026-11-23 `regress.sh` stages the fork revision's `-local` zip and runs `rebuild.py`'s import and analysis. MAIN is imported from `flash.bin`. Up to extension 0.4.0 the loader un-swapped the code and so loaded the same bytes as the `ghidra.bin` used here (01-firmware-files §1.2). Since 0.5.0 it loads `flash.bin` as stored, and the `RX:BE:32:RXv3` language fetches the code words byte-reversed. The bundle metrics hardly change between the two ([`../equivalence.md`](../equivalence.md#rebuild-with-extension-050)), so these numbers stay comparable.

Metrics come from `tools/regress/bundle_metrics.py`.

**Baseline:** the old text bundle (`bundle/`), built 2026-11-10 with the **unpatched** fork, MAIN loaded with the LE language. This is
CONFIRMED by file dates and by `FUN_fff8671c` decompiling to `< 5` instead of `< 0x405`.

An intermediate run, built before the MOVU fix, is kept in the workspace's legacy folder (not published) for reference only.

## Results

| Metric | MAIN old | MAIN new (BE) | SUB old | SUB new |
|---|---|---|---|---|
| functions | 1762 | 1761 | 1574 | 1595 |
| `in_R15` | 8 | 0 | 1295 | 5 |
| functions with `in_stack_*` | 0 | 0 | 158 | 33 |
| `unaff_retaddr*` | 0 | 0 | 751 | 2 |
| all `in_*`/`unaff_*` | 23 | 10 | 4163 | 334 |
| "Removing unreachable block" | 625 | 142 | 655 | 36 |
| functions with that warning | 210 | 9 | 124 | 4 |
| `halt_*` calls | 1 | 0 | 0 | 0 |
| SCcnd.L functions storing through `in_R1x` | 3 | 0 | 5 | 0 |
| `FUN_fff8671c` compare | `< 5` | `< 0x405` | — | — |

**Disassembly identity** (addresses present in both bundles):
- MAIN: 74,485 addresses, **0 differ**.
- SUB: 95,150 addresses, **3 differ**. `ffe8e189`, `ffe8e632` and `ffe8eade` changed from `STNZ` to `STZ` (`FC 4B`), as intended.

**MAIN function count:** 1762 → 1761 because `FUN_fffba648` is gone. That bogus function lived in FF fill and was
seeded by the old seed script from the linker's section table at `FFF858D4`, whose entries repeat the end-of-code
address. It was also the source of the one `halt_baddata`.

## What changed for analysis

- **Register-register operations — CONFIRMED.** Compares, masks and arithmetic on two registers are no longer
  truncated to a byte (193 MAIN / 510 SUB functions use such operations). `MOVU.B/W Rs,Rd` still zero-extends.
  Findings that quote constants or masks from `bundle/` decompiles of those functions should be re-checked against
  the text bundle (`work/bundle/`).
- **Boolean results — CONFIRMED.** `SCcnd.L` results are register values again, and a false condition stores 0.
  The fake write to SCI1.SSR in `FUN_fff90555` is gone.
- **SUB calls — CONFIRMED.**
  - Calls no longer carry a phantom 5th argument `in_R15`.
  - The stack-depth artifacts (`unaff_retaddr`, `in_stack_*`) mostly disappear. This comes from `extrapop=4` and the
    `RTSD #imm,Rd-Rd2` fix (SP had been computed from register values).
  - The 33 SUB functions still showing `in_stack_*` were later traced to missing stack arguments in their prototypes, not to tables decoded as code ([open_OD.md](../open_OD.md)). With those added, none is left.
- **MAIN under `rx62t:BE:32:default` — CONFIRMED.**
  - Decoding is identical, and data now reads big-endian. Example: a byte read of `0x3018B` was
    `DAT_00030188._3_1_` (the top byte, which is wrong) under LE. It is now `(byte)DAT_00030188`, the low byte, in
    1,120 places.
  - `FTM150SeedEntries` reads INTB/EXTB from the reset code (`FFF86318` / `FFFF9F78`) and seeds 220 interrupt and
    31 exception handlers.
  - It also creates 4 code-pointer tables (413 pointers) as ordinary pointers.
- **Remaining MAIN warnings — explained in [open_OD.md](../open_OD.md) and since fixed.** 135 of the 142 came from waits on `g_wait_timer`, which an interrupt changes. The 142 unreachable-block warnings left in MAIN sit in 9
  dispatcher functions (the `fffb3dae` family), on ordinary `CMP`/`BNE` over RAM bytes. No instruction-internal
  branches are involved.

## Decisions

- **No R2:R1 64-bit return model** (spec #13). Neither image has any `extraout_R2` artifacts.
- **MAIN must be loaded with `rx62t:BE:32:default`.** The seed script refuses the LE language, and it refuses images
  whose vector tables are word-swapped, such as the retired `make_hybrid.py` output.

## Follow-ups

- Re-check the claims in the following files that depend on register-register compares or masks, boolean results,
  or calls with 5+ arguments:
  - `link_protocol.md`
  - `sub_sd_writer.md`
  - `main_backup_content.md` (in the ftm150-backup repo)
  - `CLNFTM150nn_dat_format.md` (in the ftm150-backup repo)
