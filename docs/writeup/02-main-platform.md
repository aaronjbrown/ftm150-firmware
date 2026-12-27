# 2. MAIN platform: core, clocks, timers and the main loop

## 2.1 Which chip?

The service manual is not public, so the part number has to come from the code.

| Evidence                                                                                                                                                   | Conclusion                                                                    | Tag   |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- | ----- |
| `reset_entry` (MAIN fff80000) writes the **EXTB** register and FPSW                                                                                        | an RXv2 or RXv3 core with an FPU (both have EXTB)                            | **C** |
| clock, mode, RTC, DAC, TPU, ADC and ICU register addresses (SCKCR `0x80020`, PLLCR `0x80028`, DPSBKR0 `0x8C2A0`, GRPBL0 `0x87630`, SLIBXR128 `0x87780`, …) | the RX65N / RX651 / RX72M / RX72N / RX66N register layout; ADSAM, ADSAMPR and the sampling registers at `0x890E1` and up rule out RX64M/RX71M, and all named registers outside the ICU match the RX65N/RX651 manual ([open_H3](../notes/open_H3.md))                     | **C** |
| the set of populated interrupt vector slots                                                                                                                | matches the RX65N-group vector list                                           | **I** |
| both together                                                                                                                                              | most likely **RX65N / RX651**, 144/145-pin (vector slots 17 and 46–48 are empty, and the missing-pin masks match) | **I** |

The Ghidra language is still called `rx62t`; that is the module's name, not the chip.

## 2.2 Clocks and timers

`clk_init` sets PLLCR = `0x1700` (× 12 from the main oscillator) and SCKCR = `0x22C22222` (all clocks = PLL ÷ 4). That gives ICLK = PCLK = **48 MHz from a 16 MHz crystal**. **C** The beep generator proves it: its pitch table holds Hz values (440, 523, 587 …), and the DDS increment Hz × `0x3EF` only produces those pitches at a sample rate of 48 MHz ÷ 2880 = 16,667 Hz, which is TPU3's setting. **C**

`tpu_init` (MAIN fff90ce8) sets up the timers:

| Timer | Rate | Handler | Use | Tag |
|---|---|---|---|---|
| TPU0 | 750 kHz free-running count | – | timestamps for the IRQ5/7/10/13 tone-edge interrupts | **C** |
| TPU1 | **80 Hz** (12.5 ms) | `isr_tpu1_tgi1a` MAIN fff916c6 | beep sequencer and soft timers; also polled as a boot-time delay | **C** |
| TPU2 | **2 kHz** (0.5 ms) | `isr_tpu2_tgi2a` MAIN fff90f8f | the band-task scheduler tick; also sets the link's "send a frame" flags | **C** |
| TPU3 | **16.67 kHz** | `isr_tpu3_tgi3a` MAIN fffb5640 | DDS tone and beep samples to the DAC; DCS correlation | **C** |
| TPU4 | 4.8 kHz | – | configured but not started | **C** |
| TPU5 | 1.2 kHz | `isr_tpu5_vu_tx_bit` MAIN fffaed17 | 1200 bit/s serial to the FVS-2 voice unit | **C** |

No CMT, IWDT or WDT register is touched anywhere. **There is no watchdog refresh in the application.** A watchdog could only be running if the bootloader's option bytes start one, and the bootloader is not in the update. **C** (absence)

## 2.3 Boot sequence

1. **`reset_entry`** (MAIN fff80000): user stack `0x1410`, interrupt stack `0x4410`, EXTB, INTB, FPSW; calls `startup_init_sections`; sets PSW; calls `main`; a `BRK` follows in case `main` returns. **C**
2. **`startup_init_sections`** (MAIN fffba41e) is the CC-RX `_INITSCT` routine. It clears `0x0004`–`0x040B` and copies 4 bytes to `0x040C`. The C sections are tiny: **all application globals live at `0x30000`–`0x3FFFF`**, which `main` zeroes itself. **C**
3. **`main`** (MAIN fff8fda9), in order (**C** unless marked):
   - `clk_init`, module-stop release, RAM clear, port and ADC set-up;
   - supply checks: PC0 low → power off; supply ADC out of range → shutdown (**I** for the meaning);
   - EEPROM bus recovery and the boot load of all settings ([chapter 4](04-settings-storage.md));
   - the boot reason from DPSBKR0 `0x8C2A0`: 1 = woke from deep standby, 2 = software reset, else a cold start;
   - wait for the power key to be held, else return to standby;
   - SCI and TPU set-up, then the **link handshake with SUB**: up to 20 tries, shutdown if SUB never answers;
   - `pccmd_probe_at_boot` (MAIN fff90555): a probe of the PC/clone port on SCI1 (see [chapter 5](05-main-sub-link.md));
   - `sys_init_and_run` (MAIN fff90069): DAC, interrupt enables, scheduler states, then `main_loop` forever, or the PC-command loop `pccmd_mode_loop` (MAIN fff902c7) if the probe found a PC.

## 2.4 The scheduler: a cooperative super-loop

`main_loop` (MAIN fff9027f) calls a fixed list of pollers and **five function-pointer state machines**, forever:

```
io_poll_inputs(); ui_event_tick(); sci1_poll_text_tx(); ui_evt_poll();
(*g_task_main_fn)();                         /* Bluetooth state machine          */
if (g_sys_flags & 8) (*g_task_band0_fn)();   /* band A task, ticked by TPU2      */
if (g_sys_flags & 4) (*g_task_band1_fn)();   /* band B task                      */
(*g_task_sub_fn)();                          /* voice-unit state machine         */
audio_tick(); link_tick(); link_sm_poll();   /* link_sm_poll runs the link task  */
```

| Machine | Function pointer | Handler table | Role | Tag |
|---|---|---|---|---|
| "main" | `0x300FC` | `fff85dc8` | Bluetooth via SUB: boot, off, idle, connected, pairing | **C** (table), **I** (the name "main") |
| "sub" | `0x30100` | `fff85d88` | FVS-2 voice unit: init, idle, speech, play, record, clear | **C** |
| link | `0x300E4` | `fff85cc8` (`g_link_state_handler_tbl`) | SD jobs over the MAIN↔SUB link | **C** |
| band 0 / band 1 | `0x30164` / `0x30168` | `fff858fc` / `fff85914` | per-band RX busy, RX poll, standby, TX, TX end, idle | **C** |

Each state machine has a setter by state number and one by pointer (for example `sched_set_link_state` MAIN fffabf9b). The band tasks run when the 2 kHz TPU2 interrupt counts their period down to zero and sets `g_sys_flags` bit 3 or bit 2. **C** There is no RTOS.

## 2.5 Interrupts

Most of the 256 INTB slots are 2-byte `RTE` stubs (`isr_unused_vNNN`). The live ones:

| Vector | Handler | Source | Tag |
|---|---|---|---|
| 60 / 61 | `sci1_rxi_isr` MAIN fffacb7f / TX | SCI1: the PC and clone port | **C** |
| 69, 71, 74, 77 | `isr_irq5_edge` … | tone-edge inputs, timed by TPU0; probably squelch-tone comparator outputs | **C** (wiring), **I** (role) |
| 78 | `isr_irq14_power_fail` MAIN fff8fd7a | IRQ14 on PC0, falling edge: supply sense | **C** (code, pin), **I** (board net) |
| 86 / 87 | `isr_sci6_rxi` MAIN fffa6ed5 / `isr_sci6_txi` MAIN fffa6e84 | SCI6: the link to SUB | **C** |
| 110 | `isr_groupbl0_sci_err` MAIN fffba468 | SCI1 and SCI6 error interrupts | **C** |
| 128–131 | TPU3, TPU2, TPU1, TPU5 handlers | see §2.2 | **C** |

The exception table at EXTB holds bare `RTE` handlers, an NMI that loops on itself, and the reset vector. The word at `FFFF9FF8` is an image checksum, not a vector. **C**

## 2.6 Compiler patterns worth knowing

- **Virtual registers.** RAM `0x3017C`–`0x30187` is used by the compiler as scratch registers. They are read and written in place and never saved. `0x30180` also carries pointer arguments between functions. **C**
- **Band offset.** `band_select_ofs` (MAIN fff96ae8, 125 callers) sets the dword `g_band_ofs` at `0x30188` to 0 or `0x10`. Code then indexes per-band arrays with its low byte `0x3018B`, so a decompiled `(byte)DAT_00030188` means "current band × 16". **C**
- **No C library.** MAIN has no `memcpy`, `memset` or 64-bit maths helpers. Copies are inlined byte loops and multiply/divide use the hardware instructions. **C**
- **Beeps** are byte patterns: bit 7 = tone on, bits 6–4 = a duration index, bits 3–0 = a pitch index. `snd_beep_play` (MAIN fff91471) plays pattern *n* from a table of 53. **C**

## 2.7 Power

| Function | Role | Tag |
|---|---|---|
| `pwr_off_or_reset` MAIN fff90695 | supply present → software reset (DPSBKR0 = 2, SWRR); otherwise deep standby | **C** |
| `pwr_enter_deep_standby` MAIN fff9077f | deep software standby; wake on a rising edge of P33 (RXD6, the line from SUB) via DIRQ3 | **C** |
| `pwr_off_sequence` MAIN fff90e73 | the normal power-off path; always saves the state block | **C** |
| `isr_irq14_power_fail` MAIN fff8fd7a | saves the state block on power loss ([chapter 4](04-settings-storage.md)) | **C** |

Evidence: [../notes/main_core.md](../notes/main_core.md), [../notes/main_rB.md](../notes/main_rB.md), [../notes/settings_writeback.md](../notes/settings_writeback.md) ·
Open questions: [../open-questions.md](../open-questions.md) #20 (the MAIN part number and the supply-sense circuit)
