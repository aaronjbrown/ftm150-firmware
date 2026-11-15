# RX SLEIGH / cspec Gap Fixes — Implementation Plan

*Source: RX extension implementation plan, from the firmware workspace. Dated 2026-11-13. Paths made generic; otherwise as written. `bundle/` = old text bundle (unfixed extension), `bundle_v2/` = text bundle with the fixed extension (today `work/bundle/`).*

**Goal:** Make the fork's p-code semantics and calling convention match the RX architecture (RXv1 manual R01US0032EJ0130 + binutils `rx-decode.opc`), and add a big-endian-data language variant, proven by an instruction-level emulation test suite and a whole-firmware regression.

**Architecture:** All CPU/compiler fixes live in the fork (`data/languages/*`). A headless GhidraScript test harness in the fork (`test/`) decodes and single-steps byte vectors under every language variant. Everything specific to the Yaesu firmware (image seeding, bundle export, before/after metrics) stays in the firmware repo (now `tools/regress/` and `ghidra_scripts/`).

**Tech Stack:** SLEIGH, Ghidra 12.1.3 (Flatpak `org.ghidra_sre.Ghidra`), Ghidra headless + `EmulatorHelper`, Java GhidraScript, bash, Python 3 (`python3 -I`).

**Spec:** `design.md` (this directory)

## Global Constraints

- Branch `rx-gap-fixes` of the extension fork (`<fork>`, a clone of `Tim---/rx-proc-ghidra`); one logical fix per commit (upstreamable individually).
- Keep language id `rx62t:LE:32:default`; add `rx62t:BE:32:default` (same processor `RX62T`, same `.pspec`/`.cspec`). One shared `rx62t.sinc`.
- Never touch the installed extension (`<Ghidra user settings>/Extensions/RX62T`). Tests run with `-Dapplication.settingsdir=<stage>/config`.
- Flatpak paths: everything under `$HOME`, no path element starting with `.`; set `JAVA_TOOL_OPTIONS=-XX:-UsePerfData`.
- Decoding must not change (instruction lengths/mnemonics) except for: STZ/STNZ (FC 4B/4F), UTOF Rs,Rd (FC 57), XCHG memory forms.
- No firmware-specific addresses, names or memory maps in the fork.
- Semantics authority: RXv1 manual for RXv1 instructions; binutils `rx-decode.opc` for encodings and RXv2 additions.

## Review Focus

1. **BE variant reads immediates/displacements wrongly** (multi-byte instruction tokens). Expected: identical decode under LE and BE → every vector runs under both languages; `bra_w`, `bra_a`, `mov_l_imm32`, `mov_dsp16` pin 16/24/32-bit tokens (Task 1, Task 9).
2. **A fix to a shared sub-table changes an unrelated instruction** (e.g. `szld_src` is used by ~20 mnemonics). Expected: memory-operand forms unchanged → control vectors for `ADD [R2].L,R1` and `CMP dsp:8[R2].UB,R1` stay in Task 2.
3. **Conditional instructions with flags already set** (STZ/SCcnd/MAX with equal operands, ADC with carry-in). Expected: exact manual semantics → both-polarity vectors in Tasks 3–5.
4. **Shift by 0 / by 31** (SHLL O and C rules "when src is 0, cleared"). Expected: C=O=0 at 0 → `shll_zero` and `shll_31` vectors (Task 7).
5. **Existing projects created with the LE id** must still open and decode identically. Expected: LE id, register names and offsets of R0–R15/PSW/PC unchanged → register-layout assertion (Task 8) + firmware disasm identity check (Task 10).

---

## File Structure

Fork (the extension fork (`<fork>`, a clone of `Tim---/rx-proc-ghidra`)):
- `test/run_tests.sh` — compiles `.sla`s into a staging extension, runs the vector suite headless under each language id, exits non-zero on any failure.
- `test/ghidra_scripts/RxVectorTest.java` — reads vector files, writes bytes, disassembles, emulates one step, asserts; also runs language/cspec structural assertions.
- `test/vectors/*.vec` — test vectors, one file per concern (`control.vec`, `alu_regsrc.vec`, `store_cond.vec`, `multiword.vec`, `minmax.vec`, `bitops.vec`, `shift_div.vec`, `misc.vec`, `endian.vec`).
- `data/languages/rx62t.sinc` — all semantic fixes; tokens gain `endian=little`.
- `data/languages/rx62t.slaspec` — unchanged (LE).
- `data/languages/rx62t_be.slaspec` — new: `define endian=big;` + same registers + `@include "rx62t.sinc"`. (Register/space block factored into `rx62t_common.sinc` included by both slaspecs.)
- `data/languages/rx62t.ldefs` — second `<language>`.
- `data/languages/rx62t.cspec` — R15 removed from inputs, `extrapop="4"`, optional R2:R1 join return.
- `README.md` — languages, BE usage note, how to run tests.

Firmware workspace ((now `tools/regress/` in this repo)):
- `regress.sh` — stages an extension from a given fork checkout, runs the workspace README §7 pipeline for MAIN (LE and BE) and SUB, exports bundles.
- `bundle_metrics.py` — prints the spec §5 metrics table for one or two bundle dirs and the disasm identity diff.
- `ghidra_scripts/FTM150SeedEntries.java` — language-endian-aware (no Endian settings needed under BE).

## Vector file format (used by every task)

One vector per line, `|`-separated, `#` comments, blank lines ignored:

```
name | hex bytes | setup | expected disassembly | expectations | langs
```

- `setup`/`expectations`: space-separated `KEY=VALUE`. Keys: `R0`..`R15`, `SP`, `ACC`-free control regs by name (`PSW`, `FPSW`, `INTB`), flags `C Z S O` (PSW bits 0–3), `memN[addr]=v` (N = 8/16/32, value in *program* endianness), `PC=@+off` (relative to the vector's load address) or an absolute `PC=0x…`. Expectation-only flags: `nostore` (emulator wrote no memory), `nobranch` (instruction p-code has no BRANCH/CBRANCH/BRANCHIND).
- `expected disassembly`: exact `Instruction.toString()`; `-` skips the check.
- `langs`: `both` (default), `le`, `be`.
- Unmentioned registers start at 0; memory is the zero-filled test image. Each vector is loaded at `0x1000 + 0x20*index`; data addresses used by vectors are `0x2000–0x3FFF`.

---

### Task 1: Test harness + control vectors

**Files:**
- Create: `test/run_tests.sh`, `test/ghidra_scripts/RxVectorTest.java`, `test/vectors/control.vec`

**Interfaces:**
- Produces: `test/run_tests.sh [vector-file ...]` (default: all `test/vectors/*.vec`); env overrides `GHIDRA_FLATPAK=org.ghidra_sre.Ghidra`, `GHIDRA_VERSION=12.1.3`, `STAGE=$HOME/rx-proc-test`. Prints per-vector `RXTEST PASS|FAIL <lang> <file>:<name> <detail>` and a final `RXTEST SUMMARY pass=N fail=M`; exit 1 if M>0 or if any language failed to load.
- Produces: `RxVectorTest.java` script args: `<vector files...>`; language ids to test are the ones `run_tests.sh` imports with.

- [ ] **Step 1: Write `control.vec`** (behaviour that is already correct, proves the harness):

```
mov_l_imm32 | fb 12 78 56 34 12 |                 | MOV.L #0x12345678,R1 | R1=0x12345678
add_uimm4   | 62 51             | R1=1            | ADD #0x5,R1          | R1=6 C=0 Z=0 S=0
cmp_eq      | 61 01             | R1=0            | CMP #0x0,R1          | Z=1 C=1
bra_w       | 38 10 00          |                 | -                    | PC=@+0x10
bra_a       | 04 00 01 00       |                 | -                    | PC=@+0x100
mov_dsp16   | ee 21 00 08       | R2=0 mem32[0x2000]=0x55667788 | - | R1=0x55667788
```
(`ee 21 00 08` = `MOV.L dsp:16[R2],R1`, dsp field 0x0800 × 4 = 0x2000.)

- [ ] **Step 2: Write `run_tests.sh`.** Stage: `$STAGE/ext/config/ghidra/ghidra_${GHIDRA_VERSION}_FLATPAK/Extensions/RX62T/{data/languages,Module.manifest,extension.properties(name=RX62T, version=$GHIDRA_VERSION)}`; copy `data/languages/*.{ldefs,pspec,cspec,opinion,slaspec,sinc}`; compile every `*.slaspec` with `flatpak run --command=/app/lib/ghidra/support/sleigh … <slaspec> <sla>` (fail fast on compiler error). Create a 64 KiB zero file `$STAGE/zero.bin`. For each language id listed in `rx62t.ldefs` (parse `id="…"`), run `analyzeHeadless $STAGE/proj p_<n> -import zero.bin -loader BinaryLoader -loader-baseAddr 0 -processor <id> -noanalysis -deleteProject -scriptPath test/ghidra_scripts -postScript RxVectorTest.java <abs vector paths>` with `JAVA_TOOL_OPTIONS="-XX:-UsePerfData -Dapplication.settingsdir=$STAGE/ext/config"`. Grep `RXTEST` lines from output, sum results.

- [ ] **Step 3: Write `RxVectorTest.java`** (`extends GhidraScript`). Per vector: `clearListing`, `setBytes`, `disassemble`; compare text; `EmulatorHelper emu = new EmulatorHelper(currentProgram)`, `emu.enableMemoryWriteTracking(true)`, apply setup (flags by read-modify-write of `PSW`; `memN` via `emu.writeMemory` in `currentProgram.getLanguage().isBigEndian()` order), `emu.writeRegister(PC, addr)`, `emu.step(monitor)`; check expectations (`nostore` ⇔ `getTrackedMemoryWriteSet()` empty; `nobranch` scans `instruction.getPcode()`); `emu.dispose()`. Skip vectors whose `langs` excludes the current language (endian decides `le`/`be`). Print `RXTEST` lines; never throw out of the loop (a thrown exception is a FAIL for that vector).

- [ ] **Step 4: Run** `test/run_tests.sh test/vectors/control.vec`. Expected: `RXTEST SUMMARY pass=6 fail=0` (LE only so far).

- [ ] **Step 5: Commit** — `test: add headless vector harness for RX p-code`.

### Task 2: Register-direct source of memex=UB ALU ops (#1)

**Files:** Modify `data/languages/rx62t.sinc:268` (`szld_src` register case), `:276` (`szldu_src` register case). Create `test/vectors/alu_regsrc.vec`.

- [ ] **Step 1: Failing vectors**

```
cmp_reg_full  | 47 f1    | R1=0x400 R15=0x404       | CMP R15,R1  | Z=0 C=0 S=1
add_reg_full  | 4b 21    | R1=0x100 R2=0x300        | ADD R2,R1   | R1=0x400
and_reg_full  | 53 21    | R1=0xFFFF0000 R2=0x12345678 | AND R2,R1 | R1=0x12340000
mul_reg_full  | 4f 21    | R1=2 R2=0x100            | MUL R2,R1   | R1=0x200
utof_reg      | fc 57 21 | R2=3                     | UTOF R2,R1  | R1=0x40400000
add_mem_l     | 06 88 21 | R2=0x2000 R1=1 mem32[0x2000]=0x100 | ADD [R2].L,R1 | R1=0x101
cmp_mem_ub    | 45 21 04 | R2=0x2000 R1=0x80 mem8[0x2004]=0x80 | CMP 0x4[R2].UB,R1 | Z=1
```
(`06 88 21` = memex form `0000 0110 mi 0010 ld` with mi=L, ld=00, then `rs rd`. The last two vectors are controls that must already pass.)

- [ ] **Step 2: Run** `test/run_tests.sh test/vectors/alu_regsrc.vec` → the first five FAIL (truncated source / UTOF undecodable), the two memory controls PASS.
- [ ] **Step 3: Implement** — register case of `szld_src`: `reg4_4 is mode_ld = 0x3 & reg4_4 { local tmp:4 = reg4_4; export tmp; }` (the local patch); same for `szldu_src`.
- [ ] **Step 4: Run** → all PASS. Run whole suite → no regressions.
- [ ] **Step 5: Commit** — `fix: register source of memex=UB ops is 32-bit, not zext byte`.

### Task 3: SCcnd.L Rd and STZ/STNZ register forms (#2, #6)

**Files:** Modify `rx62t.sinc:1790` (SCcnd.L Rd), `:2085-2104` (STNZ/STZ Rs,Rd). Create `test/vectors/store_cond.vec`.

- [ ] **Step 1: Failing vectors**

```
sceq_l_true  | fc db e0 | Z=1 R14=0x2000 | SCEQ.L R14 | R14=1 nostore
sceq_l_false | fc db e0 | Z=0 R14=0x2000 | SCEQ.L R14 | R14=0 nostore
scne_l_reg   | fc db e1 | Z=1 R14=5      | SCNE.L R14 | R14=0 nostore
sceq_b_mem   | fc d0 e0 | Z=1 R14=0x2000 | -          | mem8[0x2000]=1
stz_taken    | fc 4b ec | Z=1 R14=7 R12=0 | STZ R14,R12  | R12=7
stz_not      | fc 4b ec | Z=0 R14=7 R12=0 | STZ R14,R12  | R12=0
stnz_taken   | fc 4f ec | Z=0 R14=7 R12=0 | STNZ R14,R12 | R12=7
stnz_not     | fc 4f ec | Z=1 R14=7 R12=0 | STNZ R14,R12 | R12=0
stz_imm      | fd 74 e1 05 | Z=1 R1=0     | STZ #0x5,R1  | R1=5
```

- [ ] **Step 2: Run** → SCcnd.L register and STZ/STNZ register vectors FAIL; `sceq_b_mem`, `stz_imm` PASS.
- [ ] **Step 3: Implement** — SCcnd ld=11: own constructor writing `reg4_4 = zext(cc)` (keep display `SC^COND^".L" reg4_4`); FC 4B → `STZ` (Z==1), add FC 4F → `STNZ` (Z==0).
- [ ] **Step 4: Run** → PASS; full suite green.
- [ ] **Step 5: Commit** — two commits: `fix: SCcnd.L Rd writes the register, not [Rd]`; `fix: FC 4B is STZ; add STNZ Rs,Rd (FC 4F)`.

### Task 4: Multi-word arithmetic: ADC, SBB, ROLC, RORC (#7)

**Files:** Modify `rx62t.sinc` ADC (`:495-517`), SBB (`:1769-1785`), ROLC/RORC (`:1632-1656`), macros `setAddCarryFlags`/`setSubtractCarryFlags` if reused. Create `test/vectors/multiword.vec`.

- [ ] **Step 1: Failing vectors**

```
adc_old_carry | fc 0b 42 | R2=1 R4=1 C=1                 | ADC R4,R2 | R2=3 C=0 Z=0 O=0
adc_carry_out | fc 0b 42 | R2=0xFFFFFFFF R4=0 C=1        | ADC R4,R2 | R2=0 C=1 Z=1 O=0
adc_overflow  | fc 0b 42 | R2=0x7FFFFFFF R4=0 C=1        | ADC R4,R2 | R2=0x80000000 O=1 S=1 C=0
adc_imm       | fd 74 22 01 | R2=1 C=1                   | ADC #0x1,R2 | R2=3
sbb_borrow_in | fc 03 42 | R2=5 R4=2 C=0                 | SBB R4,R2 | R2=2 C=1
sbb_no_borrow | fc 03 42 | R2=5 R4=2 C=1                 | SBB R4,R2 | R2=3 C=1
sbb_underflow | fc 03 42 | R2=0 R4=0 C=0                 | SBB R4,R2 | R2=0xFFFFFFFF C=0 S=1
rolc_in       | 7e 54    | R4=1 C=1                      | ROLC R4   | R4=3 C=0
rolc_out      | 7e 54    | R4=0x80000000 C=0             | ROLC R4   | R4=0 C=1 Z=1
rorc_in       | 7e 42    | R2=2 C=1                      | RORC R2   | R2=0x80000001 C=0 S=1
rorc_out      | 7e 42    | R2=1 C=0                      | RORC R2   | R2=0 C=1 Z=1
```

- [ ] **Step 2: Run** → `adc_old_carry`, `adc_imm`, all `sbb_*` except possibly `sbb_no_borrow`, `rolc_in`, `rolc_out`, `rorc_*` FAIL.
- [ ] **Step 3: Implement** per spec §2 #7: capture `zext(C)` into a local before any flag write; compute C/O from the 3-input operation (C for ADC = unsigned carry out of `dest+src+cin`; SBB C = no unsigned borrow of `dest-src-(1-cin)`; O = signed overflow), branch-free.
- [ ] **Step 4: Run** → PASS; full suite green.
- [ ] **Step 5: Commit** — `fix: ADC/SBB/ROLC/RORC carry semantics`.

### Task 5: MAX / MIN (#8)

**Files:** Modify `rx62t.sinc:1188-1233`. Create `test/vectors/minmax.vec`.

- [ ] **Step 1: Failing vectors**

```
max_imm_signed | fd 74 4e ff | R14=0xFFFFFFFE | MAX #-0x1,R14 | R14=0xFFFFFFFF
max_keep       | fd 74 4e ff | R14=5          | MAX #-0x1,R14 | R14=5
max_reg        | fc 13 21    | R1=5 R2=7      | MAX R2,R1     | R1=7
min_signed     | fc 17 21    | R1=5 R2=0xFFFFFFFF | MIN R2,R1 | R1=0xFFFFFFFF
min_keep       | fc 17 21    | R1=1 R2=9      | MIN R2,R1     | R1=1
min_mem_l      | 06 a1 05 61 0c | R6=0x2000 R1=9 mem32[0x2030]=4 | MIN 0x30[R6].L,R1 | R1=4
```

- [ ] **Step 2: Run** → `max_imm_signed`, `max_reg`, `min_signed` FAIL.
- [ ] **Step 3: Implement** signed compares (`s>` / `s<`), MAX keeps the greater; add `ld0_2 != 0b11` to both memex≠UB constructors.
- [ ] **Step 4: Run** → PASS; full suite green.
- [ ] **Step 5: Commit** — `fix: MAX/MIN are signed and MAX selects the greater`.

### Task 6: Bit operations (#9)

**Files:** Modify `rx62t.sinc` BCLR/BSET/BNOT `Rs, dsp[Rd]` (`:608`, `:744`, `:676`) and BNOT `Rs,Rd` (`:686`). Create `test/vectors/bitops.vec`.

- [ ] **Step 1: Failing vectors**

```
bset_reg_mem | fc 60 12 | R1=0x2000 R2=9 | - | mem8[0x2000]=0x02 mem8[0x2001]=0
bclr_reg_mem | fc 64 12 | R1=0x2000 R2=9 mem32[0x2000]=0xFFFFFFFF | - | mem8[0x2000]=0xFD mem8[0x2001]=0xFF
bnot_reg_mem | fc 6c 12 | R1=0x2000 R2=0 | - | mem8[0x2000]=0x01
bnot_reg_reg | fc 6f 12 | R1=0 R2=4      | BNOT R2,R1 | R1=0x10
bset_imm_mem | f0 10    | R1=0x2000      | - | mem8[0x2000]=0x01
```
(`mem32` setup is endian-neutral here because all bytes are equal; `mem8` expectations make the vectors valid under both languages.)

- [ ] **Step 2: Run** → first four FAIL; `bset_imm_mem` PASS.
- [ ] **Step 3: Implement** byte access, bit `Rs & 7`, for the three `Rs, dsp[Rd]` forms; BNOT Rs,Rd `reg4_4 = reg4_4 ^ (1 << (reg0_4 & 31))`.
- [ ] **Step 4: Run** → PASS; full suite green. Record the disassembly text of these forms before/after (must be unchanged).
- [ ] **Step 5: Commit** — `fix: register-numbered bit ops on memory are byte-sized; BNOT Rs,Rd`.

### Task 7: Branch-free SHLL and DIV/DIVU flags (#10, #11)

**Files:** Modify `rx62t.sinc` SHLL (`:1884-1954`), DIV/DIVU (`:882-943`). Create `test/vectors/shift_div.vec`.

- [ ] **Step 1: Failing vectors**

```
shll_ovf      | 6c 31       | R1=0x60000001 | SHLL #0x3,R1 | R1=0x8 C=1 O=1 nobranch
shll_noovf    | 6c 31       | R1=0xF0000000 | SHLL #0x3,R1 | R1=0x80000000 C=1 O=0 S=1 nobranch
shll_zero     | fd 62 21    | R1=5 R2=0 C=1 O=1 | SHLL R2,R1 | R1=5 C=0 O=0 nobranch
shll_31       | 6d f1       | R1=3          | SHLL #0x1f,R1 | R1=0x80000000 C=1 O=1 nobranch
shll3         | fd c3 21    | R2=1          | SHLL #0x3,R2,R1 | R1=8 C=0 O=0 nobranch
div_imm       | fd 74 81 03 | R1=10 O=1     | DIV #0x3,R1  | R1=3 O=0 nobranch
div_neg       | fd 74 81 fd | R1=10         | DIV #-0x3,R1 | R1=0xFFFFFFFD O=0
div_zero      | fd 74 81 00 | R1=10         | DIV #0x0,R1  | O=1 nobranch
divu_imm      | fd 74 91 03 | R1=10 O=1     | DIVU #0x3,R1 | R1=3 O=0 nobranch
```

- [ ] **Step 2: Run** → all `nobranch`/`O=0` expectations FAIL.
- [ ] **Step 3: Implement** O for SHLL as "bits [31 : 31-shift] of the source are not all equal", 0 when shift==0, C cleared when shift==0; DIV/DIVU: `O = (divisor==0) || (signed overflow)`, quotient selected without branches (Rd unchanged when O) and O cleared otherwise. If the emulator traps on divide-by-zero, divide by `divisor + zext(divisor==0)` and select.
- [ ] **Step 4: Run** → PASS; full suite green.
- [ ] **Step 5: Commit** — `fix: branch-free SHLL overflow and DIV/DIVU flags`.

### Task 8: Small semantic slips, XCHG memory, PUSHM order, ACC offset (#12, #14–#16)

**Files:** Modify `rx62t.sinc` SHAR(3) (`:1871`), SWHILE (`:2190-2263`), FTOI/FTOU (`:1122-1134`), XCHG memory (`:2320`, `:2323`), `pushregs`/`popregs` (`:406-468`); `rx62t.slaspec` ACC offset. Create `test/vectors/misc.vec`. Extend `RxVectorTest.java` with a structural check `RXTEST … :layout` asserting no two non-context base registers overlap and that `SP R1..R15 ISP USP INTB PC PSW BPC BPSW FINTV FPSW EXTB` keep offsets 0x00…0x64.

- [ ] **Step 1: Failing vectors + layout check**

```
shar3_flags  | fd a2 21 | R2=2                 | SHAR #0x2,R2,R1 | R1=0 Z=1 C=1
ftoi_trunc   | fc 97 21 | R2=0x3FE00000        | FTOI R2,R1      | R1=1
ftoi_neg     | fc 97 21 | R2=0xBFE00000        | FTOI R2,R1      | R1=0xFFFFFFFF
ftou_trunc   | fc a7 21 | R2=0x3FE00000        | FTOU R2,R1      | R1=1
swhile_b     | 7f 84    | R1=0x2000 R2=0x41 R3=4 mem8[0x2000]=0x41 mem8[0x2001]=0x41 mem8[0x2002]=0x42 | SWHILE.B | R1=0x2003 R3=1 Z=0 C=1
swhile_w     | 7f 85    | R1=0x2000 R2=0 R3=2 | SWHILE.W | R1=0x2004 R3=0
xchg_mem_ub  | fc 40 21 | R2=0x2000 R1=0x1234 mem8[0x2000]=0x7F | - | R1=0x7F mem8[0x2000]=0x34
pushm_order  | 6e 13    | SP=0x3000 R1=0x11 R2=0x22 R3=0x33 | PUSHM R1-R3 | SP=0x2FF4 mem32[0x2FF4]=0x11 mem32[0x2FF8]=0x22 mem32[0x2FFC]=0x33
popm_order   | 6f 13    | SP=0x2FF4 mem32[0x2FF4]=0x11 mem32[0x2FF8]=0x22 mem32[0x2FFC]=0x33 | POPM R1-R3 | SP=0x3000 R1=0x11 R2=0x22 R3=0x33
rtsd_pop     | 3f 13 03 | SP=0x2FF4 mem32[0x2FF4]=0x11 mem32[0x2FF8]=0x22 mem32[0x2FFC]=0x33 mem32[0x3000]=0x1234 | - | R1=0x11 R2=0x22 R3=0x33 SP=0x3004 PC=0x1234
```
(`rtsd_pop`: imm8=3 → 12-byte frame = the 3 saved regs, no locals; PC pops from 0x3000. FTOU and UTOF are RXv2 – keep them.)

- [ ] **Step 2: Run** → `shar3_flags`, `ftoi_*`, `ftou_trunc`, `swhile_*`, `xchg_mem_ub`, possibly `pushm_order`, and `layout` (ACC overlaps EXTB) FAIL.
- [ ] **Step 3: Implement** — SHAR(3) flags from `reg0_4`; FTOI/FTOU use `trunc()`; SWHILE compares the loaded datum with R2 (break when unequal), steps by the size, flags from `tmp - R2`; XCHG memory forms: swap with size per memex (load extended per memex, store the low `size` bytes of Rd); `pushregs` order R15→R1 (descending), `popregs` R1→R15 (ascending) — make the build order explicit with `build pushr15; … build pushr1;` in the constructor body; move `ACC` to offset `0x80`.
- [ ] **Step 4: Run** → PASS; full suite green.
- [ ] **Step 5: Commit** — one commit per mnemonic family (`fix: SHAR #imm,Rs,Rd flags`, `fix: FTOI/FTOU truncate`, `fix: SWHILE semantics`, `feat: XCHG memory forms`, `fix: PUSHM/POPM register order`, `fix: ACC no longer overlaps EXTB`).

### Task 9: Calling convention (#3, #5, #13)

**Files:** Modify `data/languages/rx62t.cspec`. Extend `RxVectorTest.java` with structural check `RXTEST … :cspec`.

- [ ] **Step 1: Failing structural assertions** — for every `PrototypeModel` in `currentProgram.getCompilerSpec().getCallingConventions()`: no input entry is register `R15`; `getExtrapop() == 4`; `__fastcall` input registers are exactly `R1,R2,R3,R4` then stack at offset 4.
- [ ] **Step 2: Run** → `:cspec` FAIL.
- [ ] **Step 3: Implement** — drop the R15 `pentry`; `extrapop="4"` on `__fastcall` and `cdecl`; add 8-byte output `pentry` joining `R2:R1` (`<addr space="join" piece1="R2" piece2="R1"/>`, minsize 5, maxsize 8) **only if** Task 10's metrics do not regress (`in_R*`/`extraout_*` counts, return types); otherwise leave it out and note why in the commit message.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** — `fix(cspec): R15 is not an argument register; extrapop=4` (+ separate commit for R2:R1 if kept).

### Task 10: Big-endian data language variant

**Files:** Create `data/languages/rx62t_common.sinc` (space/register/bit-range defines moved out of `rx62t.slaspec`), `data/languages/rx62t_be.slaspec`; modify `rx62t.slaspec` (`define endian=little;` + `@include "rx62t_common.sinc"` + `@include "rx62t.sinc"`), `rx62t.sinc` (`endian=little` on tokens `opbyte data8 data16 data24 data32`), `rx62t.ldefs`. Create `test/vectors/endian.vec`.

- [ ] **Step 1: Failing vectors** (fail because the BE language does not exist yet → harness reports the missing id as failure once `ldefs` lists it; add ldefs entry first, then vectors fail on decode/semantics until slaspec exists):

```
be_store_l  | e3 21 | R1=0x11223344 R2=0x2000 | MOV.L R1,[R2] | mem8[0x2000]=0x11 mem8[0x2003]=0x44 | be
le_store_l  | e3 21 | R1=0x11223344 R2=0x2000 | MOV.L R1,[R2] | mem8[0x2000]=0x44 mem8[0x2003]=0x11 | le
be_load_b   | cc 21 | R2=0x2000 mem32[0x2000]=0x11223344 | MOV.B [R2],R1 | R1=0x11 | be
le_load_b   | cc 21 | R2=0x2000 mem32[0x2000]=0x11223344 | MOV.B [R2],R1 | R1=0x44 | le
be_load_w   | dc 21 | R2=0x2000 mem32[0x2000]=0x11223344 | MOV.W [R2],R1 | R1=0x1122 | be
```
`ldefs` entry: `processor="RX62T" endian="big" instructionEndian="little" size="32" variant="default" version="1.0" slafile="rx62t_be.sla" processorspec="rx62t.pspec" id="rx62t:BE:32:default"`, description `RX62T/RXv2 (big-endian data, instructions in fetch order)`, compiler `default` → `rx62t.cspec`. (Drop `instructionEndian` if Ghidra 12.1's ldefs schema rejects it.)

- [ ] **Step 2: Run** full suite → BE language run fails (missing sla / wrong values).
- [ ] **Step 3: Implement** the file split and `rx62t_be.slaspec` (`define endian=big;` then the two includes).
- [ ] **Step 4: Run** full suite → every vector passes under **both** ids (control/branch/immediate vectors prove LE tokens under BE).
- [ ] **Step 5: Update `README.md`** — languages table; BE note: "RX in big-endian mode fetches instructions as little-endian 32-bit words, so code in a raw BE flash image is byte-swapped within each word; present code in fetch order (un-swap code regions) and import with `rx62t:BE:32:default` so data reads big-endian"; test instructions (`test/run_tests.sh`); list of fixed semantics.
- [ ] **Step 6: Commit** — `feat: rx62t:BE:32 language (big-endian data, little-endian instruction tokens)` + `docs: README`.

### Task 11 (firmware workspace): whole-image regression and seed script

**Files:** Create `tools/regress/regress.sh`, `tools/regress/bundle_metrics.py`; modify `ghidra_scripts/FTM150SeedEntries.java`. Not in the fork.

**Interfaces:**
- `regress.sh <fork-dir> <out-dir>`: stages the fork's `data/languages` like Task 1 (`$HOME/ftm150-regress/…`), runs headless per the workspace README §7 with pre-scripts `EnableParamId.java` + seed script and post-scripts `FTM150FixSignatures.java` + `FTM150ExportBundle.java <out-dir>/<name>` for: `main_le` (`FTM-150_MAIN_EXP_V0103.SFL.FFF80000.ghidra.bin`, `rx62t:LE:32:default`, base `0xFFF80000`, `FTM150SeedEntries`), `main_be` (same file, `rx62t:BE:32:default`), `sub` (`FTM-150_SUB_V0102.SFL.FFE00000.flash.bin`, LE, base `0xFFE00000`, `FTM150SubSeed`). Deletes its staging project afterwards.
- `bundle_metrics.py <bundleA> [<bundleB>]` prints, per bundle: function count, `in_R15`, `in_stack_*` functions, `unaff_retaddr*`, "Removing unreachable block", `halt_*`, writes through `in_R1x` in functions containing `SC..L`; and with two bundles, the list of addresses present in both `disasm.asm` whose instruction text differs.

- [ ] **Step 1:** Make `FTM150SeedEntries` endian-aware: if `currentProgram.getLanguage().isBigEndian()`, read dwords with `getInt` and create `PointerDataType` everywhere (no `EndianSettingsDefinition`), and the `const_BE` block comment no longer says to set Endian manually. LE behaviour unchanged.
- [ ] **Step 2:** Write `bundle_metrics.py`; run on the old bundle → reproduces spec §5 "Today" column (in_R15 8 / 1,295; unreachable 625 / 655).
- [ ] **Step 3:** Write `regress.sh`; run it against the branch → `bundle_v2/{main_le,main_be,sub}`.
- [ ] **Step 4:** Run `bundle_metrics.py bundle/main bundle_v2/main_le`, `… bundle/sub bundle_v2/sub`, `… bundle_v2/main_le bundle_v2/main_be`. Pass criteria (spec §5): `in_R15` ≈ 0; MAIN unreachable-block warnings ↓ >80%; no `SC..L`-related stores; `FUN_fff8671c` compare shows `0x405`/`0x404`; disasm differences only at STZ/STNZ/UTOF/XCHG addresses; `main_le` vs `main_be` disasm identical. Spot-check 5 of the mixed-width RAM addresses in `main_be` decomp.
- [ ] **Step 5:** Decide #13 (R2:R1) from these metrics (Task 9 Step 3), re-run if changed.
- [ ] **Step 6:** Write results to `regression.md` (this directory) (metrics table before/after, decisions).

### Task 12: Final review

- [ ] Run `test/run_tests.sh` (all vectors, both languages) → `fail=0`.
- [ ] Whole-branch review (`git log --oneline master..rx-gap-fixes`, `git diff master --stat`); confirm no firmware-specific content in the fork (`grep -rniE 'ftm|yaesu|fff8|ffe0' data test README.md` → empty).
- [ ] Hand over: how to install the built extension into Ghidra (copy staged `data/languages` incl. `.sla` over the installed extension after backing it up) — **do not install without explicit go-ahead-ahead**.
