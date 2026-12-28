# 4. Settings storage: one EEPROM, two write policies

This chapter answers the first headline question: **where does the FTM-150 keep its settings, and when does it save them?**

## 4.1 The short answer

- Everything persistent lives in **one external serial EEPROM** on MAIN, driven by a **software (bit-banged) I2C** bus. **C**
- **No settings are stored in on-chip flash or data flash, on either CPU.** Neither image touches the flash controller (FCU) registers, the data-flash window or the FCU command sequences. **C** (absence, checked in the register lists, in every disassembled immediate and by a raw byte scan of both images)
- Most changes are **written through** at once. One 128-byte operating-state block is **written back** only at power-off, on power fail or at a few explicit events. **C**
- No checksum protects the EEPROM contents. **C** (absence)

## 4.2 The EEPROM and its driver

| Item | Value | Tag |
|---|---|---|
| SCL / SDA | Port 7 bit 7 / Port C bit 2 | **C** |
| control byte | `0xA0` or `0xA2` for writes (bit 1 selects one of two 64 KiB spaces), `0xA1`/`0xA3` for reads | **C** |
| word address | 16 bits, high byte first | **C** |
| part | probably **one 1 Mbit EEPROM with 256-byte pages** (AT24CM01 / M24M01 style), not two 24xx512 | **I** |

The part guess rests on one transfer. `ee_write_wx_names` (MAIN fff97f4a) writes 180 bytes in a single page-write cycle (`ee_xfer180` MAIN fff97f92) from `0x6800`. That write crosses `0x6880`, so it would wrap on a part with 128-byte pages. A 24xx1025 uses a different block bit, so it does not match either. A restore writes the same area as 128 + 52 bytes, so both only agree with pages of 256 bytes or more. No fixed-address write in MAIN crosses a 256-byte boundary ([open_OM](../notes/open_OM.md)). **I**

The driver is unusual, and worth knowing before reading it in Ghidra: **C**

- Functions take **no register arguments**. The EEPROM address is in the global `g_ee_addr` (`0x39AA4`), the RAM pointer in the compiler virtual register `0x30180`, the direction in `0x39797` bit 2 and the chip select in `0x397A0` bit 0.
- Each data area has a read, a write and an access entry, and each transfer length is a fixed, fully unrolled chain of 8-byte blocks (128, 96, 80, … bytes).
- The slave-ACK waits **spin forever**. Only the start-of-transaction poll has a limit (500 tries), and its result is ignored.

## 4.3 Address map

Two 64 KiB spaces, called A0 and A2 after their control bytes. All multi-byte fields are big-endian. **C** unless marked.

| EE range | Size | Contents |
|---|---|---|
| A0 `0x0000`–`0x007F` | 128 | no runtime accessor; in a backup file this is where the 128-byte header sits |
| A0 `0x0080`–`0x009F` | 2 × 16 | band A / band B **current channel record** (part of the state block) |
| A0 `0x00A0`–`0x00FF` | 96 | **operating-state block**: region byte at `0xA0`, modes, channel numbers, band flags, state-type menu items; **magic at `0xFF`** |
| A0 `0x0100`–`0x019F` | 10 × 16 | VFO records, five per band |
| A0 `0x01A0`–`0x023F` | 10 × 16 | Home channel records |
| A0 `0x0280`–`0x02FF` | 128 | **settings block** (most SET-menu values) |
| A0 `0x0300`–`0x038F` | 9 × 16 | DTMF memories |
| A0 `0x03B0`–`0x03FF`, `0x0480`–`0x04E9` | | Home channel names and their layout words |
| A0 `0x0400`–`0x045F` | 96 | **alignment block** (TX power drive, deviation, meter and squelch calibration, trims) |
| A0 `0x0478`–`0x047F` | 8 | a 5-character ID, the destination code, two ROM stamps |
| A0 `0x0800`–`0x4CAF` | 1099 × 16 | **memory-channel records**: 999 channels and 50 PMS pairs |
| A0 `0x4CB0`–`0x5545` | 1099 × 2 | channel name layout words |
| A0 `0x5600`–`0x564F` | 5 × 16 | PMG list |
| A0 `0x6800`–`0x68B3` | 180 | names and layout words of the 10 WX channels |
| A2 `0x0000`–`0x44AF` | 1099 × 16 | **memory-channel names** |

Gaps such as A0 `0x0500`–`0x07FF` have no runtime accessor; some of them are still copied by backups. **C** (no accessor), **I** (unused). The full field-level map, with every RAM mirror and the 16-byte channel record, is in [settings_memory_map](../notes/settings_memory_map.md). The byte-level backup format built on it is in the **ftm150-backup** repo.

**The channel record** is the same 16 bytes everywhere (memories, VFOs, Home channels, the two current records and inline PMG entries): a used/band byte, flags (shift, split, AM, narrow), a 3-byte BCD RX frequency, the squelch type and step, a 3-byte TX frequency for split, the CTCSS index and TX power, the DCS code, the PR frequency and a 16-bit repeater offset in 50 kHz units. **C** (field positions; a few bits are still unknown)

## 4.4 Write-through: the default

Almost every change goes to the EEPROM inside the handler that makes it. **C**

| Change | Writer | Written |
|---|---|---|
| any SET-menu value | `menu_commit_settings` MAIN fffb4d84 (23 handlers) | **the whole 128-byte settings block** at EE `0x280`, on every dial step |
| tone, step, power of a channel | `menu_commit_channel` MAIN fffb4d01 | Home or memory record; a VFO record only becomes dirty (see §4.5) |
| memory store, paste, M-GRP | `mem_store_channel` MAIN fffa165d | record, name, layout word |
| memory delete | `mem_delete_channel` MAIN fffa01cd | cleared record, `FF` name, `FFFF` layout, PMG fix-up |
| band change, M→V, WX toggle | `ee_write_vfo_record` and its callers | VFO record |
| PMG add / delete, DTMF entry, WX names | their editors | PMG list, DTMF record, WX block |
| service adjust items | `adj_item*` handlers | alignment block |

There is no wear levelling: a long turn of a menu dial rewrites 128 bytes per step. **C** (code), **I** (that wear matters in practice).

## 4.5 Write-back: the state block

The block at EE `0x0080`–`0x00FF` (the two current records plus RAM `0x397F2`–`0x39851`) lives in RAM. A change only sets the **dirty bit `g_sys_flags` `0x393CC` bit 7**; 77 functions set it. **C** The block is written in one 128-byte transfer by `ee_write_resume_block` (MAIN fff981e3). The bit is cleared only at the end of that save. **C** There is **no timer and no periodic flush**. **C**

| Trigger                                                                      | Caller                                                     | Saves even if not dirty? | Tag                                 |
| ---------------------------------------------------------------------------- | ---------------------------------------------------------- | ------------------------ | ----------------------------------- |
| power fail (IRQ14, falling edge)                                             | `isr_irq14_power_fail` MAIN fff8fd7a                       | no                       | **C**                               |
| a power fail that arrives during an EEPROM transfer                          | `ee_stop_finish` MAIN fff98180, at the end of the transfer | no                       | **C**                               |
| normal power-off (power key, APO timer, supply too high, SUB link lost, no memory channel found) | `pwr_off_sequence` MAIN fff90e73                           | yes                      | **C** (path), **I** (some triggers) |
| MEMORY CH RESET, soft reset, factory init                                    | `menu_memory_reset` MAIN fffb4a0b and the reset paths      | yes                      | **C**                               |
| backup, restore, clone                                                       | the backup and clone code                                  | yes                      | **C**                               |

**The power-fail interlock.** The EEPROM driver sets an "EE busy" bit (`0x393CC` bit 6) for the duration of each transfer. If the power-fail interrupt finds the bus idle, it saves at once. If not, it only sets a pending flag, and the STOP routine performs the save when the transfer ends. **C** The PC-command raw peek and poke end with a bare STOP and leave the busy bit set, so a later power fail would skip the immediate save. **C** (code), **I** (effect).

## 4.6 Boot

`main` (MAIN fff8fda9) loads everything in this order: **C**

1. Recover the I2C bus (`ee_bus_recover` MAIN fff982f1) and read the destination code.
2. Read the state block (`ee_read_resume_block` MAIN fff9803e).
3. `ee_load_all_at_boot` (MAIN fff983f8): VFO records, the settings block, the alignment block, the ID, the stamps, Home records, the channel "used" cache, PMG, DTMF and WX names.
4. `state_sanitize_at_boot` (MAIN fff9863f) clamps out-of-range bands.
5. `boot_check_state_magic` (MAIN fff99146) reads the **magic at EE `0xFF`**:

| Magic | Meaning | Action |
|---|---|---|
| `0xAA` | valid | check the destination code against the region byte: soft-reset on a mismatch; if they match but the strap has changed, re-map the code and soft-reset |
| `0x55` | soft reset pending | `settings_soft_reset` MAIN fff99340 |
| anything else | not initialised | `boot_factory_reset` MAIN fff991e3: write the destination code and stamps, rebuild defaults from ROM, software reset |

The resets are crash-safe. The factory init writes `0xFF` **before** rebuilding the defaults, and the soft reset writes `0x55` first, so an interrupted reset repeats on the next boot. The last byte of the ROM state default is `0xAA`, which restores the valid magic when the defaults are saved. **C**

Two fix-ups run on every boot, so they also apply after a restore: **C**

- any character of the 5-character ID (EE `0x478`) outside `0-9 A-Z a-z` becomes `*`;
- `ee_read_vfo_record` (MAIN fff97307) patches a band-2 VFO record that reads `01 74 00` (174.000 MHz) to `81 74 00`, moving it just above the band-1 edge. **C** (code), **I** (that it is a migration fix).

## 4.7 What is protected

- A restore never writes EE `0x0400`–`0x047F` (alignment, ID, destination code, stamps). **C**
- The PC raw EEPROM poke (PC command `0xF4`, `pccmd_f4_ee_write64` MAIN fffad635) refuses start addresses `0x400`–`0x47F`. Only the start address is checked. A 64-byte poke just below `0x400` wraps within its EEPROM page and cannot reach the block, but one that starts at `0x4C1`–`0x4FF` would wrap to `0x400` and up if the EEPROM has 256-byte pages, as inferred. **C** (refusal, no end check), **I** (both wrap arguments)
- **But the 2-byte raw poke is not protected.** PC command `0xF1` (`pccmd_f1_ee_write2` MAIN fffad4e8) writes two bytes at an EEPROM0 address taken from the frame with no address check: neither the handler nor its callees (`ee_begin_write` MAIN fff96dc2, `i2c_send_byte` MAIN fff96fed, `i2c_stop` MAIN fff981ac) compare against `0x400`/`0x480`, unlike `0xF4` (`CMP #0x400` / `CMP #0x480` at MAIN fffad651/fffad659). So a PC can overwrite the identity and RF-alignment block two bytes at a time. **C** (code; not tested on a radio). PC command `0xFE` also writes one byte of the block, the destination code at `0x47D`. **C**
- Restoring a backup from another radio therefore does **not** carry over its RF alignment. (An early range note said it would; that was corrected.) **C**

Evidence: [../notes/settings_memory_map.md](../notes/settings_memory_map.md), [../notes/settings_writeback.md](../notes/settings_writeback.md), [../notes/main_rB.md](../notes/main_rB.md), [../notes/main_types.md](../notes/main_types.md) ·
Open questions: unknown channel-record bits are listed in [settings_memory_map](../notes/settings_memory_map.md) §5
