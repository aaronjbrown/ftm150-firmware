# rx-proc-ghidra (Tim--- fork): SLEIGH / cspec gap fixes

*Source: RX extension design, from the firmware workspace. Dated 2026-11-13. Paths made generic; otherwise as written.*

Date: 2026-11-13 · Base: `Tim---/rx-proc-ghidra` `master` @ `1862cc6` (the remote has nothing newer)
Driver: reverse engineering the Yaesu FTM-150 firmware (`FTM-150_MAIN_EXP_V0103.SFL`, `FTM-150_SUB_V0102.SFL`).
Status: **draft for review. Nothing has been changed in the extension.**

## 1. Intent

The fork decodes nearly every instruction these two images use. Its **p-code semantics** and
**calling convention** contain bugs, and those bugs make the decompiler print plausible but wrong C:
phantom peripheral writes, comparisons against truncated constants, inverted conditional moves, and phantom
arguments. For reverse engineering this is worse than an obvious failure, because conclusions get built on
those outputs. This spec ranks those defects by how much they distort analysis of the files in this
repository, then specifies the fixes.

The question to ask of every change: **"Does the decompiler's C now mean what the CPU does?"**
Gains in prettiness count for less.

### Reference sources

- binutils `opcodes/rx-decode.opc` (sourceware HEAD, fetched 2026-11-13). This is an authoritative
  machine-readable encoding table for RXv1/v2/v3, and every encoding claim below was checked against it.
- The Renesas RX Family Software Manuals (RXv1/RXv2/RXv3) for semantics. They are not on disk, so their
  section numbers are not cited. Where semantics matter, the binutils simulator (`sim/rx/rx.c`) is the
  executable tie-breaker.

### Evidence base

The evidence comes from the baseline text bundle (`{main,sub}`, unfixed extension) (disasm + decomp of all 1,762 MAIN / 1,574 SUB
functions) and from raw bytes in the `*.flash.bin` images. Every finding is labelled **CONFIRMED** (seen
in this firmware's bytes or decompiler output) or **INFERRED** (seen in the SLEIGH source, with no instance or
effect observed yet).

> **Caveat that affects existing work:** the bundle was generated on **2026-11-10 08:06**. The local
> `szld_src` patch (item 1) went into the installed extension on **2026-11-11 20:49**. The bundle, and any finding
> derived from it, was therefore produced **with the byte-truncation bug active**.

## 2. Ranked findings

Severity reflects RE impact on *these* images: how wrong the output is × how often it occurs × whether
it sits in code we care about (backup/clone, SD writer, settings memory, link protocol).

| # | Tier | Defect | MAIN | SUB | Status |
|---|---|---|---|---|---|
| 1 | **P0** | Register-direct source of "memex=UB" ALU ops truncated to `zext(Rs:1)` | 473 insns / 193 fns | 2,352 insns / 510 fns | CONFIRMED. Fixed locally, not in the fork |
| 2 | **P0** | `SCcnd.L Rd` stores to memory at `[Rd]` instead of writing `Rd` | 13 | 70 | CONFIRMED |
| 3 | **P0** | cspec: `R15` listed as 5th argument register | 2 fns | 326 fns | CONFIRMED |
| 4 | **P0** | MAIN runs big-endian. The LE-only language misreads multi-byte data and mixed-width RAM | 242 const_BE multi-byte reads; 181 RAM addrs accessed at mixed widths | n/a | CONFIRMED (feasibility spike compiled) |
| 5 | **P1** | cspec `extrapop="unknown"`. RX callers clean up stack arguments, so the value is a fixed 4 | ? | 158 fns with `in_stack_*`, ~750 `unaff_retaddr*` | INFERRED (verify) |
| 6 | **P1** | `STZ Rs,Rd` (FC 4B) decoded as `STNZ`, and the real `STNZ Rs,Rd` (FC 4F) is missing | 0 | 3 | CONFIRMED |
| 7 | **P1** | Multi-word arithmetic wrong: `ADC` uses the *new* carry, `SBB` adds the borrow, `ROLC`/`RORC` don't rotate through C | 0 | ADC 19, SBB 13, ROLC 33, RORC 10 | CONFIRMED in source; instances in SUB |
| 8 | **P1** | `MAX` computes min. `MAX` and `MIN` both compare unsigned | 0 | 3 | CONFIRMED |
| 9 | **P1** | `BSET/BCLR/BNOT Rs,[mem]` use 32-bit access (should be byte, bit = Rs&7). `BNOT Rs,Rd` XORs with the bit *number* | BNOT R,R: 2 | 0 | CONFIRMED in source |
| 10 | **P2** | `SHLL` O-flag logic uses internal branches, which causes "Removing unreachable block" noise | 195 of 210 warning fns | 118 of 124 | CONFIRMED |
| 11 | **P2** | Branchy `DIV/DIVU` overflow handling, and O/C left stale on the normal path | 11 fns | 29 fns | CONFIRMED |
| 12 | **P2** | Register map: `ACC` (0x64, 8 bytes) overlaps `EXTB` (0x64) | used at reset | — | CONFIRMED |
| 13 | **P2** | 64-bit integer returns (`R2:R1`) not modelled | — | runtime helpers | INFERRED |
| 14 | **P3** | Small semantic slips: `SHAR #i,Rs,Rd` sets flags from Rs; `SWHILE` compares the pointer, not the data, and `.W/.L` step by 1; `FTOI/FTOU` use `round()` instead of truncation; `SAT`/`DIV` flags | — | SWHILE 0 | CONFIRMED in source, 0 or rare uses |
| 15 | **P3** | Unimplemented or missing: `XCHG` memory forms (`unimpl`), DSP/accumulator family (MAC*/MUL*/MVFAC*/RACW…/EMACA…), `RMPA`, `SATR`, RXv3 `BFMOV/BFMOVZ/SAVE/RSTR/XOR Rs,Rs2,Rd`, double-precision FPU | 0 | 0 | CONFIRMED absent; no instance in real code |
| 16 | **P3** | `PUSHM`/`pushregs` may push in ascending order (hardware pushes Rd2 first, so Rs ends up lowest) | many | many | INFERRED. Affects only the layout of saved-register slots |

The two P0 items with the highest leverage are **#1 and #2**. Both are a few lines each, and both remove
outright false statements from the decompiler output.

### Detail and fix for each item

**#1 Register source truncation.** The "memex = UB" opcode forms (`ADD/SUB/CMP/AND/OR/MUL/DIV/DIVU/EMUL/EMULU/
MAX/MIN/TST/XOR/XCHG/ITOF` with ld=11) set `mode_mi = 4`, and `szld_src` then routes register-direct through
`szrs3`, which applies `zext(Rs:1)`. The byte extension belongs only to memory operands, so a register operand
should always be the full 32 bits.
Evidence: `FUN_fff8671c` `CMP R15,R1` with R15 = 0x404 decompiles as `(uint)(param_1 + DAT_0000040c) < 5`.
Fix: adopt the local patch as is (`szld_src: reg4_4 is mode_ld = 0x3 & reg4_4`). Apply the same treatment
to `szldu_src`, which has no `mode_sz=4` register constructor, so `UTOF Rs,Rd` (FC 57) cannot decode.

**#2 SCcnd.L Rd.** `szld_dst` exports the *value* of Rd for ld=11, and the constructor then does `*:4 szld_dst = …`.
Evidence: `FUN_fff90555`, a TX-complete wait loop, decompiles as `*in_R14 = 1; … Ram0008a024 = 1;`, a write
to SCI1.SSR that the code never performs. Fix: give the ld=11 form its own constructor that assigns
`reg4_4 = zext(cc)`.

**#3 R15 as an argument.** In the CC-RX ABI, arguments go in R1–R4 and R15 carries the struct-return address.
Evidence: every call to `FUN_ffe72ce1` shows `in_R15` as argument 5, and the real 5th argument is at `[SP]`.
Fix: remove the R15 `pentry` from `__fastcall`. Optionally model the struct-return pointer in R15 (for example with
Ghidra's `<pentry … storage="hiddenret">` / return-by-pointer) if the targeted Ghidra version supports it on this
prototype. **Builder's call.**

**#4 Big-endian data language (new variant).** In BE mode the RX fetches instructions as little-endian
words, so the hybrid image (code un-swapped, data left BE) presents instructions as a linear LE byte stream
and data as BE. SLEIGH can express this directly: `define endian=big;` (data memory) with every
instruction token declared `endian=little`. Ghidra's own `AARCH64instructions.sinc` uses this pattern.
**Spike result:** the fork's `.sinc` compiles unchanged except for `endian=little` on the five tokens, with
the same 42 NOP-constructor warnings. Runtime decode has not been tested yet.

The workspace README's claim that BE "can't be expressed in SLEIGH" holds only for the *word-swapped fetch*,
which the hybrid image already handles. What this variant gains:
- Byte/word reads of words written as `.L` resolve to the correct byte, at the 181 directly addressed mixed-width
  RAM locations plus all struct-offset cases (not counted).
- The 242 multi-byte reads from `const_BE`, the INTB/EXTB tables and the code-pointer tables read natively,
  so the per-datum *Data → Settings → Endian: Big* workaround is no longer needed.
- `FTM150SeedEntries`'s BE-table special-casing becomes unnecessary. Keep the script working with both languages.

**#5 extrapop.** Callers pop their own stack arguments (`BSR.A ffe72ce1` / `ADD #4,SP`), and
`RTS`/`RTSD` release only the callee's own frame plus the return address. Set `extrapop="4"` on all
prototypes. Expected effect: `in_stack_*` / `unaff_retaddr` counts in SUB fall. This is **INFERRED**, so measure
before and after. If they don't fall, the remaining cause is mis-seeded "functions" over data (for example
`FUN_ffe3c760`, which is a table decoded as `BRK`/`SUB [SP].B` runs). That is a script and seeding issue, out of
scope here.

**#6 STZ/STNZ.** binutils: `1111 1100 0100 1011 rsrc rdst  stz` and `… 0100 1111 …  stnz`.
Evidence: `ffe8e189: fc 4b ec` is shown as `STNZ R14,R12`. Fix: rename the existing constructor to
STZ with a Z==1 condition, and add STNZ for FC 4F. Use a branch-free select
(`Rd = (Rs & -zext(Z)) | (Rd & -zext(!Z))`) or keep `goto inst_next`. Either is acceptable.

**#7 Multi-word arithmetic** (SUB's FAT/exFAT and runtime helpers rely on 64-bit math):
- `ADC`: capture `c = zext(C)` before any flag write. Then `Rd = Rd + src + c`; C = carry from the 3-input
  add; O = signed overflow of the 3-input add. Applies to all 3 forms.
- `SBB`: `Rd = Rd - src - zext(!C)`. Flags are computed from the same 3-input subtraction.
- `ROLC`: `new = (Rd << 1) | zext(C_old)`, C = old bit 31. `RORC`: `new = (Rd >> 1) | (zext(C_old) << 31)`,
  C = old bit 0.

**#8 MAX/MIN.** `MAX`: `if (src s> Rd) Rd = src`. `MIN`: `if (src s< Rd) Rd = src`. Preferably branch-free.
Also add `ld0_2 != 0b11` to the memex≠UB constructors so they match the other ops.

**#9 Bit ops.** For a memory destination with a register bit number, the operand is a byte and the bit is
`Rs & 7` (binutils: `BWL(BSIZE)`). For `BNOT Rs,Rd`: `Rd ^= 1 << (Rs & 31)`.

**#10/#11 Branch-free flags.** Rewrite the `SHLL` O-flag computation without labels (for example
`O = (original s>> (31 - shift)) != 0 && != -1`, i.e. "the shifted-out bits plus the result MSB are not all equal",
expressed with shifts and comparisons), with shift=0 giving O=0. Do the same for `DIV/DIVU` (`O = divisor==0 ||
overflow`, result chosen without a branch, and O cleared otherwise). Success criterion: MAIN's unreachable-block
warnings drop by more than 80%.

**#12 Register map.** Move `ACC` to a free offset (for example 0x80). If RXv2 accumulators are added later (#15),
define `ACC0`/`ACC1` at that point.

**#13 64-bit returns.** Add an output `pentry` that joins `R2:R1` for 8-byte values (Ghidra `<pentry minsize="5"
maxsize="8"><addr space="join" piece1="R2" piece2="R1"/></pentry>`) if it doesn't destabilise the
"single return register" behaviour that Tim--- deliberately chose in `e669231`. **Builder's call:** keep it only if
the regression metrics (§5) don't get worse.

**#14–#16** are worth fixing while touching the files. Each is small, and none blocks the current RE work.
#15 should stay limited to what can be verified against binutils: implement `XCHG` memory forms (atomic
swap, trivial) now, and leave the DSP/RXv3/DFPU set to a later spec unless a target image needs it.

## 3. Goals, non-goals, anti-goals

**Goals**
- The P0 and P1 items fixed in the fork's `rx62t.sinc` / `rx62t.cspec`, plus a BE language variant.
- A repeatable regression check that proves the decompiler output improved on both FTM-150 images.
- The existing `rx62t:LE:32:default` ID kept, so existing projects (`ftm150`, `ftm150_sub`) keep opening.

**Non-goals**
- Changes to the Java loader/analyzer, or rebuilding `RX62T.jar`.
- Firmware-specific memory maps in `.pspec`. Those stay in `FTM150SeedEntries`.
- Fixing mis-seeded functions over data (a script problem).
- Full RXv2 DSP / RXv3 / DFPU coverage (#15, beyond `XCHG`).
- Re-auditing the backup-format findings. This is a **follow-up task** this work enables (§6).

**Anti-goals (failure even if it "works")**
- Any change that alters *decoding* (instruction lengths or mnemonics) for byte sequences outside the targeted
  constructors. Disassembly of both images must be byte-for-byte identical except at the
  STZ/STNZ and UTOF addresses.
- Fixes that trade correctness for prettier output, for example dropping flag effects that later branches read.
- Breaking the LE language while adding BE.

## 4. Constraints

- Ghidra 12.1.3 (Flatpak). Build `.sla` with
  `flatpak run --command=/app/lib/ghidra/support/sleigh org.ghidra_sre.Ghidra <slaspec> <sla>`.
  Paths must be under `$HOME`, with no element starting with `.`.
- Test with `-Dapplication.settingsdir=$HOME/<dir>/config` so the installed extension is never touched
  (the workspace README §7).
- Keep changes on a branch of the local clone the extension fork (`<fork>`, a clone of `Tim---/rx-proc-ghidra`), one logical fix per
  commit, so each can be offered upstream separately.
- BE variant: a new `rx62t_be.slaspec` (`define endian=big;` then `@include "rx62t.sinc"`), plus a second `<language>`
  in `rx62t.ldefs` with id **`rx62t:BE:32:default`**, the same processor name, `.pspec` and `.cspec`. The `endian=little`
  attribute goes on the tokens in the shared `.sinc`. It has no effect for LE, so a single `.sinc` serves both.
  *(My call. It keeps one source of truth.)*

## 5. Verification

1. **Encoding unit check (no Ghidra GUI):** a headless GhidraScript that, for a table of hex byte sequences
   (taken from `rx-decode.opc` patterns and from real addresses in this firmware), asserts the mnemonic and
   operands, and prints the p-code. Cases to cover at minimum: `CMP R15,R1`; `ADD R2,R1`; `SCEQ.L R14`;
   `fc 4b ec` (STZ); `fc 4f ec` (STNZ); `ADC R4,R2`; `SBB R4,R2`; `ROLC R4`; `RORC R2`;
   `MAX #-1,R14` (`fd 74 4e ff`); `MIN 0x30[R6].L,R1` (`06 a1 05 61 0c`); `BSET R2,[R1]`; `BNOT R2,R1`; `SHLL #3,R1`.
2. **Semantics:** for the arithmetic items (#7, #8, #10, #11), check that the p-code results match
   binutils `sim/rx` (or hand-computed tables) for edge inputs (carry in 0/1, 0x7FFFFFFF, 0x80000000, shift 0/31).
   The builder chooses the harness. Ghidra's `EmulatorHelper` in a headless script is the obvious one.
3. **Whole-image regression:** re-run the workspace README §7 headless pipeline plus `FTM150ExportBundle` with the old
   and new extension, then diff the metrics:

| Metric (from bundle) | Today (MAIN / SUB) | Target |
|---|---|---|
| `disasm.asm` mnemonics differing | — | only at STZ/STNZ/UTOF sites |
| `in_R15` | 8 / 1,295 | ≈0 / ≈0 |
| `in_stack_*` functions | 0 / 158 | report; expected ↓ |
| "Removing unreachable block" | 625 / 655 | ↓ > 80% (MAIN) |
| decomps containing writes through `in_R1x` after `SCcnd` | ≥1 / ? | 0 |
| `FUN_fff8671c` compare constant | `< 5` | `< 0x405` |

4. **BE variant:** import `FTM-150_MAIN_EXP_V0103.SFL.FFF80000.ghidra.bin` as `rx62t:BE:32:default`, then check:
   (a) the instruction listing is identical to the LE import across the `code` block; (b) dwords in the INTB table at `FFF86318`
   read as `FFF8xxxx`/`FFFxxxxx` addresses with no endian override; (c) a sampled `MOV.B` that reads the high byte of a word
   stored as `.L` now decompiles as a byte-offset access consistent with BE (spot-check 5 of the 181 addresses).

## 6. Follow-ups this unblocks (out of scope)

- Regenerate the text bundle with the fixed extension, and re-check claims in
  `link_protocol.md`, `sub_sd_writer.md`, `main_backup_content.md` and `CLNFTM150nn_dat_format.md` (both in the ftm150-backup repo) that rest on
  register-register compares, masks or sizes (#1), on boolean results (#2), or on 5+-argument calls (#3).
- Re-import MAIN under the BE language, then simplify `FTM150SeedEntries`.
- Update the workspace README §8 (the fork-change table, and the "BE can't be expressed" note).

## 7. Left to the builder

The exact p-code formulations; whether a conditional uses `goto inst_next` or a branch-free select; the test
harness (Java or Python GhidraScript); commit granularity within "one logical fix per commit"; the hidden struct-return
modelling (#3) and the `R2:R1` return (#13), both judged by the §5 metrics.
