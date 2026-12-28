# 6. SUB platform: core, boot, LCD, inputs, Bluetooth and USB

SUB is the front-panel and storage processor. It holds **no radio settings** of its own: everything it shows comes from MAIN, and everything the user presses goes to MAIN. **C** What SUB does own is the SD card (chapter 7), the Bluetooth module and the USB port. It also contains a complete voice recorder, which MAIN V01.03 never starts (6.8).

## 6.1 Which chip?

| Evidence                                                                                           | Conclusion                                         | Tag                                 |
| -------------------------------------------------------------------------------------------------- | -------------------------------------------------- | ----------------------------------- |
| double-precision maths is done in software (`rt_dmul`, `rt_ddiv`, …)                               | no double FPU, so not RXv3                         | **C** (library), **I** (conclusion) |
| interrupt stack at `0x68000`, user stack at `0x80000`                                              | 512 KB of contiguous RAM from 0, as on RX64M/RX71M | **C** (values), **I** (part)        |
| a FIFO UART at `0xD0040` with the SCIFA register layout, on vectors 104/105 and group AL0 bits 8/9 | the SCIFA10 unit of RX64M/RX71M                    | **C**                               |
| SDHI, USB0, TPU, MTU3a, an external bus                                                | fit both RX64M/RX71M and RX65N                     | **C**                               |
| S12AD sampling registers at `0x89060`, `0x89073`–`0x89079` and `0x89161`, and a byte-wide ADCMPCR | the RX64M/RX71M register layout; RX65N has them elsewhere or wider ([open_H3](../notes/open_H3.md)) | **C** |

Conclusion: an **RXv2 part with the RX64M/RX71M register map** (**C**); which of the two is not known.

**Clocks.** `sys_clock_init` (SUB ffe43746) programs PLL × 16, CPU = PLL ÷ 2 and peripherals = PLL ÷ 4. The USB clock must be 48 MHz, so the PLL is 192 MHz and the crystal 12 MHz. That gives a **96 MHz CPU and 48 MHz peripherals**, which matches every timer rate in the image (TPU4 at 1 kHz, CMT3 at 100 Hz, MTU6 at 16 kHz). **I**

## 6.2 Boot chain

```
reset_entry (SUB ffe00000): USP 0x80000, ISP 0x68000, EXTB FFFD7F78, INTB FFE3D96C
  sys_clock_init  (SUB ffe43746)
  rt_initsct      (SUB ffe8d2cd)   CC-RX _INITSCT: clear and copy the C sections
  sub_main        (SUB ffe71990)   power-key sampling, deep-standby check, ~25 init calls
  sub_main_loop   (SUB ffe71b3a)   for (;;) { clk_publish(); …; sd_task(); }
```

**C** `sub_main` tells a cold boot from a wake-up with the deep-standby backup register at `0x8C2A0`. On the power-off path it calls `sys_enter_deep_standby` (SUB ffe43ca1), with IRQ1 as the wake source. **C** (An early range note called that function a pin set-up; it is not.)

## 6.3 Interrupts and timebases

| Vector | Handler | Source | Tag |
|---|---|---|---|
| 44 | SDHI buffer access | triggers DMAC3 for SD transfers | **C** |
| 60/61, 62/63, 86/87, 104/105 | serial ports SCI1, **SCI2 (MAIN link)**, SCI6 (Bluetooth), SCIFA10 | | **C** |
| 68, 72, 78, 79 | `isr_irq4_enc2` SUB ffe65f4d and its three twins (one per encoder) | the four quadrature encoders | **C** (decode), **I** (names) |
| 90, 146 | `isr_usb0` SUB ffe70d5e and the resume handler | USB0 | **C** |
| 110, 111, 112 | group interrupts | serial errors, SD card detect, SCIFA10 errors | **C** |
| 123 | `isr_dmac3` SUB ffe64ef9 | end of an SD DMA transfer | **C** |
| 128 | `isr_tpu4_tgia4_tick` SUB ffe6124b | **1 ms tick** | **C** |
| 130 | `isr_cmt3_soft_timers` SUB ffe6ffbc | seven 10 ms soft timers | **C** |
| 134, 210 | `isr_adc_rec_sample` SUB ffe6e53c, `isr_mtu6_play_sample` SUB ffe6de6b | 16 kHz record and playback samples; recording and playback are dormant (6.8) | **C** |
| 136 | `isr_tpu3_oneshot_link_disp` SUB ffe7347a | a **one-shot** TPU3 timeout that runs the link poll and the display task | **C** |

Vector 136 was first named as a periodic tick. Its handler stops TPU3 after each run, so it is a one-shot. **C** All other slots are `RTE` stubs. Range S7 (`ffe8f000`–end) is nine soft-double runtime routines plus 199 such stubs. **C**

## 6.4 The LCD: MAIN sends content, SUB draws pixels

The display is a **192 × 54 graphic LCD** on the external bus (`g_lcd_bus_port` at `0x02000000`, chip select 6). **C** SUB keeps a framebuffer of one byte per pixel at `0xB40E`, and `disp_lcd_pack_pages` (SUB ffe73088) packs it into 1-bit-per-pixel pages for the controller. **C**

The pipeline: **C**

1. MAIN sends two 220-byte pages (A and B) in its link frames ([chapter 5](05-main-sub-link.md)).
2. `disp_frame_diff` (SUB ffe72003) copies them into shadow copies and stores the XOR with the previous copy as a change mask.
3. `ui_screen_dispatch` (SUB ffe720a4) switches on page B byte 0 (`0xF0` splash, `0xF1` screen, `0xF3` layout) and a screen code, and calls a screen renderer.
4. Each screen element has a draw function and a "dirty" predicate that tests its slice of the change mask or the full-redraw flag `g_disp_full_redraw`.

Ranges S3–S6 (`ffe73000`–`ffe8efff`) are almost entirely these renderers:

| Screen | Renderer | Tag |
|---|---|---|
| main dual-band screen | `disp_screen_main_draw` SUB ffe734b1 | **C** |
| dual-band operating screens (stacked and side-by-side) | `disp_opscr_draw` SUB ffe855fe, `disp_s2a_draw_screen` SUB ffe8a41a | **C** |
| band scope bar graph | `scope_screen_draw` SUB ffe77e8e | **C** |
| popups and OK/CANCEL dialogs | `ui_popup_draw` SUB ffe75ead | **C** |
| SET-menu category grid, menu lists, keyboards | `disp_set_draw_btn_*`, `disp_lay*` | **C** (layout), **I** (some roles) |
| SD card info (used / free / total MB) | `disp_sdinfo_*`; SUB asks its own FS for the capacity (`sd_get_capacity_mb` SUB ffe6b687) | **C** |

Many icon meanings were found by rendering the ROM bitmaps (descriptor `{width, height, pointer}`, one byte per pixel). Glyph sets for digits are `[plain 0, slashed 0 … 9]`. **C** Banners drawn from page bits include M-ADJ, A-ADJ and FCTRY, plus X-RPT, which marks cross-band repeat (MAIN `0x39843` bit 6). **C** The SD icon means **"SD ready"**: off with no card, blinking while the index is read or after an aborted job, steady when idle. It does not mean "link busy". **C**

## 6.5 Front-panel inputs

`in_scan_task` (SUB ffe65636) polls the panel: it reads both ADCs, debounces 11 keys (resistor ladders and port pins) and median-filters two analogue channels. The four encoders are decoded in their IRQ handlers. **C** All of it is sent to MAIN in every reply frame (`in_get_key0` SUB ffe6543b, `enc0_read_delta` SUB ffe654ef, read by `link_build_reply` SUB ffe41051). SUB keeps no state for them. **C** MAIN can set a DAC level (probably the backlight, **I**) and some port lines through frame bytes. **C**

## 6.6 Bluetooth

The module sits on SUB's SCI6 at 115,200 bit/s and speaks `AT+` commands. **C** `bt_task` (SUB ffe6f8a3) drives it, `bt_send_at` (SUB ffe6fd5e) formats commands with `sprintf`, and `bt_parse_response` (SUB ffe6f472) understands `OK`, `ERROR` and the `+HFPSTAT`, `+DEVSTAT`, `+HFPDEV`, `+SCAN`, `+HFVGS`, `+HFPAUDIO`, `+HFPHUNG` and `+PLIST` events. **C** The profile is a hands-free headset (**I**, from the event names). SUB also runs a **headset VOX**: an ADC threshold and hang time configured by MAIN through frame bytes (`bt_vox_monitor` SUB ffe6fdc4). **C** SUB keeps the paired-device list (8 entries) and reports it to MAIN, which holds it only in RAM (chapter 3). **C**

## 6.7 USB

USB0 runs as a device (`usb_ctrl_request` SUB ffe71252). It has a bulk-OUT pipe, an interrupt-IN pipe with a 3-byte report, and vendor requests `0xD1`–`0xD4`. **C** Request `0xD1`, accepted only when MAIN has enabled it, arms a bulk transfer of up to `0x19000` bytes into external RAM at `0x070E1000`; `0xD2` ends it. SD job type 4 (`sd_job_write_extbuf` SUB ffe68f0b) writes that buffer to a file, so SUB has a complete **PC-to-card file path**. It is dormant: the enable bit sits in the frame byte that MAIN fills with LCD CONTRAST (1–9), so it is never set, and MAIN never sends the commands that would save the data. **C** It is not a firmware-update path. **C** The device reports VID `0x26AA`, PID `0x0000` and a vendor class. **C**

## 6.8 Other services, and a dormant voice recorder

| Service | Detail | Tag |
|---|---|---|
| voice recorder / player (**dormant**) | complete code, but only job types 5 and 6 start a recording and only a folder-6 or `0xF9` request starts the player, and MAIN V01.03 sends none of them. Standard RIFF/WAVE, PCM mono, 16 kHz, 16-bit; header sizes fixed up on stop (`rec_write_final_header` SUB ffe6c9a7) and on open; an `I:\RECBACKUP` journal repairs an interrupted recording | **C** |
| software clock | 5 ms tick, starts at **2024-06-01 00:00** at every boot (`clk_init_default` SUB ffe8cd63); set from the SD index (chapter 7) | **C** |
| C library | CC-RX / Dinkumware: `sprintf` and `_Printf` (`rt_printf_core` SUB ffe8d4fe), `malloc`, 64-bit division, soft double | **C** |
| dead code | ten BCD, decimal and hex helpers at SUB ffe3fd3a–ffe401e0 have no callers; the first entry was moved from ffe3fd38 by `FTM150SubFixups.java` | **C** |

Evidence: [../notes/sub_core.md](../notes/sub_core.md), [../notes/sub_rS1.md](../notes/sub_rS1.md), [../notes/sub_rS2.md](../notes/sub_rS2.md), [../notes/sub_rS3.md](../notes/sub_rS3.md), [../notes/sub_rS4.md](../notes/sub_rS4.md), [../notes/sub_rS5.md](../notes/sub_rS5.md),
[../notes/sub_rS6.md](../notes/sub_rS6.md), [../notes/sub_vSB.md](../notes/sub_vSB.md), [../notes/sub_vSC.md](../notes/sub_vSC.md), [../notes/sub_vSD.md](../notes/sub_vSD.md), [../notes/open_OB.md](../notes/open_OB.md), [../notes/open_OC.md](../notes/open_OC.md) ·
Open questions: [../open-questions.md](../open-questions.md) #20 (board-level facts)
