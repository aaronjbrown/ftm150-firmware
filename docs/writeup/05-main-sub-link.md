# 5. The MAIN↔SUB link, the PC command set and cable clone

MAIN has two serial ports that matter: **SCI6** to SUB, and **SCI1** to the external data jack (PC commands and radio-to-radio clone). This chapter covers both.

## 5.1 Ports and speeds

| CPU | Port | Role | Speed | Tag |
|---|---|---|---|---|
| MAIN | SCI6 (`0x8A0C0`) | **link to SUB** | **500 kbit/s** (BRR = 2 at PCLK 48 MHz) | **C** (registers; MAIN's 48 MHz PCLK is confirmed in [chapter 2](02-main-platform.md)) |
| SUB | SCI2 (`0x8A040`), "port 0" | **link to MAIN** | 500 kbit/s from SUB's baud table | **C** |
| MAIN | SCI1 (`0x8A020`) | PC command port | 9600 bit/s, 8N1 | **C** (registers: 9615 bit/s at PCLKB 48 MHz), **I** (crystal) |
| MAIN | SCI1 | cable clone | 38,400 bit/s, set only around a clone | **C** (registers), **I** (baud) |
| SUB | SCI6, "port 2" | Bluetooth module, `AT+` commands | 115,200 bit/s | **C** |

MAIN's setting gives exactly 500 kbit/s at its 48 MHz PCLK, and every entry of SUB's baud table is within 0.2 % of its nominal rate if SUB's peripheral clock is also 48 MHz. So the two ends match. **C** for MAIN, **I** (strong) for SUB's clock.

MAIN's link driver: `sci_init_sci1_sci6` (MAIN fff90c31) configures the port, `link_send_frame` (MAIN fffa6a53) starts a frame, `isr_sci6_txi` (MAIN fffa6e84) and `isr_sci6_rxi` (MAIN fffa6ed5) move the bytes, and `link_parse_sub_frame` (MAIN fffb0706) decodes SUB's reply. SUB's side is `link_rx_assemble_frame` (SUB ffe40591), `link_handle_frame` (SUB ffe40678) and `link_build_reply` (SUB ffe41051). **C**

## 5.2 Framing

Frames are **fixed-length raw binary with no length field and no checksum**. A sync byte with the top bit (MAIN receiver) or top nibble (SUB receiver) set starts a frame, and every later byte must stay below `0x80` or `0xF0`. **That is why bulk data travels as hex ASCII.** **C**

| Direction  | Length                 | Sent                                                                |
| ---------- | ---------------------- | ------------------------------------------------------------------- |
| MAIN → SUB | **220 bytes** (`0xDC`) | on flags set by the 2 kHz TPU2 tick (status frames and data frames) |
| SUB → MAIN | **210 bytes** (`0xD2`) | once after each MAIN frame SUB has processed                        |

In SUB's replies, bytes 1–3 are added to MAIN's previous values as 7-bit deltas: they carry the encoder counts. **C**

## 5.3 MAIN → SUB frames

Byte 0 selects the kind. **C**

| Kind | Byte 0 | Content |
|---|---|---|
| **data frame** | `FF`, then `01` | one chunk of a file job: transaction id, byte count (≤ 64), chunk index, last chunk index, then the bytes as upper-case hex |
| idle data frame | `FF 00` | nothing |
| **display / status frames** | `F0`, `F1`, `F3`, … | the screen content SUB renders: two pages (A and B) with frequencies, icons, menu text, popups; see [chapter 6](06-sub-platform.md) |

Only the A-type status frames (built by `disp_build_frame_a` MAIN fffa9fb7) carry the **file-job trailer**. B frames (built by `disp_build_frame_b` MAIN fffa7d91) and the data frames are copied whole with nothing appended. **C** Every byte of both frames is listed in [open_OI.md](../notes/open_OI.md).

| Offset        | Size | Field                                                         | Tag                               |
| ------------- | ---- | ------------------------------------------------------------- | --------------------------------- |
| `0x86`        | 4    | transfer length, as big-endian hex text                       | **C**                             |
| `0x8A`        | 8    | a 32-bit offset; MAIN always sends 0                          | **C**                             |
| `0xBD`        | 1    | transaction id; 0 = no job. **A new id starts a job on SUB**  | **C**                             |
| `0xBE`–`0xC6` | 9    | radio status for SUB's UI (Bluetooth VOX settings among them) | **C** (copy), mostly not analysed |
| `0xC7`        | 1    | **opcode** (§5.4)                                             | **C**                             |
| `0xC8`        | 1    | type: 1 = data follows in data frames                         | **C**                             |
| `0xC9`        | 1    | folder: 1 `FTM150\BACKUP`, 3 `FTM150_MEMORY-CH`, 4 `QSOLOG`   | **C**                             |
| `0xCA`        | 16   | file name, NUL-padded (for example `CLNFTM150nn` or `$Index`) | **C**                             |

## 5.4 Opcodes

| Op | Meaning | Data | Tag |
|---|---|---|---|
| `0x05` | create the file (`"w"`) and write the first 512 bytes | 8 data frames | **C** |
| `0x06` | write the next 512 bytes to the open file | 8 data frames | **C** |
| `0x11` | close the file | – | **C** |
| `0x0D` | open for reading and read the first block | read back in SUB replies | **C** |
| `0x0C` | read the next block | read back | **C** |
| `0x50` | format the card | – | **C** (sole sender is SD FORMAT), **I** (name from SUB's handler) |
| `0x73` | mount, create folders, rebuild `$index.dat` | – | **C** |

SUB's dispatcher knows many more file operations (rename, remove, mkdir, size, card info, a write from the USB buffer, …). MAIN only sends the seven above. **C** (from MAIN's senders)

## 5.5 SUB → MAIN reply fields

| Offset | Field | Tag |
|---|---|---|
| 0 | sync (bit 7) plus key data | **C** |
| 1–3 | encoder deltas | **C** |
| `0x40` | SUB SD state: 0 boot, 1 no usable card, 5 ready, 6 writing, 7 reading; MAIN treats values below 4 as "not ready". MAIN also handles 4, but SUB V01.02 never sends it | **C** |
| `0x41` | SD flags. Bit 1 = card full; MAIN reads only this bit, to show "SD Card Full" after a failed job. The backup writer (`sd_stream_write` SUB ffe6b916) does not set it, so a backup to a full card shows "Error" instead (07 §7.5) | **C** |
| `0x42` | job result flags: `0x40` = a job failed | **C** |
| `0x4E` | **the id of the finished job** (the acknowledgement) | **C** |
| `0x4F`–`0x51` | read-back byte count, chunk index, chunk total | **C** |
| `0x52` | 64 bytes of read-back data as hex | **C** |

On failure SUB simply does not echo the id, and MAIN times out after 100 ticks (`link_abort` MAIN fffacaf4). **C**

## 5.6 The link job state machine on MAIN

The link task (`link_sm_poll` MAIN fffabf24) runs the handler from `g_link_state_handler_tbl` (MAIN fff85cc8). **C**

| State | Handler | Meaning |
|---|---|---|
| 0–2 | `link_st_reset` | reset the job variables, wait, then wait for SUB |
| 3, 4 | `link_st3_follow_sub`, `link_st4_wait_card` | follow SUB's SD state; when the card is ready, read `$Index` |
| 5 | `link_st5_idle` MAIN fffac06e | dispatch a request: write, read, format, rebuild index |
| 7 | (set by `link_abort`) | aborted |
| 10 | `link_st10_after_write` MAIN fffac0a7 | next write chunk, or close |
| 11 | `link_st11_after_read` | next read chunk, or close |

A backup is the sequence **op 5 → op 6 × N → op 0x11**, each step started by a new id and finished by SUB's echo of that id. The ALL backup sends 1 + 191 chunks of 512 bytes. [Chapter 7](07-sd-and-backup.md) follows it end to end. **C**

## 5.7 The PC command set (SCI1)

At boot, `pccmd_probe_at_boot` (MAIN fff90555) sends `0x20` on SCI1 and waits 16 ticks. A `'0'` (`0x30`) reply puts MAIN in PC-command mode and it runs `pccmd_mode_loop` (MAIN fff902c7) instead of the normal main loop. **C** (An earlier note called this a SUB handshake; it is not, because SUB is on SCI6.)

The PC must send exactly one byte, `0x30`, within about 200 ms of the probe. There is no other way in, and the mode ends only with a reset or power-off. Entering it is not free of side effects: it forces the region byte to `0x30` and saves a sticky "factory" flag in EEPROM. **C**

| Item | Value | Tag |
|---|---|---|
| frame | `[cmd][len][len−1 bytes][sum8]`, sum8 over all earlier bytes; no delimiter, no timeout; handlers do not check the length | **C** |
| commands | `0x30`–`0x3F` and `0xF0`–`0xFE`, from a handler table at `fff85d0c` (`pccmd_rx_poll` MAIN fffaccd5) | **C** |
| replies | ACK `0x06`, NAK `0x15` (bad checksum, unknown command or refused command), or a data frame in the request format | **C** |

All commands, from static reading of the handlers; none was tried on a radio. ⚠ marks commands that can damage the radio's state or transmit. The full layouts are in [../notes/open_OJ.md](../notes/open_OJ.md).

| Cmd | Data after `len` | Role | Reply | Tag |
|---|---|---|---|---|
| `0x30` | channel u16, band | recall a memory channel | ACK | **C** |
| `0x31` | – | read five ADC channels (supply, S-meter, noise) | 7 bytes | **C** |
| `0x32` | value, band | RX band-pass tuning DAC | ACK | **C** |
| `0x33` ⚠ | value | TX power drive DAC, raw (TX only) | ACK | **C** |
| `0x34` | band | S-meter level 0–10, or `FF` | level, band | **C** |
| `0x35` ⚠ | – | **transmit**; ACK does not prove that TX started | ACK | **C** |
| `0x36` | – | back to receive | ACK | **C** |
| `0x37` ⚠ | value | CTCSS/DCS transmit level (TX only) | ACK | **C** |
| `0x38` ⚠ | value | TX deviation DAC, raw (TX only) | ACK | **C** |
| `0x39` | value, flags | reference DAC and reference selection | ACK | **C** |
| `0x3A` | – | software reset | none | **C** |
| `0x3B` | – | MAIN version | 4 bytes | **C** |
| `0x3C` | squelch, volume, band | PC-mode squelch and volume | ACK | **C** |
| `0x3D` | code | DTMF digit, 1750 Hz or stop (TX only) | ACK | **C** |
| `0x3E` | 3 BCD, power, squelch, tone, mode, band | set the VFO | ACK | **C** |
| `0x3F` | – | market, strap, destination code | 3 bytes | **C** |
| `0xF0` | address | raw EEPROM read, 2 bytes, high address first | 2 bytes | **C** |
| `0xF1` ⚠ | address, 2 bytes | raw EEPROM write with **no address check**, so it can write `0x400`–`0x47F` (04 §4.7) | ACK | **C** |
| `0xF2` ⚠ | – | erase memories and settings, then power off | ACK | **C** |
| `0xF3` | address | EEPROM read, 64 bytes | 64 bytes | **C** |
| `0xF4` ⚠ | address, 64 bytes | EEPROM write; refuses start addresses `0x400`–`0x47F` | ACK | **C** |
| `0xF5`, `0xF8`, `0xF9` | – | not implemented | NAK | **C** |
| `0xF6` | non-zero | disable band B | ACK | **C** |
| `0xF7` | on/off | automatic spur avoidance in PC mode | ACK | **C** |
| `0xFA` | – | SUB version | 3 bytes | **C** |
| `0xFB` | on/off | leave FM modulation off (LMX2571 FSK_EN, R8 bit 10) at the next transmit tuning, for a plain carrier; the REFERENCE adjustment does the same | ACK | **C**, **I** (purpose) |
| `0xFC` | 0–14 | audio-IC register `0x1A` setting, RAM only (TX only) | ACK | **C** |
| `0xFD` | 0, 1, 2 | receive setting as on the S-DX key: 0 = S, 1 = S-DX (PA.2 high), 2 = ASP; 2 is refused when PB.7 is high | ACK; NAK | **C**, **I** (circuit) |
| `0xFE` ⚠ | code | write the destination code to EE `0x47D` (EXP firmware only) | ACK | **C** |

## 5.8 Cable clone (SCI1)

CLONETX and CLONERX are SET-menu items (`clone_menu_tx` MAIN fffb4790, `clone_menu_rx` MAIN fffb48b3). They switch SCI1 to the clone speed and back (`clone_sci1_restore` MAIN fffb49d0). **C**

- Each block is **131 bytes**: `[u16 address, big-endian][128 data bytes][sum8 of the first 130]`. The receiver ACKs each good block with `0x06`; a bad sum gets no ACK. **C**
- Block address 0 is the `AH086$` header, which the receiver checks against its own model and destination code. **C**
- The sender (`clone_tx_start` MAIN fffaec33) sends A0 from `0x100` up to the 16-bit wrap (substituting `0x480` for `0x400`, so the alignment block is never sent), then A2 `0x0000`–`0x7F80`, then the special addresses `0xFFFD` (the A0 `0x80` block), `0xFFFE` (end) and `0xFFFF` (stop). **C**
- The receiver (`clone_rx_poll` MAIN fffae7da) writes each block straight into its EEPROM. After a good header it sets the state magic to `0x55`, the soft-reset value (chapter 4). **C** What that soft reset does to the freshly cloned data has not been traced.

These 131-byte packets belong only to the clone. The SD backup does not use them (chapter 7). **C**

Evidence: [../notes/link_protocol.md](../notes/link_protocol.md), [../notes/sub_sd_writer.md](../notes/sub_sd_writer.md), [../notes/sub_vSA.md](../notes/sub_vSA.md), [../notes/sub_vSB.md](../notes/sub_vSB.md) ·
Open questions: [../open-questions.md](../open-questions.md) #13 (the PC-command set on hardware)
