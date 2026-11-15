# 0. Overview: how the FTM-150 firmware is organised

This write-up explains what is known about the firmware of the Yaesu FTM-150, a dual-band FM mobile transceiver
(model code `AH086`). It covers the two firmware images in Yaesu's public update package, **MAIN V01.03** and
**SUB V01.02**. Other versions are not covered, and the repo's tooling refuses them by hash.

You do not need Ghidra to read it. Each chapter gives the architecture in prose and tables, and links to the
evidence notes in [`../notes/`](../notes/), which hold the address-level detail.

## How to read the tags and citations

- **C** (confirmed): seen directly in code or in ROM data.
- **I** (inferred): reasoned from the evidence but not seen directly. Treat these as hypotheses.
- `MAIN fffad8d2` is an address in the MAIN image (big-endian, flash at `FFF80000`). `SUB ffe6861a` is an address
  in the SUB image (little-endian, flash at `FFE00000`). RAM and peripheral addresses are written as plain hex
  (`0x393CC`). They always belong to the CPU the paragraph is about.
- Function names are the ones in [`annotations/`](../../annotations/). A name whose annotation row is tagged `I` is
  a guess about the function's role, even when the paragraph around it is **C**.

## The radio in one paragraph

The FTM-150 has **two Renesas RX microcontrollers**. **MAIN** runs the radio: frequencies, the two PLL
synthesisers, tones, keys, menus, the settings EEPROM and the external data port. **SUB** runs the front panel and
the storage. It drives the LCD, scans the panel keys and encoders, and runs the SD card, the Bluetooth module, the
USB port and the voice recorder. The two talk over a 500 kbit/s serial link. MAIN sends the screen content and
file requests. SUB sends back key, encoder and SD status. **C** (see chapters 5 and 6.)

| | MAIN | SUB |
|---|---|---|
| Core | RXv3 with FPU; RX72N/RX66N/RX72M class (**I**) | RXv2, RX64M/RX71M class (**I**) |
| Byte order | **big-endian** data, code fetched as little-endian words | little-endian |
| Flash in the update | `FFF80000`–`FFFF9FFB` | `FFE00000`–`FFFD7FFB` |
| Clock | 16 MHz crystal → 48 MHz CPU and peripherals (**C**) | 12 MHz crystal → 96 MHz CPU, 48 MHz peripherals (**I**, from the clock registers and the 48 MHz USB clock) |
| Functions | 1,762, all named | 1,595, all named |
| Owns | RF, audio, tones, keys, menus, settings EEPROM, PC/clone port | LCD, panel inputs, SD card, Bluetooth, USB, voice recorder |
| Ghidra language | `rx62t:BE:32:default` (from the RX extension fork) | `rx62t:LE:32:default` |

## Subsystem map

The address ranges below are the ones the naming work was split into. Each has its own evidence note.

**MAIN**

| Range | Contents | Chapter | Evidence |
|---|---|---|---|
| `fff80000`–`fff86717` | reset stub, big-endian constant tables, interrupt vectors | 1, 2 | [main_core](../notes/main_core.md), [main_vMB](../notes/main_vMB.md), [main_vMC](../notes/main_vMC.md) |
| `fff86718`–`fff8ffff` (A) | BCD frequency maths, band limits, two bit-banged PLLs, RF switching, per-band tasks, band scope | 3 | [main_rA](../notes/main_rA.md) |
| `fff90000`–`fff99fff` (B) | boot and defaults, power, DTMF/T-CALL, mic keypads, PTT, meters, audio, **EEPROM driver** | 2, 3, 4 | [main_rB](../notes/main_rB.md), [settings_memory_map](../notes/settings_memory_map.md) |
| `fff9a000`–`fffa1fff` (C) | two more bit-banged I2C buses, keys, direct entry, memory list and edit | 3 | [main_rC](../notes/main_rC.md) |
| `fffa2000`–`fffabfff` (D) | UI event dispatch, scan, service adjust items, display frames for SUB | 3, 5 | [main_rD](../notes/main_rD.md) |
| `fffac000`–`fffadfff` | backup and restore, the MAIN↔SUB link, cable clone, PC command set | 5, 7 | [link_protocol](../notes/link_protocol.md) |
| `fffae000`–`fffb3fff` (E) | FVS-2 voice unit, Bluetooth control via SUB, SET-menu navigation | 3 | [main_rE](../notes/main_rE.md) |
| `fffb4000`–end (F) | SET-menu handler tables, menu screens, CTCSS/DCS engine | 3 | [main_rF](../notes/main_rF.md) |

**SUB**

| Range | Contents | Chapter | Evidence |
|---|---|---|---|
| `ffe00000`–`ffe66fff` (S1 and the SD layer) | runtime and init, serial drivers, the FAT file system, SDHI driver, panel keys and encoders | 6, 7 | [sub_rS1](../notes/sub_rS1.md), [sub_sd_writer](../notes/sub_sd_writer.md) |
| `ffe67000`–`ffe72fff` (S2) | SD job layer, voice recorder, soft timers, Bluetooth, USB, `sub_main` | 6, 7 | [sub_rS2](../notes/sub_rS2.md) |
| `ffe73000`–`ffe8efff` (S3–S6) | LCD screen renderers, software clock, C library | 6 | [sub_rS3](../notes/sub_rS3.md) … [sub_rS6](../notes/sub_rS6.md) |
| `ffe8f000`–end (S7) | soft-double runtime routines and 199 `RTE` vector stubs | 6 | [sub_core](../notes/sub_core.md) |

Variables and types have their own notes: MAIN [main_types](../notes/main_types.md),
[main_vMA](../notes/main_vMA.md); SUB [sub_vSA](../notes/sub_vSA.md) … [sub_vSE](../notes/sub_vSE.md). The last
round of open items is in [open_OA](../notes/open_OA.md), [open_OB](../notes/open_OB.md) and
[open_OC](../notes/open_OC.md).

## The two headline answers

The original question was about backups. Two answers came out of it, and both are now well supported.

1. **Where the settings live.** Every setting and channel is in **one external I2C EEPROM** on MAIN, bit-banged in
   software. Neither CPU stores settings in its own flash. Most changes are written straight away. One 128-byte
   operating-state block is written back only at power-off or power-fail. **C** See
   [chapter 4](04-settings-storage.md).
2. **How a backup reaches the SD card.** MAIN reads the EEPROM in 128-byte blocks and streams them over the link,
   four blocks per 512-byte job, as hex text (`bk_stream_next_group` MAIN fffad8d2). SUB decodes each job and
   appends it to an open file with its own FAT library, through the on-chip SD host. The file is a raw EEPROM image
   behind a 128-byte `AH086$` header. **C** See [chapter 7](07-sd-and-backup.md).

## Reading guide

| If you want to… | Read |
|---|---|
| decode the `.SFL` update files and load them into Ghidra | [1. Firmware files](01-firmware-files.md) |
| understand MAIN's boot, clocks, timers and main loop | [2. MAIN platform](02-main-platform.md) |
| find the code for a radio feature (VFO, PLL, keys, menus, tones, voice unit) | [3. MAIN subsystems](03-main-subsystems.md) |
| know where a setting is stored and when it is saved | [4. Settings storage](04-settings-storage.md) |
| talk to the radio, or understand the MAIN↔SUB frames | [5. The MAIN↔SUB link](05-main-sub-link.md) |
| work on SUB: boot, LCD, Bluetooth, USB | [6. SUB platform](06-sub-platform.md) |
| understand SD backups and the file system | [7. SD card and backup](07-sd-and-backup.md) |
| know how this was done and what went wrong on the way | [8. Tooling and history](08-tooling-history.md) |

The byte-level backup format (`CLNFTM150nn.dat` and friends) is not repeated here. It lives in the
**ftm150-backup** repo. Chapter 7 gives a summary and the firmware evidence for it.

## How sure is any of this?

Every function in both images has a name, but many names are inferred. Per range, 30–60 % of the function names
are tagged `I`; MAIN ranges A and D are the least certain (113 of 194 and 115 of 195). An opaque function keeps
its subsystem prefix and its address in the name, for example `disp_s24_draw_icon_afc4b6`. **Treat `I` names as
hypotheses.** Confirming or correcting them is the most useful contribution you can make.

Evidence: [../notes/README.md](../notes/README.md) (index of all notes) ·
Open questions: [../open-questions.md](../open-questions.md)
