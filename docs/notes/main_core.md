# MAIN core: startup, scheduler, vectors, helpers, peripherals

*Source: MAIN startup, scheduler, vectors, helpers and peripherals. Dated 2026-11-15. Cleaned copy of the workspace findings file.*

Sources: `work/bundle/main/{decomp.c,disasm.asm,functions.tsv,globals.tsv}` and `FTM-150_MAIN_EXP_V0103.SFL.FFF80000.flash.bin`
(tables read big-endian). Names are in `annotations/main/main_core.tsv` (288 functions, 233 globals/registers).
Ownership: I did **not** name anything in the EEPROM driver (fff96b00–fff99200) or backup/link/clone code (fffac000–fffaf000), or the
SCI1/SCI6 registers. I2C pin registers 0x8C00C/0x8C027/0x8C02C/0x8C04C are also left to `main_eeprom`.

## 1. Target part and clocks

| Evidence | Conclusion |
|---|---|
| `reset_entry` writes **EXTB** (`MVTC R14,EXTB`, fff80014) and FPSW | RXv2 or RXv3 core with an FPU (both have EXTB; SUB, an RXv2 part, writes it too). **CONFIRMED** |
| Register addresses: SCKCR 0x80020, SCKCR3 0x80026, PLLCR 0x80028, OPCCR 0x800A0, MOSCWTCR 0x800A2, SWRR 0x800C2, ROMWT 0x8101C, MOFCR 0x8C293, HOCOPCR 0x8C294, DPSBYCR 0x8C280, DPSBKR0 0x8C2A0, RTC RCR3/RCR4 0x8C426/8, DA 0x88040, TPU 0x88100, S12AD/S12AD1 0x89000/0x89100, ICU GRPBL0 0x87630, SLIBXR128 0x87780 | Same layout as the **RX65N / RX651 / RX72M / RX72N / RX66N** group. With EXTB, it is an RXv3 member of that group: **RX66N / RX72N / RX72M** (RX671 is also possible). **INFERRED** |
| Pattern of populated INTB slots (below) matches the RX65N-group vector list (USB 34/35, RSPI/QSPI/SDHI/MMCIF 38–45, RIIC0/2 52–55, SCI0–12, GROUPxx 106–113, DMAC/OST/EXDMAC 120–127, PERIB/PERIA 128–255) | same as above. **INFERRED** |
| PLLCR=0x1700 (×12, main oscillator), MOFCR=0x20 (8–16 MHz drive), SCKCR=0x22C22222 (ICLK=PCLKA..D=FCLK=BCLK=PLL/4), ROMWT=0 | ICLK = PCLK = **48 MHz from a 16 MHz crystal**. **CONFIRMED** by the beep DDS: pitch table `fff85594` holds Hz values (440, 523, 587…), and increment = Hz×0x3EF only gives those frequencies at fs = 48 MHz/2880 = 16 666.7 Hz (TPU3 TGRA=2879, PCLK/1). |

Timer bases (`tpu_init` fff90ce8, PCLK 48 MHz):

| TPU | TCR | TGRA | Rate | Use |
|---|---|---|---|---|
| 0 | 0x03 (PCLK/64, free-run) | – | 750 kHz count | timestamps for IRQ5/7/10/13 edge ISRs |
| 1 | 0x22 (PCLK/16, clear on A) | 37499 | **80 Hz (12.5 ms)** | `isr_tpu1_tgi1a`: beep sequencer + soft timers; also polled (TSR1.TGFA) as the boot-time delay |
| 2 | 0x22 | 1499 | **2 kHz (0.5 ms)** | `isr_tpu2_tgi2a`: band-task scheduler tick |
| 3 | 0x20 (PCLK/1) | 2879 | **16.67 kHz** | `isr_tpu3_tgi3a`: DDS tone/beep sample output to the DAC |
| 4 | 0x20 | 9999 | 4.8 kHz | not started in tpu_init |
| 5 | 0x20 | 39999 | 1.2 kHz | `fffaed17` (vec 131, main_backup) |

No CMT, IWDT or WDT register is accessed anywhere (globals.tsv has no 0x88000–0x8803F entries). **There is no watchdog refresh in the
application.** If a watchdog is running it would have to be set up by OFS0 in the bootloader area (not in this image). **CONFIRMED (absence)**

## 2. Boot sequence

1. `reset_entry` fff80000 (EXTB[31]): USP=0x1410, ISP=0x4410, EXTB=FFFF9F78, INTB=FFF86318, FPSW=0x100, call `startup_init_sections`,
   PSW=0x00010000 (I=1, supervisor, ISP), call `main`, then `BRK` (→ `isr_brk_wait`: WAIT/RTE). **CONFIRMED**
2. `startup_init_sections` fffba41e (CC-RX `_INITSCT`):
   - BTBL `fff86300`..`fff86318`: (start,end) pairs; clears 0x0004–0x040B with `SSTR.B`. Two other entries are empty (4,4).
   - DTBL `fff862dc`..`fff86300`: (src,src_end,dst) triples; copies fff86718..fff8671c (4 bytes) to 0x040C with `SMOVF`. (`FUN_fff86718`
     in functions.tsv is really these 4 data bytes, not code.)
   - RAM layout: C sections 0x4–0x40F, user stack 0x410–0x1410, interrupt stack 0x1410–0x4410. **CONFIRMED**
   - `fff858c8` holds 13 linker section-boundary constants (fff80100, fff853e6, fff858c8, fffba648×4, 0x410, fff862dc, fff86300,
     fff86318×3). The task tables start right after it at fff858fc. **INFERRED** (`__sectop/__secend` constants)
3. `main` fff8fda9:
   - spin until `[0x80000].0` = 1 (SYSTEM.MDMONR, the MD pin level; see open_H3.md)
   - `clk_init` (HOCO off, OPCCR high-speed, sub-clock/RTC off, main osc, PLL, SCKCR/2/3, ROMWT)
   - `sys_enable_modules` (MSTPCRA/B release: DA, TPU, S12AD×2, SCI1, SCI6)
   - `ram_clear_globals` (0x30000–0x3FFFF zeroed, **all application globals live here, not in C BSS**)
   - `port_init`, `adc_init`
   - power checks: PC0 (`0x8C04C.0`) low → `pwr_off_or_reset`; `adc1_read(8)` < 0x39 → off; > 0xF2 → `pwr_shutdown` (supply under/over-voltage)
   - EEPROM load/check (fff982f1, fff99302, fff9803e: main_eeprom)
   - boot reason from `SYSTEM_DPSBKR0` (0x8C2A0): 1 = woke from deep standby (power key) → `g_sys_flags|=2`; 2 = software reset → `|=1`;
     otherwise sets 3, and powers down again unless `[0x39851]==0xAA`
   - wait for the power key (P33 = `PIDR3.3`) to be held for 50 delays, otherwise `pwr_enter_standby`
   - SCI init fff90c31, `SCI6.SCR=0x30`, fff983f8, `tpu_init`; poll TPU1 TGFA 80×12.5 ms (= 1 s) for the power key
   - link handshake on SCI6 (fff9863f, fffa6fae, fffa68a1, fffa6a53), alternating buffers 0x36b68/0x36aa0 for up to 20 tries; `pwr_shutdown` if no answer
   - fff99146, port outputs, `fff90555` (clone-cable detect on SCI1 → `[0x397cc].4`)
   - `sys_init_and_run` fff90069 → `main_loop` (never returns; `main` would only return to the BRK if it did)
4. `sys_init_and_run`: 200× `delay_short`, `dac_init`, fff9065c, fff8af36, fff90e03 (unknown peripheral at 0xC1280/0xC1600), masks IRQ5/7/10/13,
   enables TPU3/2/1 TGIA (TSR=0xC0, TIER=0x41, IR128–130 cleared, IER10 bits 0–2), band/scheduler setup (`sched_set_band0_task(5)`,
   `sched_set_band1_task(5)`, `sched_set_sub_state(0)`, `sched_set_link_state(0)`, `sched_set_main_state(0)`), `irq14_enable`, then
   `main_loop` (fff9027f) or, in clone mode, `main_loop_clone_mode` (fff902c7, entered through fff902c7 from the `[0x397cc].4` branch).

## 3. Scheduler (cooperative, interrupt-ticked)

`main_loop` fff9027f, forever:
```
fff92b96();  fff91a59();  fffad7fb();  fffa189d();
(*g_task_main_fn /*0x300fc*/)();
if (g_sys_flags & 8) { g_sys_flags &= ~8; (*g_task_band0_fn /*0x30164*/)(); }
if (g_sys_flags & 4) { g_sys_flags &= ~4; (*g_task_band1_fn /*0x30168*/)(); }
(*g_task_sub_fn /*0x30100*/)();
fff95297();  fffa68ca();  fffabf24();   /* fffabf24 runs (*g_task_link_fn 0x300e4)() */
```
| Machine | Fn ptr | State | Table | Setter by state / by pointer |
|---|---|---|---|---|
| main | 0x300fc | 0x3956a | fff85dc8 | `sched_set_main_state` fffafdd4 / `sched_set_main_handler` fffafdfd |
| sub | 0x30100 | 0x39572 | fff85d88 | `sched_set_sub_state` fffafd9d / `sched_set_sub_handler` fffafdc6 |
| link | 0x300e4 | 0x395c1 | fff85cc8 | `sched_set_link_state` fffabf9b / `sched_set_link_handler` fffabfc4 |
| band 0 | 0x30164 | 0x3056a | fff858fc | `sched_set_band0_task` fff8fcf4; period `sched_set_band0_period` fff89c2b (0x30571/0x39562) |
| band 1 | 0x30168 | 0x3057a | fff85914 | `sched_set_band1_task` fff8fd29; period `sched_set_band1_period` fff89c42 (0x30581/0x39563) |

Band tasks run when `isr_tpu2_tgi2a` (2 kHz) counts their down-counter to 0, reloads it and sets `g_sys_flags` bit 3 / bit 2. **CONFIRMED**
`main_loop_poll_once` fff9034d and `main_loop_poll_once_b` fff9030e are single passes used inside busy waits.
`isr_tpu1_tgi1a` (80 Hz) runs `snd_beep_tick` and `tick_soft_timers` (fff918d7: decrements soft timers, sets `[0x3979a].5` which
`fff95297` consumes in the loop, and alternates `[0x3979d].4/.5` events consumed by fff91a59). **CONFIRMED**

Band indexing: `band_select_ofs` fff96ae8 (125 callers) sets the dword `g_band_ofs` 0x30188 to 0 when `g_sys_flags(0x393cc).5`=1, else 0x10.
Code then indexes per-band arrays with the low byte 0x3018B (`(&DAT_000304f8)[(byte)DAT_00030188]`). So the decompiler's
`(byte)DAT_00030188` means "current band × 0x10". **CONFIRMED**

## 4. Helpers (most-called functions)

There are **no out-of-line C runtime helpers** in MAIN: no memcpy, memset, strcpy or long/64-bit mul/div calls. The compiler inlines
copies as byte loops, uses `DIVU`/`EMUL` directly, and uses `SMOVF`/`SSTR` only in `startup_init_sections` (plus one `SMOVF` in
fffac3bb). There are also no save/restore helpers for the 0x3017C–0x30187 "virtual registers": functions read and write them in place.
Note that 0x30180 also carries pointer arguments between functions (for example `band_get_cur_rec_ptr` leaves its result there). **CONFIRMED**
(I scanned the disassembly for SMOV*/SSTR/SCMPU/RMPA/DIV and ranked the callers in functions.tsv.)

Top callers, outside the other ranges:

| Addr | Callers | Name | Evidence |
|---|---|---|---|
| fff96ae8 | 125 | band_select_ofs | above |
| fff91453/143b/144d/1435/145f/1465/146b/1441/1459/1412/1427/142e | 84/77/67/35/26/16/8/… | snd_beep_NN | `MOV.L #id,R1; BSR fff91471; RTS` |
| fff91471 | 18 | snd_beep_play(id) | copies 0xFF-terminated pattern from `g_beep_seq_ptrs[id-1]` (fff85bf4, 53 entries, ids 1-0x35) to 0x3877b, sets `g_beep_state`=1 |
| fff96713 | 51 | band_get_cur_rec_ptr (I) | selects 0x30238…0x302d8 record into vreg 0x30180 |
| fffafdc6/fdd4/fd9d/fdfd, fffabf9b/bfc4 | 25/16/13/12/11/9 | sched_set_* | table loads above |
| fff91149 | 21 | snd_beep_stop | |
| fff966c4 | 16 | stub_nop | 4×NOP, RTS |
| fff96582 | 12 | delay_short | 10× `delay_nops` (232 NOPs; corrected, Ghidra had cut the run after 17) |
| fff969b8 | 9 | bin_to_bcd | `(v/10)<<4 | v%10` |
| fff9109e | 8 | snd_tone_off | DADR1=0x800 |
| fff9654a / fff96562 | – | delay_loop(n) / delay_long(n) | n iterations / n×0x2580 iterations |
| fff96290 / fff961db | – | adc1_read / adc0_read | ADANSA0 = mask, ADST, wait, select ADDRn |
| fff9034d | 8 | main_loop_poll_once | |

The other frequent functions (fffb6d01 display build, fff89409/fff86fc1/fff86c7b band/VFO update, fffb8e86 text-line copy to 0x386a0,
fffa68ca display/link refresh, fffb11a8…) are application logic, so I left them for the topic tables.

Beep/tone engine: pattern bytes `[d d d d | b p p p]`: bit 7 = tone on, bits 6..4 = duration index into `g_beep_dur_table` fff8246e
{4,8,16,32,40,56,120,72}×12.5 ms, bits 3..0 = pitch index into `g_beep_pitch_hz` fff85594 (Hz). `snd_tone_on` sets the DDS increment
= Hz×0x3EF. `isr_tpu3_tgi3a` adds it to the phase at 0x30124 and outputs `g_sine_table[phase>>16]` to `DA.DADR1`. DADR0 carries a
second tone (0x300c0/0x300c4, set up by fffb4d97). **CONFIRMED**

Power: `pwr_off_or_reset` fff90695 (PC0 high → DPSBKR0=2 + SWRR=0xA501 software reset; else → deep standby), `pwr_deep_standby`
fff9077f (SBYCR.SSBY, DPSBYCR=0x83, DIRQ3 wake = power key P33 whose PFS gets ISEL in fff9081c, DPSBKR0=1, WAIT),
`pwr_shutdown` fff906cd, `pwr_enter_standby` fff9072f, `pwr_shutdown_sequence` fff90e73 (I). **CONFIRMED** except where marked.

## 5. Interrupt vector table (INTB = FFF86318)

Slots 1–15, 17, 19, 20, 22, 24, 25, 32, 33, 36, 37, 46–51, 56, 57, 91, 118 and 119 are **0** (no source on this part; that also matches
the RX65N group). Every other slot points to a 2-byte `RTE` stub in fffba4ad–fffba645 (`isr_unused_vNNN`), except:

| Vec | Handler | Name | Source (how verified) |
|---|---|---|---|
| 0 | fffba4a9 | isr_brk_wait | BRK/INT0; WAIT;RTE |
| 60 | fffacb7f | (main_backup) | SCI1 RXI1: IR060 0x8703C/IER07.4/IPR060 used with SCI1 regs 0x8A020 |
| 61 | fffacc65 | (main_backup) | SCI1 TXI1: IR061/IER07.5 |
| 69 | fffb6336 | isr_irq5_edge | IRQ5: IR069 0x87045, IRQCR5 0x87505, IER08.5 |
| 71 | fffb6304 | isr_irq7_edge | IRQ7: IR071 0x87047, IRQCR7, IER08.7 |
| 74 | fffb62a0 | isr_irq10_edge | IRQ10: IR074 0x8704A, IRQCR10, IER09.2 |
| 77 | fffb62d2 | isr_irq13_edge | IRQ13: IR077 0x8704D, IRQCR13, IER09.5 |
| 78 | fff8fd7a | isr_irq14_power_down (I role) | IRQ14: IRQCR14=4 falling, IPR078=15, IER09.6 (`irq14_enable`) |
| 86 | fffa6ed5 | isr_sci6_rxi | reads SCI6 SSR/RDR 0x8A0C4/5; IR086 0x87056 |
| 87 | fffa6e84 | isr_sci6_txi | writes SCI6 TDR 0x8A0C3; IR087 0x87057 |
| 110 | fffba468 | isr_icu_groupbl0 | reads ICU.GRPBL0 0x87630: bit3 → fffacbef (SCI1 ERI1, main_backup), bit13 → `isr_sci6_eri` fffa6fed. GENBL0 0x87670 set in SCI init |
| 128 | fffb5640 | isr_tpu3_tgi3a | SLIBXR128=0x1C; clears TPU3.TSR.0 |
| 129 | fff90f8f | isr_tpu2_tgi2a | SLIBXR129=0x18; clears TPU2.TSR.0 |
| 130 | fff916c6 | isr_tpu1_tgi1a | SLIBXR130=0x14; clears TPU1.TSR.0 |
| 131 | fffaed17 | (main_backup) | SLIBXR131=0x25 (TPU5 TGI5A); uses TPU5 TSR 0x88165 |

The SLIBXR codes step by 4 per TPU channel (TPU1=0x14, TPU2=0x18, TPU3=0x1C, TPU5=0x25 = TPU3+5+4), which is consistent with
PERIB numbering of TGIA sources (5 sources for TPU0/3, 4 for the others). **CONFIRMED** from the handlers that clear the matching TSR.

The IRQ5/7/10/13 edge ISRs each read `TPU0.TCNT` (the 750 kHz free-running count), set `I`, and call fffb6368 (history 0x30518, band
0x3986e) or fffb63be (history 0x30538, band 0x3987e) depending on `[0x39796].3`. They store the period between edges. They are
probably tone or data demodulator inputs (the receivers' squelch-tone/packet comparator outputs) for the two bands. **INFERRED**
Pins (from the PFS writes in port_init): P15/P17 (IRQ5/7), P55 (IRQ10), PC6/PC0 (IRQ13/14). **CONFIRMED** from the ISEL bits and the RX65N/RX72N 144-pin tables (open_OE.md).

The full 256-slot dump with the RX65N-group source names is in the comments of each `isr_unused_vNNN` row in the TSV. These source names are **INFERRED**.

## 6. Exception table (EXTB = FFFF9F78)

| Entry | Handler | Name |
|---|---|---|
| 0–19, 22, 24, 26–29 | fffba4a7 | exc_unused (RTE) |
| 20 privileged instruction | fffba49d | exc_privileged_instr (RTE) |
| 21 access exception | fffba49f | exc_access (RTE) |
| 23 undefined instruction | fffba4a1 | exc_undefined_instr (RTE) |
| 25 floating point | fffba4a3 | exc_floating_point (RTE) |
| 30 NMI | fffba4a5 | isr_nmi (`BRA` self) |
| 31 reset (FFFF9FF4, `image_reset_ptr`) | fff80000 | reset_entry |
| FFFF9FF8 (`image_checksum`) | 0x30A264B5 | image checksum word, not a vector; the image ends at FFFF9FFB |

## 7. Peripheral registers named

Names follow Renesas iodefine (`SYSTEM_SCKCR`, `ICU_IR069`, `ICU_IER08`, `ICU_IPR078`, `ICU_IRQCR14`, `ICU_SLIBXR128`, `TPU3_TSR`,
`DA_DADR1`, `S12AD1_ADDR3`, `PORT3_PIDR`, `MPC_P33PFS`, `MPC_PWPR`, `RTC_RCR3`…). Only registers that appear in globals.tsv were
named. I marked as `I` the ones whose exact offset I could not confirm against a manual: S12AD ADSSTRn, DPSIER0/DPSIFR0/DPSIEGR0, DPSBKR0
and GENBL0. I left these unnamed: 0x80000 (polled bit 0 at boot, probably MDMONR), 0x89066, 0x89160/63/6E (used once by fff9651b
in clk_init under MSTPA16), 0xC1280 and 0xC1600–0xC1610 (fff90e03, together with PMR of port D bit 4). They may be a part-specific block.
