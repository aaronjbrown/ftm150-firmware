# SUB core: runtime library, boot sequence, vector map, RX variant (range S7)

*Source: SUB range S7, `ffe8f000`–end (runtime, boot, vectors, RX variant). Dated 2026-11-14. Cleaned copy of the workspace findings file.*

Names: `annotations/sub/sub_rS7.tsv` (216 func rows, 355 peripheral-register globals). All 208 `FUN_` entries at
`ffe8f000`+ are named (0 left). Rows for ISR/startup functions that S1/S2/S3/S6 had already named were dropped
from S7 to avoid duplicate addresses. Where S7 disagrees with another range, see "Conflicts" below.

## 1. Runtime library (ffe8f000-end of code)

Only 9 real routines; the other 199 entries are 2-byte `RTE` vector stubs (section 3).

| addr | name | semantics (doubles = R1 lo : R2 hi, second operand R3 lo : R4 hi) |
|---|---|---|
| ffe8f08e | rt_dcmp_gt | returns (a > b) 0/1; NaN gives 0; +0 == -0 |
| ffe8f102 | rt_dcmp_ngt | returns !(a > b) (a <= b or unordered; NaN gives 1) |
| ffe8f17a | rt_itod | int R1 -> double R1:R2 (bias 0x41E) |
| ffe8f1c0 | rt_dtoi | double -> int, truncates, saturates at 0x7FFFFFFF/0x80000000 |
| ffe8f210 | rt_dmul | double multiply, round-to-nearest-even, handles Inf/NaN/denormals |
| ffe8f39e | rt_localeconv | returns &locale struct (RAM 0x5BBB8); printf reads the decimal point from +0x2C |
| ffe8f3c1 | rt_dscale | Dinkumware `_Dscale(ushort *px, int lexp)` (ldexp core); +Inf constant at 0x5BC80 |
| ffe8f550 | rt_dunscale | Dinkumware `_Dunscale(short *pex, ushort *px)` (frexp core) |
| ffe8f5bb | rt_dnorm | Dinkumware `_Dnorm` (normalises denormals) |
| ffe8eb9a / ffe8eb9e | rt_dscale_thunk / rt_dunscale_thunk | `BRA.A` thunks |

All double-op callers are in the printf float formatter (ffe8e09d/ffe8e74f, S6). Doubles are only used for
`%f/%g` output. The other soft-float helpers (dadd/ddiv, 64-bit div) sit below ffe8f000 (ffe8ec74-ffe8eeab, S6).

## 2. Boot sequence

```
reset_entry ffe00000 (EXTB[31]):
  USP=0x80000, ISP=0x68000, EXTB=0xFFFD7F78, INTB=0xFFE3D96C, FPSW=0x100
  sys_clock_init  ffe43746   PRCR=A50B; RTC.RCR3.RTCEN=0; SOSCCR=1; MOSCWTCR=0x53; MOSCCR=0;
                             PLLCR=0x1F00 (x16), PLLCR2=0; OPCCR=0; SCKCR=0x21C22222 (ICLK=PLL/2, FCLK/BCLK/PCLKA-D=PLL/4);
                             SCKCR2=0x31 (UCLK=PLL/4); SCKCR3=0x0400 (PLL); LOCOCR=1
  rt_initsct      ffe8d2cd   B clear table ffe3d954..ffe3d96c: [0xE6D4..0x5A23C) [0xE38C..0xE6BA) [0x4..0xE1D0)
                             D copy table ffe3d930..ffe3d954: ffe3df40..ffe3f9d4 -> 0x5A23C; ffe3df28..df40 -> 0xE6BA; ffe3dd6c..df28 -> 0xE1D0
  PSW = 0x00010000 (I=1)
  sub_main        ffe71990 (R1=0)    -- S2 name
  BRK  -> INTB[0] isr_brk_wait ffe8f67b (WAIT; RTE)
sub_main: samples PIDR1.2 1000x (power key?), checks DPSBKR0==2 / P45 -> sys deep-standby path ffe43ca1,
  then about 25 init calls (sd_subsystem_init, serial_init_all, sys_extbus_init ffe43b47, USB ffe70e41, ADC ffe6e24c,
  MTU6 ffe6dd9d, ...) and finally sub_main_loop ffe71b3a: for(;;){ ffe8cf27(); ffe6641f(); sd_task(); }
```
Clock arithmetic: with SCKCR2 UCLK=PLL/4 having to be 48 MHz, PLL = 192 MHz, so the crystal is 12 MHz (x16).
That gives ICLK 96 MHz and PCLKA/PCLKB 48 MHz. This is consistent with the timers: TPU4 at PCLK/16/3000 = 1 kHz,
CMT3 at PCLK/8/60000 = 100 Hz, and MTU6 at PCLKA/3000 = 16 kHz (the audio sample clock).

## 3. Vector map (INTB 0xFFE3D96C). Every slot not listed is either 0 or a unique `isr_unused_vNNN` RTE stub.

| vec | source (RX64M/RX71M numbering) | handler |
|---|---|---|
| 0 | BRK | isr_brk_wait ffe8f67b |
| 44 | SDHI SBFAI | isr_sdhi_sbfai |
| 60/61 | SCI1 RXI1/TXI1 | sci1_rxi_isr / sci1_txi_isr (S1) |
| 62/63 | SCI2 RXI2/TXI2 (MAIN link) | sci2_rxi_isr / sci2_txi_isr |
| 68, 72, 78, 79 | IRQ4, IRQ8, IRQ14, IRQ15 | isr_irqN_encoder (S7): quadrature decode, counters 0xE3B6/0xE3B4/0xE3B2/0xE3B8 |
| 86/87 | SCI6 RXI6/TXI6 | sci6_rxi_isr / sci6_txi_isr (S1) |
| 90 | USB0 USBR0 | isr_usb0_resume (S2) |
| 104/105 | SCIFA10 RXIF10/TXIF10 (regs at 0xD0040) | scifa10_rxi_isr / scifa10_txi_isr (S1) |
| 110/111 | GROUPBL0/BL1 | isr_groupbl0 / isr_groupbl1 |
| 112 | GROUPAL0 (bit8 SCIFA10 TEIF, bit9 ERIF) | isr_groupal0 |
| 123 | DMAC3I | isr_dmac3 |
| 128 | PERIB sel 0x21 (TPU4) | isr_tpu4_tgia4_tick (S7): 1 ms counter 0x5A2C0 |
| 129 | not configured | isr_unused_v129 ffe661a1 |
| 130 | PERIB sel 2 (CMT3 CMI3) | isr_cmt3_soft_timers (S2): 7 soft timers at 0x5A190 |
| 134 | PERIB sel 0x40 (S12ADI0) | isr_adc_rec_sample (S2) |
| 135 | PERIB sel 0x0F (TPU0) | isr_tpu0_tgia (S1) |
| 136 | PERIB sel 0x1C (TPU3) | sys_tick_isr (S3) (S7 reading: TPU3 one-shot, see Conflicts) |
| 146 | PERIB sel 0x3E (USB0 USBI0) | isr_usb0 (S2) |
| 210 | PERIA sel 0x1E (MTU6 TGIA6) | isr_mtu6_play_sample (S2) |

The selector values come from the ICU_SLIBXR128/130/134/135/136, SLIBR146 and SLIAR210 writes in the init functions
ffe611d8, ffe6ff7c, ffe6e24c, ffe43ed0, ffe7340b, ffe70e41 and ffe6dd9d.

EXTB 0xFFFD7F78: [20] exc_privileged_insn, [21] exc_access, [23] exc_undefined_insn, [25] exc_fpu, [30] exc_nmi
(all bare RTE), [31] reset_entry, and every other slot exc_dummy ffe8f679.

## 4. RX variant evidence: RXv2, RX64M/RX71M class rather than RX65N/RXv3
- Software double-precision library (rt_dmul and the others) means there is no double-precision FPU, so the core is not RXv3.
- Interrupt stack at 0x68000 and user stack at 0x80000 give 512 KB of contiguous RAM at 0, as on RX64M/RX71M.
  RX65N-2MB splits its RAM (256 KB plus 384 KB at 0x800000).
- The UART at 0xD0040 has a 16-bit SCFSR at +8, SCFRDR at +0xA and SCLSR.ORER at +0x12, which is the SCIFA layout.
  Vectors 104/105 = SCIFA10 RXIF10/TXIF10 and GRPAL0 bits 8/9 = TEIF10/ERIF10 match the RX64M/RX71M table.
- Other peripherals fit both families: SDHI at 0x8AC00 on vector 44, USB0 (USBb) at 0xA0000, TPU0-5, MTU3a with MTU6,
  dual S12AD, external bus CS1/CS6 (SYSCR0=0x5A03).

## 5. Conflicts and integration notes
- ffe7347a, S3 name `sys_tick_isr`: the handler clears TPU3.TSR.TGFA and IR136, then **stops TPU3** (TSTR.CST3=0) and
  sets TCNT3=0 before calling ffe71b48. That is a one-shot timeout, not a periodic tick. The real 1 ms tick is
  vector 128, TPU4, `isr_tpu4_tgia4_tick`.
- ffe43ca1, S1 name `sys_pin_init_misc`: the function sets SBYCR.SSBY, DPSBYCR.DPSBY and DPSIER0 bit1 under the PRCR
  unlock, so it is deep-software-standby entry with IRQ1 as the wake source. It is called from sub_main on the
  power-off path. A better name would be `sys_enter_deep_standby`.
- 0x8C2A0/0x8C2A3 = SYSTEM_DPSBKR0/3 (deep-standby backup registers). sub_main uses them to tell a cold boot from a
  wake-up.
- Unidentified peripheral addresses (left unnamed): 0x89073-0x8907A, 0x89090-0x8909C, 0x89161-0x8919E (S12AD extras),
  0x8C297/0x8C298, 0xC1A4C. The values 0x90020, 0xB00xx, 0xF0094, 0xF423F/0xF4240/0xFFFFF are const-data/immediate
  false positives, not registers.
- Settings/SD: nothing in this range touches settings storage. The only RAM state here is the C-library
  locale/Inf constants in the D section.
