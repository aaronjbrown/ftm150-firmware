# FTM-150 MAIN CPU: settings memory (serial EEPROM) map

*Source: MAIN settings EEPROM map (EEPROM driver `fff96b00`–`fff99200`). Dated 2026-11-14. Cleaned copy of the workspace findings file.*

Scope: MAIN CPU firmware `FTM-150_MAIN_EXP_V0103` only. All addresses are MAIN addresses. "EE" means an address in
the settings EEPROM. "A0:" and "A2:" name the two 64 KiB I2C address spaces (device-select bytes 0xA0 and 0xA2).
RAM↔EE mirrors are given as `RAM 0x…`. Multi-byte EEPROM fields are big-endian, the same as MAIN RAM.

Each claim is marked **CONFIRMED** (seen directly in code or ROM data) or **INFERRED** (reasoned from the evidence).

---

## 1. Medium and driver

### 1.1 Physical medium: bit-banged I2C serial EEPROM, CONFIRMED

| Item | Value | Evidence |
|---|---|---|
| Bus | I2C, bit-banged in software (no RIIC/SCI/RSPI peripheral is used) | `FUN_fff96fed` (send byte, MSB first), `FUN_fff96de1` (receive byte), `FUN_fff96bec` (START + control byte + ACK poll), `FUN_fff981ac` (STOP). CONFIRMED |
| SCL | Port 7 bit 7: `PODR7 0x8C027` bit 7 | toggled around every data bit. CONFIRMED |
| SDA | Port C bit 2: `PODRC 0x8C02C` bit 2 (out), `PIDRC 0x8C04C` bit 2 (in), `PDRC 0x8C00C` (=6 drive / =2 release) | CONFIRMED |
| Control byte | `0xA0 | (([0x397A0] & 1) << 1)` for writes and `… | 1` (0xA1/0xA3) for reads | `FUN_fff96bec`, `FUN_fff96ca4`. CONFIRMED |
| Word address | 16 bits, sent high byte first, from `[0x39AA4]` | `FUN_fff96d23`. CONFIRMED |
| Address unit | **bytes** (record n of 16 bytes is at `base + n*0x10`, word tables at `base + n*2`) | all address formulas in §2. CONFIRMED |
| Address spaces | Two 64 KiB spaces: A0 (bit `[0x397A0].0` = 0) and A2 (bit = 1) | CONFIRMED |
| Write completion | ACK polling: START + 0xA0 is repeated up to 500 times until ACK (`FUN_fff96bd9` → `FUN_fff96bec(500)`). Note (main_eeprom): the poll runs at the **start of every** transaction (read or write), not after a write, and a timeout is ignored. | CONFIRMED |
| Part | **Corrected (main_eeprom, §6):** most likely one 1 Mbit EEPROM with **256-byte pages** that takes A16 in control-byte bit 1 (AT24CM01 / M24M01 style). A 24xx1025 uses bit 3 (0xA8) as its block bit, so it does not match. Two 24xx512 parts (128-byte page) also fit badly, because `ee_write_wx_names` (`fff97f4a` → `fff97f92`) writes **180 bytes in one page-write cycle** from A0:0x6800. That write crosses 0x6880 and would wrap on a 128-byte-page part. | INFERRED (the earlier text said "largest single write is 128 bytes", which is wrong) |

`FUN_fff982f1` is a bus-recovery routine (clocks out 0xFF with dummy START/STOP at boot); `FUN_fff8fda9` calls it. CONFIRMED.

### 1.2 Driver layers, CONFIRMED

- Globals: `[0x39AA4]` u16 = EEPROM word address; `[0x30180]` = RAM pointer (a compiler "virtual register");
  `[0x39797]` bit 2 = direction (0 = read, 1 = write); `[0x397A0]` bit 0 = chip select (A0/A2).
- Transfers are fully unrolled. `FUN_fff97190` reads 8 bytes. `FUN_fff97215` writes 8 bytes. Chains such as
  `fff98058…fff980c1` (read) and `fff9810d…fff98180` (write) fall through to give a fixed length. The last byte
  read is NACKed (`FUN_fff980c1`), then STOP (`FUN_fff98180` → `FUN_fff981ac`).

| Entry (read) / (write) | Length | Fixed EE address → RAM | Notes |
|---|---|---|---|
| `fff977d8` (generic, dir from flag) | 16 | caller sets `[0x39AA4]` | main 16-byte record accessor |
| `fff977fd` | 8 | caller | |
| `fff97822` | 4 | caller | |
| `fff97847` | 2 | caller | u16 tables |
| `fff97951` | 1 | caller | single bytes |
| `fff9798e` | 5 | A0:0x478 ↔ RAM 0x393CE | |
| `fff97e34` / `fff97e40` → `fff97e4c` | 128 | A0:`[0x39AC0]` ↔ RAM 0x37F2E | backup/restore block I/O (SD ALL backup) |
| `fff97eb1` / `fff97ebd` → `fff97ec9` | 128 | **A2**:`[0x39AC0]` ↔ RAM 0x37F2E | same, second chip |
| `fff97de1` / `fff97ded` → `fff97df9` | 64 | A0:`[0x39AC0]` ↔ 0x37F2E | callers `fffad5c0`, `fffad635` |
| `fff97e62` (write) | 16 | A0:`[0x39AC0]` ← 0x37F2E | used by restore `fffadf1d` |
| `fff97e7c` (write) | 52 | A0:`[0x39AC0]` ← 0x37F2E | used by restore `fffadf1d` (partial block) |
| `fff9803e` (read) | 128 | A0:0x0080 → RAM 0x397D2 | boot resume block |
| `fff981e3` (write) | 128 | A0:0x0080 ← 16 B (A record) + 16 B (B record) + 96 B RAM 0x397F2 | power-down save |
| `fff97fe1` / `fff97fed` → `fff97ff9` | 128 | A0:0x0280 ↔ RAM 0x30000 | |
| `fff97eeb` / `fff97ef7` → `fff97f03` | 96 | A0:0x0400 ↔ RAM 0x30328 | |
| `fff97db3` / `fff97dbf` → `fff97dcb` | 80 | A0:0x5600 ↔ RAM 0x304A8 | |
| `fff97f3e` / `fff97f4a` → `fff97f56` | 180 | A0:0x6800 ↔ RAM 0x399A0 | |
| `fff98692` (read) | 1 × 1099 | A0:0x0800 + 16n, byte 0 only → RAM 0x305A4[n] | channel "used/band" cache |
| `fff9903d` (read) | 1 × 9 | A0:0x0300 + 16k, byte 0 only → RAM 0x312A0[k] | DTMF "slot empty" cache |

---

## 2. Address map

### 2.1 Chip A0 (control byte 0xA0)

| Start      | End        | Size        | Content                                                                                                                                                                                                                                                                                                                                           | RAM mirror                                                          | Evidence / status                                                                                                                                                        |
| ---------- | ---------- | ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 0x0000     | 0x007F     | 128         | No functional MAIN accessor. In the SD backup file this range holds the backup header; an ALL restore writes that header here (`fffadf1d`, see `CLNFTM150nn_dat_format.md` §10, in the ftm150-backup repo).                                                                                                                                                                  | –                                                                   | CONFIRMED                                                                                                                                                                |
| 0x0080     | 0x008F     | 16          | Band A "current" channel record (the VFO record of the current band, or the recalled memory record when `[0x39836].4` is set). The format is the channel record in §3.                                                                                                                                                                            | 0x397D2                                                             | `fff981e3` write, `fff983f8` restore at boot. CONFIRMED                                                                                                                  |
| 0x0090     | 0x009F     | 16          | Band B current record                                                                                                                                                                                                                                                                                                                             | 0x397E2                                                             | same. CONFIRMED                                                                                                                                                          |
| 0x00A0     | 0x00FF     | 96          | Operating-state block; see §2.3. 0x00A0 = destination/region code; 0x00FF = init/state magic.                                                                                                                                                                                                                                                     | 0x397F2–0x39851                                                     | `fff981e3`, `fff9803e`; defaults from ROM `fff81f41`/`fff81fa1`/`fff82001` (95 B, chosen by region) in `fff9889a`. CONFIRMED                                             |
| 0x0100     | 0x014F     | 5×16        | Band A VFO records, one per VFO band 0–4 (§3 format)                                                                                                                                                                                                                                                                                              | 0x30198 + band*16                                                   | `fff973bb`: addr = 0x100 + band*16. CONFIRMED                                                                                                                            |
| 0x0150     | 0x019F     | 5×16        | Band B VFO records                                                                                                                                                                                                                                                                                                                                | 0x301E8 + band*16                                                   | `fff973bb`: 0x100 + 0x50 + band*16. CONFIRMED                                                                                                                            |
| 0x01A0     | 0x01EF     | 5×16        | Band A **Home channel** record per band slot (mode 2 at `0xC0`)                                                                                                                                                                                                                                                                                   | 0x30298 (current band only)                                         | `fff9743a`: 0x1A0 + band*16. CONFIRMED; Home confirmed by the `ftm150` experiments                                                                                       |
| 0x01F0     | 0x023F     | 5×16        | Band B Home channel records                                                                                                                                                                                                                                                                                                                       | 0x302A8                                                             | `fff9743a`: 0x1F0 + band*16. CONFIRMED                                                                                                                                   |
| 0x0240     | 0x027F     | 64          | No MAIN accessor                                                                                                                                                                                                                                                                                                                                  | –                                                                   | INFERRED unused                                                                                                                                                          |
| 0x0280     | 0x02FF     | 128         | Settings block 1 (menu/global settings bytes; for example 0x30000/0x30010 = u16 channel numbers per band, 0x30020[0..8] = 9-slot function list, 0x30052–0x30055 = EPCS pager RX/TX codes − 1; full menu map in `settings_menu_map.md`, in the ftm150-backup repo). RAM 0x30000–0x300FF is initialised from ROM `fff82060` (256 B), but only the first 128 B are stored here. | 0x30000–0x3007F                                                     | `fff97ff9`; defaults `fff9889a`. Block CONFIRMED; field meanings INFERRED                                                                                                |
| 0x0300     | 0x038F     | 9×16        | **DTMF memories** 1–9: up to 16 DTMF digit codes, terminated by 0xFF (0xFF in byte 0 = empty)                                                                                                                                                                                                                                                     | 0x30388 (A) / 0x30398 (B) = selected slot (`[0x39819]`/`[0x39829]`) | `fff972b4` (0x300 + idx*16), `fff99006` (clears 9 slots), `fff911a3` (sends the bytes until 0xFF as DTMF), `fff9903d`. CONFIRMED                                         |
| 0x0390     | 0x03AF     | 32          | No MAIN accessor                                                                                                                                                                                                                                                                                                                                  | –                                                                   | INFERRED unused                                                                                                                                                          |
| 0x03B0     | 0x03FF     | 5×16        | Band **B** Home channel names, one per band slot (16-byte name, §3.2)                                                                                                                                                                                                                                                                             | 0x30268                                                             | `fff979d8`: 0x3B0 + bandB*16. CONFIRMED                                                                                                                                  |
| 0x0400     | 0x045F     | 96          | Block 2: RF/alignment-type parameters (for example 0x3032A…, 0x30332[power*2+uhf] = TX power drive values used by `fff8e008`/`fffa5ac1`). Defaults are ROM `fff820e0` (96 B), restored on full reset.                                                                                                                                             | 0x30328–0x30387                                                     | `fff97f03`, `fff99114`. Block CONFIRMED; "alignment" INFERRED                                                                                                            |
| 0x0460     | 0x0477     | 24          | No MAIN accessor                                                                                                                                                                                                                                                                                                                                  | –                                                                   | INFERRED unused                                                                                                                                                          |
| 0x0478     | 0x047C     | 5           | 5-character ASCII string. At boot any byte outside `0-9A-Za-z` is replaced by `*` (0x2A). It may be an opening message or ID.                                                                                                                                                                                                                     | 0x393CE                                                             | `fff9798e`, check in `fff983f8`. CONFIRMED (meaning INFERRED)                                                                                                            |
| 0x047D     | 0x047D     | 1           | Destination/version code 0–15. Mapped by ROM table `fff808c4` to the region byte at EE 0x00A0. Bit 7 mirrors a hardware strap (`[0x397B6].5`, from port `0x8C042`). Copied to backup header +9.                                                                                                                                                   | 0x3942D                                                             | `fff978a9`, `fff99298`, `fff99258`. CONFIRMED                                                                                                                            |
| 0x047E     | 0x047E     | 1           | Stamp, written from ROM `fff807fc` (=0x00) on full init. Reset to 0 if greater than the ROM value.                                                                                                                                                                                                                                                | 0x393D3                                                             | `fff978f4`, check in `fff90069`. CONFIRMED                                                                                                                               |
| 0x047F     | 0x047F     | 1           | Model/variant stamp, written from ROM `fff807fd` (=0x01). A mismatch at boot sets `[0x397CC].5` and calls `fff902ff`. Copied to backup header +8.                                                                                                                                                                                                 | 0x393D4                                                             | `fff9792d`, `fff97943`, check in `fff90069`. CONFIRMED                                                                                                                   |
| 0x0480     | 0x04CF     | 5×16        | Band **A** Home channel names, one per band slot                                                                                                                                                                                                                                                                                                  | 0x30258                                                             | `fff979d8`: 0x480 + bandA*16. CONFIRMED                                                                                                                                  |
| 0x04D0     | 0x04D9     | 5×2         | Band A Home name layout word per band slot (§3.3)                                                                                                                                                                                                                                                                                                 | 0x39856                                                             | `fff97a50`: 0x4D0 + band*2. CONFIRMED                                                                                                                                    |
| 0x04E0     | 0x04E9     | 5×2         | Band B Home name layout word per band slot (0x04DA–0x04DF is a gap)                                                                                                                                                                                                                                                                               | 0x39858                                                             | `fff97a50`: 0x4E0 + band*2. CONFIRMED                                                                                                                                    |
| 0x0500     | 0x07FF     | 768         | No MAIN accessor. 0x0500–0x057F is still read and written as a block by the SYS-mode backup/restore (`fffad8d2`, `fffadf1d`).                                                                                                                                                                                                                     | –                                                                   | INFERRED reserved                                                                                                                                                        |
| **0x0800** | **0x4CAF** | **1099×16** | **Memory-channel records** 0–1098 (§3.1). Index 0–998 = M001–M999 (INFERRED numbering). Index 999–1098 = 50 PMS pairs (odd index = lower edge, next even index = upper edge).                                                                                                                                                                     | edit buffer 0x302B8; band A/B recalled 0x302C8/0x302D8              | `fff9768c`, `fff9761d`, `fff99767`, `fff98692` (n < 1099), `fff98757` (loop `< 1099`), `fff88740` (PMS pairing for index > 0x3E6). CONFIRMED                             |
| **0x4CB0** | **0x5545** | **1099×2**  | **Channel name layout word** per channel (§3.3). Top two bits 11 (`&0xC000==0xC000`) = no name.                                                                                                                                                                                                                                                   | 0x3985A (edit), 0x39852/0x39854 (A/B)                               | `fff97b45`, `fff97cd4`, `fff99400` (0x4CB0 + n*2). CONFIRMED                                                                                                             |
| 0x5546     | 0x55FF     | 186         | No MAIN accessor                                                                                                                                                                                                                                                                                                                                  | –                                                                   | INFERRED unused                                                                                                                                                          |
| 0x5600     | 0x564F     | 5×16        | **PMG** (Primary Memory Group) list, 5 entries (§3.4)                                                                                                                                                                                                                                                                                             | 0x304A8–0x304F7                                                     | `fff97dcb`; delete-and-shift in `fffa01cd`; cleared by `fff98877`. CONFIRMED (PMG name from menu string "PMG" `fff82d72`, INFERRED)                                      |
| 0x5650     | 0x67FF     | –           | No MAIN accessor (inside the CLN/MEM backup range, which reads A0 up to 0x61FF)                                                                                                                                                                                                                                                                   | –                                                                   | INFERRED unused                                                                                                                                                          |
| 0x6800     | 0x689F     | 10×16       | Names/tags of the **10 WX channels** (16-byte names, 0xFF in byte 0 = none)                                                                                                                                                                                                                                                                       | 0x399A0 + i*16                                                      | `fff97f56` (180-byte block), `fff9f84d`/`fff9f958` (edit). ROM WX frequency table at `fff85b91` has exactly 10 entries (162.550…163.275). Block CONFIRMED; "WX" INFERRED |
| 0x68A0     | 0x68B3     | 10×2        | Name layout words for the 10 WX names                                                                                                                                                                                                                                                                                                             | 0x39A40 + i*2                                                       | same. CONFIRMED                                                                                                                                                          |
| 0x68B4     | 0x68FF     | –           | Unused tail of the 0x6880 backup block                                                                                                                                                                                                                                                                                                            | –                                                                   | INFERRED                                                                                                                                                                 |

### 2.2 Chip A2 (control byte 0xA2)

| Start | End | Size | Content | Evidence |
|---|---|---|---|---|
| **0x0000** | **0x44AF** | **1099×16** | **Memory-channel names** (16 bytes per channel, §3.2). Byte 0 = 0xFF means no name; a deleted channel gets all 0xFF. | `fff97aca`/`fff97af9` (addr = n<<4, `[0x397A0]`\|=1), `fff97bb5`, `fff99400`, `fff99767`. CONFIRMED |
| 0x44B0 | 0x7FFF | – | No MAIN accessor apart from the backup reader `fffad8d2`, which reads A2 up to 0x45FF in one mode and 0x7FFF in another. | INFERRED unused |

### 2.3 Operating-state block A0:0x00A0–0x00FF (RAM 0x397F2–0x39851; EE = RAM − 0x39752)

The bytes are per-band state. Band A and band B use parallel structures 0x10 bytes apart.

| EE | RAM | Meaning | Status |
|---|---|---|---|
| 0xA0 | 0x397F2 | Region/destination byte. Low nibble = region index (it selects ROM default tables; values ≥ 0xD use different defaults). Bit 4 = flag (for example it allows the band-enable default). | CONFIRMED use, meaning INFERRED |
| 0xAA | 0x397FC | Checked against 0xFF at boot (`fff9863f`) | CONFIRMED |
| 0xC0 / 0xD0 | 0x39812 / 0x39822 | Band A/B mode: 0 = VFO, 1 = memory, 2 = Home | `fff96713`, `fff9df2e`, `fff9743a`. CONFIRMED |
| 0xC1 / 0xD1 | 0x39813 / 0x39823 | Alternate mode used when `[0x39836]`/`[0x39846]` bit 0 is set | CONFIRMED |
| 0xC2–C3 / 0xD2–D3 | 0x39814 / 0x39824 | Current memory channel index (u16, 0–1098; 0xFFFF = none) | CONFIRMED |
| 0xC4 / 0xD4 | 0x39816 / 0x39826 | Current VFO band index 0–4 (reset to 1 or 3 if > 4) | `fff9863f`. CONFIRMED |
| 0xC5 / 0xD5 | 0x39817 / 0x39827 | Index in WX/special mode | INFERRED |
| 0xC7 / 0xD7 | 0x39819 / 0x39829 | Selected DTMF memory slot 0–8 | CONFIRMED |
| 0xCA / 0xDA | 0x3981C / 0x3982C | Previous mode (saved on mode change) | CONFIRMED |
| 0xCC–CD | 0x3981E–0x3981F | 16-bit bitmap, one bit per WX entry (value 0x20 attribute in the editor; probably skip) | `fff9f84d`, `fff9f958`. CONFIRMED / meaning INFERRED |
| 0xCE–CF / 0xDE–DF | 0x39820 / 0x39830 | Current PMG entry index (u16) | `fff9768c`. CONFIRMED |
| 0xE1 / 0xF1 | 0x39833 / 0x39843 | Band flags: bit 3 = WX/special-channel mode; bit 6 checked by `fff9df2e` | CONFIRMED bits |
| 0xE2 / 0xF2 | 0x39834 / 0x39844 | Band flags (bits 2, 4, 6 used) | CONFIRMED |
| 0xE3 / 0xF3 | 0x39835 / 0x39845 | bit 7 = PMG mode; bit 6 = memory scan limited to the current band; bit 5 = scan only channels whose record byte 0 bit 3 is set | `fff9768c`, scan code around decomp line 7590. CONFIRMED |
| 0xE4 / 0xF4 | 0x39836 / 0x39846 | bit 0 = PMS/secondary mode; bit 4 = current record is a memory recall (0x302C8 is saved at EE 0x80) | `fff981e3`, `fff88740`. CONFIRMED |
| 0xE9 | 0x3983B | bit 6 = which band is the main band; bit 7 checked at boot | CONFIRMED |
| 0xEC / 0xFC | 0x3983E / 0x3984E | BAND SKIP mask (bit n = VFO band n in rotation; menu editor `fffb2806`) | CONFIRMED |
| 0xF9 | 0x3984B | bit 7 tested at boot | CONFIRMED |
| 0xFF | 0x39851 | **Init/state magic**: 0xAA = valid; 0x55 = soft reset pending (`fff99340` path); 0xFF or other = uninitialised, which triggers a full factory init (`fff991e3`) | `fff99146`, `fff9863f`, `fff99322`, `fff99340`. CONFIRMED |

---

## 3. Channel structures

### 3.1 16-byte channel record (memory channels, VFOs, Home channels, A/B resume, PMG inline entries)

The same layout is used everywhere. Decoder: `FUN_fff8706f`, `FUN_fff870d9`, `FUN_fff871ad`, which unpack the record into the working struct at RAM 0x304F8 (band A) / 0x30508 (band B). Re-encoder: `FUN_fff8837f`. Defaults: ROM `fff82150` (memory) and `fff82140`/`fff82250`/`fff82260`/`fff82360` (VFO band 0/2/3/4). For example, the band-1 default is `01 00 01 44 00 04 00 00 00 0C 00 0F 00 00 00 00` (= 144.000 MHz, tone index 12 = 100.0 Hz).

| Off | Size | Field | Encoding | Status |
|---|---|---|---|---|
| +0 | 1 | bit 7 = **used** (channel present) | cleared by delete (`fffa01cd`), and cached for every channel in RAM 0x305A4[n] (`fff98692`) | CONFIRMED |
| | | bits 0–2 = **VFO band** 0–4 (0 = air 108–137, 1 = 144 (137–174), 2 = 174–400 general, 3 = 400 MHz up to at least 550 (UHF CB at 476–477 uses it), 4 = only seen in VFO/Home slot 4, e.g. 850 MHz) | compared with 0x39816; PMS pairs must share it | CONFIRMED field; ranges from captures |
| | | bit 3 = **M-GRP** (memory group membership; scanned when `[0x39835].5` is set) | scan loops; `ftm150` experiment | CONFIRMED |
| | | bit 5 = **SCAN skip** (SCAN = NO). Bits 4–5 are cleared when a VFO is stored to memory (`&0xC7`). Bits 4 and 6 unknown | `fff9f6c9`; `ftm150` experiment | CONFIRMED |
| +1 | 1 | Flags: bit 0 = shift direction (1 = +, 0 = −); bit 1 = repeater shift on; bit 2 = split (TX frequency in +6..+8); bit 3 = reverse active (cleared on store, `&0xF7`); bit 4 = **AM** (RX MODE editor `fffb23c8`; blocks bit 5); bit 5 = **NARROW** (FM BANDWIDTH editor `fffb237a`); bit 6 = ADMS-17 edit mark, no MAIN reader; bit 7 = masked off in working copy | ARS table `fff805e2`, `fff871ad`, menu editors | bits 0–2, 4, 5 CONFIRMED; 3 INFERRED name; 7 unknown |
| +2 | 1 | **RX frequency** high byte: low nibble = 100 MHz digit (BCD); high nibble = sub-10 kHz fraction code: 0 = .000, 2 = +1.25, 3 = +1.667, 4 = +2.5, 5 = +3.333, 6 = +3.75, 8 = +5.0, A = +6.25, B = +6.667, C = +7.5, D = +8.333, E = +8.75 kHz | encoder `fff86eca` (ROM `fff8021c`); per-step snapping tables in `fff875bc` (ROM `fff8039E`/`03EE`/`043E`/`048E`) | CONFIRMED (codes 0/4/8/C also seen in captures) |
| +3 | 1 | RX frequency: tens-of-MHz digit (high nibble) and MHz digit (low nibble), BCD | `fff86eca` | CONFIRMED |
| +4 | 1 | RX frequency: 100 kHz digit (high nibble) and 10 kHz digit (low nibble), BCD | e.g. `01 44 00` = 144.000 MHz, `04 30 00` = 430.000 | CONFIRMED |
| +5 | 1 | High nibble = **squelch/tone type** 0–10 (word table `fff853e6`; labels from menu list `fff84898`): 0 OFF, 1 TONE ENC, 2 TONE SQL, 3 REV TONE, 4 DCS, 5 PR FREQ, 6 PAGER, 7 DCS ENC, 8 TONE DCS, 9 DCS TSQL, 10 JR FREQ. Types 7–9 need SQL EXPANSION; type 10 only exists when the region low nibble is ≥ 0xD (`fffb34ce`); 11 is never selected. Low nibble = **tuning step**: 0 = 5, 1 = 6.25, 2 = 8.33, 3 = 10, 4 = 12.5, 5 = 15, 6 = 20, 7 = 25, 8 = 50, 9 = 100 kHz (labels `fff846be`); VFO AUTO is the flag at state byte 0xE3/0xF3 bit 3 | `fff870d9`, `fff894f7`, `fff871ad`, `fffb34ce`, `fffb2d46` | CONFIRMED |
| +6 | 1 | **TX frequency** (split), same 3-byte encoding as +2..+4 | used when +1 bit 2 is set (`fff871ad`) | CONFIRMED |
| +7 | 1 | TX frequency, MHz digits | | CONFIRMED |
| +8 | 1 | TX frequency, kHz digits | | CONFIRMED |
| +9 | 1 | bits 0–5 = **CTCSS tone index** 0–49 (ROM list `fff83f33`, 67.0…254.1; default 12 = 100.0 Hz). bits 6–7 = **TX power**: `00` HIGH, `01` MED, `10` LOW (index into drive table 0x30332) | `fff894f7`, `fffa5ac1`, `fff8e008`; `ftm150` experiment | CONFIRMED |
| +10 | 1 | bits 0–6 = **DCS code index** 0–103 (ROM `fff83d27` / list `fff83d8f` D023…D754). bit 7 = **Clock Shift** (menu item CLOCK TYPE, editor `fffb2e6d`) | `fff894f7`, `fffb2e6d` | CONFIRMED |
| +11 | 1 | bits 0–4 = **PR FREQUENCY** (user CTCSS) in units of 100 Hz, 3–30 = 300–3000 Hz, default 15 (menu editor `fffb3ad2`, mask `0x1F`; ROM `fff85888`[v] = 0.3·Hz). bits 5–6 = 0 in all captures. bit 7 = memory display mode (1 = name, 0 = frequency; `ftm150` experiment) | `fffb3ad2`, `fffb53ec` | CONFIRMED |
| +12 | 2 | **Repeater offset**, u16 big-endian in **50 kHz units** (12 = 0.6 MHz, 32 = 1.6 MHz, 100 = 5 MHz). Menu range 0.00–99.95 MHz (`fffb2abf`), so the stored value is 0–1999 and the high byte is 0–7 | `fff8faef`/`fff8fb37` (÷20 = MHz, remainder × 5 = 10 kHz × 10); ARS table `fff805e2` | CONFIRMED |
| +14 | 2 | Unknown, 0 in all defaults | – | unknown |

### 3.2 16-byte name (chip A2 channel names; A0 0x3B0/0x480 Home channel names; 0x6800 WX names)

- 16 bytes of characters. Single-byte characters are ASCII/JIS X 0201 (< 0xF0). A pair of bytes is a double-byte character when its layout bit says so (§3.3). Any byte ≥ 0xF0 ends the name; unused bytes are 0xFF. CONFIRMED (`FUN_fffa9068`).
- The display converts ASCII to the LCD glyph code with ROM table `fff827af` (`FUN_fff96abb`: '0'–'9' → 0x00–0x09, 'A'–'Z' → 0x0A–0x23, 'a'–'z' → 0x24–0x3D, space → 0x64). This means names are stored as **ASCII, not in the LCD font**. CONFIRMED. The memory-list view shows the first 8 characters (`fffa7df5`). CONFIRMED.
- A name with byte 0 = 0xFF is treated as no name (`fff99400`, `fff99767`). CONFIRMED.

### 3.3 Name layout word (u16 at A0:0x4CB0 + 2n, 0x4D0/0x4E0 + 2·band, 0x68A0 + 2i)

The word is read MSB first, one code per character: `0` = 1-byte character; `10` = 2-byte character; `11` = end of name. So 0xFFFF or 0xC000 means an empty name, and the code tests `(w & 0xC000) == 0xC000` for "empty". After decoding, the word is OR-ed with ROM `fff85572[count]`. CONFIRMED (`FUN_fffa9068`, `fff99400`).

### 3.4 PMG entry (A0:0x5600 + 16·i, i = 0–4)

| Off | Meaning | Status |
|---|---|---|
| +0 bit 7 | Entry used (the list is packed; delete shifts later entries down, `fffa01cd`) | CONFIRMED |
| +0 bit 4 | 1 = entry links to a memory channel. +2..+3 = u16 channel index, so the record comes from 0x0800 + 16·idx, the name from A2:16·idx and the layout word from 0x4CB0 + 2·idx. | `fff9768c`, `fff97bb5`, `fff97cd4`, `fff97598`. CONFIRMED |
| bit 4 = 0 | The 16 bytes are an inline channel record (§3.1), with no name | `fff9768c`, `fff9748b`. CONFIRMED |

### 3.5 Channel count and numbering

- **1099 records** in total. Loop bound `< 1099` in `fff98757`, the cache 0x305A4–0x309EE (`fff98692` stops at
  0x309EF), and the scan upper bound `0x44A` (= 1098). CONFIRMED.
- Index ≥ 999 (0x3E7) is treated as PMS pairs: partner = idx−1 if idx is even, idx+1 if odd, and both must have the
  same band (`fff88740`). So 999/1000 = P1L/P1U … 1097/1098 = P50L/P50U. Pairing CONFIRMED; L/U naming INFERRED.
- A deleted or blank channel has record byte 0 bit 7 = 0, name = 16 × 0xFF and layout word = 0xFFFF (`fffa01cd`).
  CONFIRMED.

---

## 4. Checksums and magic values

- **No checksum** protects the EEPROM contents itself. No sum or CRC is computed over EEPROM blocks in the driver or at
  boot. CONFIRMED (absence within the code reviewed).
- Validity markers: EE 0x00FF = 0xAA/0x55/0xFF state (§2.3); EE 0x047E/0x047F = ROM stamps (`fff807fc` = 0x00,
  `fff807fd` = 0x01); EE 0x047D = destination code (validated through table `fff808c4`; when invalid,
  `[0x397CC].6` is set). CONFIRMED.
- The backup header (RAM 0x33800, built by `fffadc4d`) copies EE 0x047F (+8) and EE 0x047D (+9) plus ROM `fff807f8`
  (+0x0A) and has a sum8 at +0x7F. That checksum belongs to the SD file format, not to the EEPROM. CONFIRMED.

---

## 5. Open questions

1. The exact meanings of record +0 bits 4 and 6, +1 bit 7, +11 bits 5–6, and +14..+15.
2. Resolved: SQL-type labels, step list and power order are now in §3.1.
3. Resolved: the repeater offset menu range is 0.00–99.95 MHz (stored 0–1999), so +12 is non-zero at ≥ 12.80 MHz.
4. (Resolved; merged into 2.)
5. Done: the set-mode menu fields are mapped in `settings_menu_map.md` (change handlers `0xFFF85DDC`[item],
   display handlers `0xFFF861DC`[item]). Bytes that no menu editor writes are listed there in §4.
6. EE 0x0500–0x07FF, 0x5546–0x55FF, 0x5650–0x67FF and A2 0x44B0–0x7FFF have no MAIN accessor. They may
   be reserved, or written by the PC software through the PC-link raw peek/poke (`fffad5c0`/`fffad635`).
7. Whether the second I2C address space is a separate chip or the upper half of a 1 Mbit device. *(main_eeprom: the 180-byte single write in §6 points to one 1 Mbit device with 256-byte pages (AT24CM01/M24M01 style); INFERRED.)*
8. The double-byte character set used by 2-byte name characters (probably JIS/Shift-JIS for the Japanese market).

---

## 6. Driver function names (table `main_eeprom`)

The full list is in `annotations/main/main_eeprom.tsv`: 135 functions, 18 globals and 1 comment. Everything here was read from `work/bundle/main`.

### 6.1 Calling convention of the driver, CONFIRMED
- The driver takes no register arguments. `g_ee_addr` [0x39AA4] holds the EE address and the compiler virtual register [0x30180] holds the RAM pointer.
  [0x3017F] is the byte shift register: `i2c_send_byte` sends it and `i2c_recv_byte` fills it. Direction is
  `g_ee_ctl_flags` [0x39797] bit 2, and the device is selected by `g_ee_dev_sel` [0x397A0] bit 0.
- Each data area has three entries: `ee_read_X` (clears bit 2), `ee_write_X` (sets bit 2) and `ee_access_X` (sets the address and pointer, then calls a
  fixed-length `ee_xferN`). `ee_xferN` checks bit 2. For a read it calls `ee_begin_read` and then `ee_rd_tailN`. For a write it calls `ee_begin_write`,
  preloads the first byte and then calls `ee_wr_tailN`.
- The length is fixed in the code. The `ee_rd8`/`ee_wr8` blocks are unrolled into fall-through chains:
  read tails 128/96/80/72/64/40/32/16/8/5/4/2 → `ee_rd_last_nack_stop` (`fff980c1`, last byte NACK); write tails
  128/96/80/72/64/40/32/16/8/5/4/2/1 → STOP. The lengths were checked by summing each chain, for example `fff98058` = 4×8 + 96 = 128.
- On a read, every byte gets a master ACK and a store with pointer++ (`i2c_ack_store_byte` `fff971cd`). On a write, the code waits for the slave ACK after each
  byte, increments the pointer and preloads the next byte (`i2c_wait_ack_load_next` `fff97252`). The slave-ACK waits **spin forever**. Only the
  START/control-byte poll has a limit (500 tries, `fff96bd9`), and its result is ignored.

### 6.2 Power-fail interlock, CONFIRMED
- `ee_begin_read` and `ee_begin_write` set [0x393CC] bit 6, the "EE busy" flag. `ee_stop_finish` (`fff98180`) clears it after STOP.
- `fff8fd7a` has no callers (it is probably the power-fail/LVD interrupt). It sets [0x39797] bit 3. If EE is not busy, it saves the resume block at once
  (`ee_write_resume_block` `fff981e3`, preceded by `fff90695` when [0x393CC] bit 7 is clear). If a transfer is running, `ee_stop_finish` does that work when the
  transfer ends: if [0x393CC] bit 7 is set it calls `fff981e3`, otherwise it calls `ee_powerfail_finish` (`fff982d6`). `ee_powerfail_finish` clears [0x393CC] bits 6 and 7 and calls
  `fff90695` (power-off path, which writes PRCR 0x803FE = 0xA502 and SWRR 0x800C2 = 0xA501, a software reset).
- Observation: the PC-link raw peek and poke (`fffad415` and `fffad4e8`, owned by `main_backup`) end with `i2c_stop` (`fff981ac`) and not with `ee_stop_finish`. As a result
  [0x393CC] bit 6 stays set after them, and a later power fail skips the immediate save. Effect INFERRED.

### 6.3 Corrections and additions to §1
- **Part type**: see the corrected row in §1.1. The single 180-byte write at 0x6800 needs pages of 256 bytes or more.
- `fff97f92` (WX names) is a **180-byte** transfer (6×8 + 4 + 128), which matches §1.2. It is also the only write longer than 128 bytes.
- An extra fixed accessor was found: `ee_read_dest_code` / `ee_write_dest_code` / `ee_access_dest_code` (`fff9786c` / `fff97881` / `fff978a9`, A0:0x47D ↔
  0x3942D, 1 byte). The write merges strap [0x397B6].5 into bit 7. After a read, bit 7 is moved to [0x397B6].4 and cleared. The stamps 0x47E and 0x47F are written from
  ROM `fff807fc` and `fff807fd`.
- `ee_write_id5` `fff97982` is an uncalled write twin of `ee_read_id5`, so dead code. Nothing in MAIN writes EE 0x478–0x47C.
- `ee_read_vfo_record` (`fff97307`) patches a band-2 VFO record that reads `01 74 00` (174.000 MHz) to `81 74 00` (174.005 MHz).
- `ee_read_mem_freq_cur` (`fff97598`) reads only 4 bytes (record +2..+5) from A0:0x802 + 16n.
- `ee_read_dtmf_list3` (`fff99399`) reads three DTMF memories starting at slot [0x39412] into 0x3881B, 0x3882B and 0x3883B.

### 6.4 Callers left to other topics (cross-reference)
- `main_settings`: `fff983f8` (boot load of all mirrors), `fff8fda9` (boot), `fff8fd7a` (power-fail ISR), `fff9048d`, `fff90529`,
  `fff90695`, `fff99146`, `fff991e3`, `fff99322`, `fff99340`, `fff99353`, `fff98757`, `fff98877`, `fff9889a`, `fff989be`,
  `fff98c6b`, `fff98fe2`, `fff99006`, `fff990b6`, `fff990e9`, `fff99114`, `fff99400`, `fff99767`, `fff99c23`, `fff88740`,
  `fff888cc`, `fff89000`, `fff8eb30`, `fffa01cd`, `fffa165d`, `fffa04a0`, `fff9f958`, and the menu editors calling `ee_write_settings1`
  (`fffa2ed4`, `fffb4d84`, `fffb12f4`, `fffb1728`, `fffb2657`, `fffb0edf`) and `ee_write_block2` (`fffa5964` … `fffa5f0f`, `fff9c1c8`).
- `main_backup`: `fffad415` and `fffad4e8` (raw 2-byte I2C peek and poke built directly on the primitives), `fffad5c0`, `fffad635`, `fffad8d2`,
  `fffadc4d`, `fffadf1d`, `fffae7da`, `fffaea80`, `fffaec33`.
- Unowned: [0x393CC] is a general flag byte used by 1270 accesses. Bit 5 is "band A is current", bit 6 is EE busy and bit 7 is "resume block dirty" (INFERRED). It was not named.

## 7. On-chip flash check: does MAIN (or SUB) keep settings in RX code/data flash?

**Verdict: NO. CONFIRMED for MAIN and SUB.** All persistent MAIN settings go through the I2C EEPROM driver in §6. Neither CPU
programs its own flash.

Evidence:
1. **globals.tsv, MAIN and SUB.** No address in 0x00100000–0x0010FFFF (E2/data flash), 0x007F0000–0x007FFFFF (FCU
   registers FMODR 0x7FC402, FASTAT 0x7FC410, DFLRE/DFLWE 0x7FC440/0x7FC450, FCURAME 0x7FC454, FSTATR0/1 0x7FFFB0/B1,
   FENTRYR 0x7FFFB2, FRESETR 0x7FFFE8, FCMDR 0x7FFFEA, FCU-RAM 0x7F8000) or 0xFEFFxxxx (FCU firmware) is accessed.
   FWEPROR (0x8C296) is not accessed either. MAIN only touches 0x8C293, 0x8C294 and 0x8C2A0 in that block. Those are clock and reset-domain registers, used
   with PRCR (0x803FE = 0xA502) and SWRR (0x800C2 = 0xA501, software reset) in `fff90695`.
2. **disasm.asm.** A scan of every immediate and `ref` found no constant in those ranges in MAIN. In SUB the only hits are
   `CMP/OR #0x100000` in FAT/exFAT code (`ffe6442d`…`ffe8ecbf`). These are cluster and size arithmetic, not memory references. No FCU command
   sequence (0xE8/0xD0/0x20/0x71/0x50/0xFF written to a flash or FCU address) and no FENTRYR/FSTATR polling loop exists.
3. **Raw images.** A byte scan of both `flash.bin` files, raw and word-swapped, for every FCU register address as 3-byte and
   4-byte LE/BE constants found no matches in MAIN. In SUB there were 24× `e8 ff 7f` and 3× `00 80 7f` / 2× `7f 80 00`. All of these are coincidental: the `e8 ff 7f` hits are the tail
   of `MOV.L #0xffe8fca9,R2` (a string pointer at `ffe667fb`), and the 0x7F80 hits are `#0x807f` masks (`ffe64404`, `ffe647d2`).
4. The ROM default tables that MAIN copies into RAM (e.g. `fff82060`, `fff820e0`, `fff81f41`) are only read. Factory and user
   defaults are restored into the EEPROM, never written back to ROM.
