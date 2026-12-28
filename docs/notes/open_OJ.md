# Open item 13: the PC-command set (OJ)

*Source: static reading of the MAIN V01.03 bundle and ROM. Nothing here was tried on a radio, and no serial traffic was captured. C = seen in code or data; I = reasoned.*

## Verdict

**Resolved for the code (C).** All 31 entries of `g_pccmd_handler_tbl` (MAIN fff85d0c) were read in the disassembly. 28 commands do something, 3 (`0xF5`, `0xF8`, `0xF9`) always answer NAK. The set is an alignment and production-test protocol: raw DAC, ADC, EEPROM and transmitter control (**I** for the purpose). Partly open: the board-level effect of some lines, and the line speed, which rests on a register-bit reading (**I**).

Three existing statements need correcting: the port speed is 9600, not 4800 bit/s (**I**, strong); `0xF0` reads two bytes, not one (**C**); and the "TX power" and "TX modulation" names of serial-DAC channels 1 and 7 are swapped (**C** from the adjust-mode items).

## 1. Transport

- **Port:** SCI1. `sci_init_sci1_sci6` MAIN fff90c31 writes SMR=0x01, SCMR=0xF2, SEMR=0x40, BRR=0x4D (**C**). SMR bits 3–6 are 0 and SCMR bit 4 is 1, so the format is 8 data bits, no parity, 1 stop bit, LSB first (**C** for the values, **I** for the field meaning).
- **Speed: 9600 bit/s (I, strong).** SEMR=0x40 is taken as BGDM=1, ABCS=0. For that setting Renesas gives a divisor of 32·2^(2n−1)·(N+1), half of the ABCS=BGDM=0 divisor ([R01AN2085, Table 5.1](https://www.renesas.com/en/document/apn/rx64m-rx71m-group-using-scig-bit-rate-modulation-function), for RX64M/RX71M). 48 MHz / (32·2·78) = 9615 bit/s. The 4800 figure in the older notes uses the divisor 64 and ignores the SEMR bit. Independent support: SUB's baud table `g_sci_baud_tbl` (SUB ffe00118) holds the same pair 01/4D for 9600, with a halving bit set there too (SEMR=0x10, SUB ffe422af). Not checked: that bit 6 is BGDM in the manual of the exact MAIN part.
- **Gate:** commands are read only by `pccmd_rx_poll` MAIN fffaccd5, whose only caller is `pccmd_mode_loop` MAIN fff902c7 (direct branches searched in `disasm.asm`; neither address occurs as a ROM pointer in either byte order). `sys_init_and_run` enters that loop only when `g_sys_state_flags` (0x397CC) bit 4 is set (MAIN fff901af–fff901d0), and only `pccmd_probe_at_boot` sets it (MAIN fff905d2). So the PC must answer at power-up; there is no way in later, and no command that leaves the mode short of a reset or power-off. **C**
- **Probe:** `main` MAIN fff9005f calls `pccmd_probe_at_boot` MAIN fff90555 on every boot that gets that far. It sends the single byte `0x20`, resets the receiver, waits 16 TPU1 periods (80 Hz, about 200 ms) and requires **exactly one** received byte (`g_sci1_rx_head` == 1) equal to `0x30` (MAIN fff905c4–fff905d1). **C**
- **The probe itself changes the radio.** On success it sets `bt_dial` bit 7 (EE `0xF9`), forces the region byte (EE `0xA0`) to `0x30` and saves the state block (MAIN fff90600–fff9060e). On later boots without a PC the sticky bit still forces the region to `0x30` in RAM. In addition `ui_pcmode_reset_band_modes` MAIN fffa204c puts both bands in VFO mode (A on 144, B on 430 MHz), makes A the main band, and clears scan, PMG and WX modes. **C**
- **Frame:** `[cmd][len][len−1 data bytes][sum8]`, total len+2 bytes, sum8 = low byte of the sum of all earlier bytes (MAIN fffacd1a–fffacd6d). A frame is never shorter than 3 bytes, so len 0 and len 1 both mean "no data". There is no start or end delimiter. **C**
- **Lookup:** `0x30`–`0x3F` → entries 0–15, `0xF0`–`0xFE` → entries 16–30 (cmd + 0x20, modulo 256). `0x00`–`0x2F`, `0x40`–`0xEF` and `0xFF` answer NAK. The checksum is tested first. **C**
- **Replies:** ACK is the single byte `0x06`, NAK the single byte `0x15`. Data replies use the request frame format, repeat the command byte and carry their own sum8. NAK does not tell a bad checksum, an unknown command and a refused command apart. **C**
- **Length is never validated.** The only reader of the received length byte besides the frame assembler is `0xF0`, which echoes it (search for references to 0x37B9F). A short frame with a good sum therefore runs with stale bytes left in the buffer from earlier traffic. The largest frame (257 bytes) runs past `g_sci1_rx_pkt` (144 bytes) into `g_sci1_tx_buf` but ends at 0x37C9E, inside it. **C**
- **No timeout.** `g_sci1_pkt_pos` is cleared only by `sci1_rx_reset` MAIN fffacb2c, which in this mode runs after each reply. A truncated frame waits forever for its missing bytes. Bytes with a receive error are dropped silently (`sci1_rxi_isr` MAIN fffacb7f). **C**
- **Half duplex:** while a reply is going out (`g_ee_dev_sel` bit 4) the poll handles nothing, and bytes received meanwhile are discarded by the reset at its end (MAIN fffacdc9–fffacde1). A PC must wait for each reply. **C**
- Every accepted command also sets `SYS_REDRAW`. The display link to SUB keeps running (`link_tick`), and SUB shows the A-ADJ banner (`notes/open_OB.md`). **C**

## 2. The 31 commands

"Data" lists the bytes after the length byte. `band`: 0 = A, any other value = B. "TX state" always means band **A**'s `MODE_TX_ACTIVE` (0x304F8 bit 7), even for commands that address band B. Unless stated, a command writes no EEPROM and does not key the transmitter. All rows are **C** unless tagged.

| Cmd | Handler | Proposed name | Data (request len) | Refused (NAK) when | Effect | Reply |
|---|---|---|---|---|---|---|
| `0x30` | ffface20 | `pccmd_30_recall_mem` | channel u16 BE, band (4) | TX on; channel unused | recalls a memory channel through `mem_recall_channel` fffa583e; for band B first clears the "disabled" bit of `0xF6`. State block marked dirty | ACK |
| `0x31` | fffad37b | `pccmd_31_read_adc` | none (1) | never | one conversion each | `31 08` AD1-AN003, AD0-AN004, AD0-AN002, AD0-AN003, AD0-AN001, 0, 0, sum |
| `0x32` | fffacf85 | `pccmd_32_set_bpf_dac` | value, band (3) | TX on | serial DAC channel 5 (A) or 6 (B), RX band-pass tuning voltage | ACK |
| `0x33` | fffacf34 | `pccmd_33_set_tx_power_dac` | value (2) | TX off | serial DAC channel 7, TX power drive, raw. **Hazard** | ACK |
| `0x34` | fffad1be | `pccmd_34_get_smeter` | band (2) | band A asked while TX on | reads `smeter` 0x3056C / 0x3057C | `34 03` level (0–10, or `FF`), band, sum |
| `0x35` | fffacfd3 | `pccmd_35_tx_on` | none (1) | never | **keys the transmitter** | ACK |
| `0x36` | fffad003 | `pccmd_36_tx_off` | none (1) | never | `tx_end` fff8d80d; also clears 0x397B8 bit 3, which nothing reads | ACK |
| `0x37` | fffad017 | `pccmd_37_set_tone_level` | value (2) | TX off, or neither bit 5 nor bit 6 of 0x30507 set | `g_tone_lvl_cur` 0x393DF = value·0xD1 >> 8 | ACK |
| `0x38` | fffad061 | `pccmd_38_set_deviation_dac` | value (2) | TX off | serial DAC channel 1, TX deviation, raw | ACK |
| `0x39` | fffad088 | `pccmd_39_set_ref_dac` | value, flags (3) | never | flags bit 0: 0 → audio-IC register 0x34 = 0x0C and DAC channel 3; 1 → 0x0D and DAC channel 8. Flags bit 1 skips the DAC write. Sets or clears `RFC_ADJ_OVERRIDE` | ACK |
| `0x3A` | fffad0d7 | `pccmd_3a_reset` (keep) | none (1) | never | quiesces ports, delays, **software reset**; DPSBKR0 = 2, so the radio boots and probes again | none |
| `0x3B` | fffad22f | `pccmd_3b_get_version` (keep) | none (1) | never | ROM fff807f8 | `3B 05` 4 version bytes, sum |
| `0x3C` | fffad13b | `pccmd_3c_set_sql_vol` | squelch, volume, band (4) | never | 0x39566/67 squelch level, 0x39568/69 volume (used only in PC mode) | ACK |
| `0x3D` | fffad176 | `pccmd_3d_send_tone` | code (2) | TX off | 0–0x0F DTMF digit; 0x11 1750 Hz; anything else stops the tone | ACK |
| `0x3E` | ffface83 | `pccmd_3e_set_vfo` | see §3 (9) | TX on; frequency invalid | sets frequency, power, squelch type, tone and mode; **writes EE** on a VFO-band change | ACK |
| `0x3F` | fffad318 | `pccmd_3f_get_destination` (keep) | none (1) | never | ROM fff807fd, strap, 0x3942D | `3F 04` market, strap 0/1, destination code, sum |
| `0xF0` | fffad415 | `pccmd_f0_ee_read2` | address u16 BE (3) | never | raw I2C read of **2** bytes, no address check | `F0` len, byte at addr+1, byte at addr, sum |
| `0xF1` | fffad4e8 | `pccmd_f1_ee_write2` | address u16 BE, byte for addr+1, byte for addr (5) | **never** | raw 2-byte **EE write**, no address check. **Hazard** | ACK |
| `0xF2` | fffad58c | `pccmd_f2_factory_reset_off` | none (1) | never | **erases memories and settings**, then deep standby. **Hazard** | ACK, then the radio is off |
| `0xF3` | fffad5c0 | `pccmd_f3_ee_read64` (keep) | address u16 BE (3) | never | reads 64 bytes, no address check | `F3 41`, 64 bytes, sum |
| `0xF4` | fffad635 | `pccmd_f4_ee_write64` (keep) | address u16 BE, 64 bytes (67) | start address 0x400–0x47F | 64-byte **EE write**. **Hazard** | ACK |
| `0xF5` | fffad693 | `pccmd_f5_nak` (keep) | – | always | none | NAK |
| `0xF6` | fffad697 | `pccmd_f6_disable_band_b` | non-zero (2) | value 0 | band B to memory mode with `ui_mode_flags` bit 6 set: receive inhibited, PTT refused | ACK |
| `0xF7` | fffacf67 | `pccmd_f7_set_auto_spur` | on/off (2) | never | 0x397C2 bit 7: non-zero turns the per-frequency spur tables back on in PC mode | ACK |
| `0xF8` | fffad6c6 | `pccmd_f8_nak` (keep) | – | always | none | NAK |
| `0xF9` | fffad6ca | `pccmd_f9_nak` (keep) | – | always | none | NAK |
| `0xFA` | fffad2a5 | `pccmd_fa_get_sub_version` (keep) | none (1) | never | SUB frame bytes +0x3E, +0x3F | `FA 04` major, high nibble, low nibble, sum |
| `0xFB` | fffad6ce | `pccmd_fb_set_pll_r8_inhibit` | on/off (2) | TX on | 0x397BE bit 3: non-zero leaves PLL register 8 bit 10 clear when TX is next tuned | ACK |
| `0xFC` | fffad6fd | `pccmd_fc_set_aic_reg1a` | 0–0x0E (2) | TX off; value ≥ 0x0F | RAM block2[0x2F], audio-IC register 0x1A from ROM fff806ba; not saved | ACK |
| `0xFD` | fffad732 | `pccmd_fd_set_rx_att` | 0, 1, ≥2 (2) | value ≥2 and PB.7 high | PA.2 low / high / high; `memlist` bits; rebuilds squelch and S-meter tables | ACK |
| `0xFE` | fffad7af | `pccmd_fe_set_variant` (keep) | code (2) | ROM market ≠ 1; code > 15; code needs the strap and it is absent | destination code to **EE 0x47D**. **Hazard** | ACK |

## 3. Details and evidence

- **`0x30`:** the channel is a zero-based index into `g_mem_used_cache` 0x305A4 with no check against its 1099 entries (MAIN fffa584e–fffa5857). An index past the end reads unrelated RAM as the "used" flag. **C**
- **`0x31`:** `adc0_read` returns the register shifted right by 2 (by 1 for AN003 and AN001), and only the low byte is sent, so large readings on those two could wrap. The channel uses are the supply voltage (AD1-AN003, `main`), the S-meter (AN004/AN002, `meter_smeter_poll` fff934f3) and squelch noise (AN003 receiver 1, AN001 receiver 2, `sql_set_threshold_read` fff94972). **C**
- **`0x32`:** channels 5 and 6 are the ones `rf_set_bpf_tune_dac` fff8b077 drives. The command calls `dac8_write` directly and does not update that function's "last sent" cache (0x38082–0x38085), so a later retune to the same cached value will not restore the DAC. Band A always means channel 5, regardless of `RFA_RX_SWAP`. **C**
- **`0x33` and `0x38`, which is which:** adjust item 2 POWER edits block2[10+power] and applies it through fff8dfb0 → fff8e008 → `dac8_set_ch7`. Adjust item 3 DEVIATION edits block2[0x12]/[0x13] and applies it through fff8dd2f → `dac8_set_ch1`. Also, channel 7 is stepped down by `g_pa_temp_state` and set to 0 at the end of TX, while channel 1 is halved for `MODE_NARROW`. So channel 7 is power and channel 1 deviation, the opposite of the current names. **C**
- **`0x33` hazard:** the byte goes to the drive DAC unclamped and bypasses the calibration and the temperature step-down in fff8e008. A later power recalculation can overwrite it. **C** (code), **I** (that a high value can overdrive the PA)
- **`0x34`:** `FF` is returned when `sql_scope_flags` bit 5 (0x30504 / 0x30514) is set. `tick_8hz` fff9295b debounces that bit from P0.2 / PA.1, and `band0_task_tx_end` fff8d76e drops TX on it, so it looks like "PLL not locked" (**I**).
- **`0x35`:** sets `MODE_TX_ACTIVE` on band A, posts the PTT event and runs it at once (`txrx_ptt_event` fffa20b3 → `tx_start` fff899a2). The normal checks for an out-of-band frequency and WX mode still apply, but ACK is sent either way, so ACK does not prove that the radio transmits. Nothing ties TX to the serial link: if the PC disappears, TX continues until `0x36`, the bit-5 condition above, a reset or power-off, or the TOT if one is set (`timers_tick_apo`; TOT code 0 is off). **C**
- **`0x3C`:** the squelch byte is doubled and indexes 33-entry threshold tables (`sql_rx1_set_read` fff948dc), so 0–16 is the usable range; the volume indexes the 32-byte `g_vol_curve_tbl`. Neither is checked, so larger values read past the tables. The byte is a level, not a noise value. **C**
- **`0x3E` layout:** data = `[100M/10M][1M/100k][10k/1k][power][sql][tone][mode][band]`. Power: 0 or 1 low, 2 mid, ≥3 high. Squelch: 0 off, 1 tone encode, 2 tone squelch, ≥3 DCS. Tone: < 0x32 is a CTCSS index, otherwise the DCS index plus 0x32. Mode: 0 or 1 FM, 2 narrow, ≥3 AM; shift and split are cleared. Sources: MAIN fffaceb9–fffacf16 and `vfo_freq_entry_commit` fff894f7. The nibbles are not checked to be decimal, and the last two index the 50-entry `g_subkhz_encode_lut`. The band mode is set to VFO before validation, so a NAK can still leave the mode changed. When the VFO band changes, `ee_write_vfo_record` runs. **C**
- **`0x39`:** DAC channels 3 and 8 are the ones `dac8_load_cal` fff90643 loads from block2[0x2C] and [0x2D], the two REFERENCE adjust values. **C**
- **`0xF2`:** `settings_soft_reset` fff99340 → `settings_load_defaults` fff99353 → `mem_clear_all` fff98757. It does not call `adj_load_defaults`, so the alignment block survives. It restores the region from the destination code, and the ROM defaults clear the sticky PC bit (byte 0 for `bt_dial` in all three default blocks). **C**
- **`0xF6`:** bit 6 is tested together with memory mode by `band_eval_rx_inhibit` fff889b8 and `txrx_ptt_event`. `0x30` and `0x3E` for band B clear it. **C**
- **`0xF7`:** the test in fff8a25b and fff8dd2f is "PC mode and bit 7 clear, or special mode → skip the spur lookup". Without `0xF7` the PC therefore controls the reference choice through `0x39`. **C**
- **`0xFB`:** MAIN fff8a62d–fff8a63f. What R8 bit 10 does in the PLL chip was not identified.
- **`0xFD`:** `memlist` bit 0 also selects the second set of squelch and S-meter calibration values. Unlike `band_validate_and_init` fff89106, the command does not reload DAC channel 4 from block2[0x30]/[0x31]. **C**. That PA.2 is an attenuator is **I**.
- **`0xFE`:** without the strap only codes 1, 3, 5, 7, 9, 11 and 13 are accepted (ROM fff83c85). `ee_write_dest_code` fff97881 stores the code with the strap in bit 7. The region byte is not updated by the command itself. **C**

## 4. The EEPROM commands re-verified

**`0xF4` refuses start addresses 0x400–0x47F: confirmed, C.** MAIN fffad63d–fffad65d builds the 16-bit address from the two request bytes, loads it **zero-extended** (`MOVU.W`) and compares it as a 32-bit value: `CMP #0x400` / `BLT` → write, then `CMP #0x480` / `BLT` → NAK. The branches are signed, but a zero-extended 16-bit value is never negative, so addresses 0x8000–0xFFFF are not misjudged. There is no addition in the check and so no overflow. The address written is the one checked.

**But only the start address is checked, not the end.** `ee_wr_tail64` fff98135 clocks out 64 bytes in one I2C write with no split at page boundaries (**C**), so what happens at a page end depends on the EEPROM, which wraps within its page:

- Start 0x3C1–0x3FF: the write would run past 0x3FF, but 0x400 is a page boundary for any usual page size, so it wraps to the start of the lower page and does not reach the block (**I**, as 04 §4.7 already says).
- Start **0x4C1–0x4FF**: accepted by the check. If pages are 256 bytes, as `settings_memory_map.md` §1.1 infers from the 180-byte write at 0x6800, the page is 0x400–0x4FF and the bytes past 0x4FF wrap to **0x400 upwards**. A start of 0x4FF would put 63 bytes at 0x400–0x43E, inside the RF alignment data. With 128-byte pages this cannot happen. **I**: it depends on the EEPROM type, which was not identified on the board.

So "0xF4 cannot reach the block" is not safe to say. A tool should refuse any 64-byte write whose start is not a multiple of 64.

**`0xF1` has no address check: confirmed, C.** MAIN fffad4e8–fffad589 copies the two address bytes to `g_ee_addr` 0x39AA4, calls `ee_begin_write` fff96dc2 and sends two data bytes. The handler has no compare on the address, and neither do `i2c_start_ack_poll` fff96bec, `i2c_send_word_addr` fff96d23, `i2c_send_byte` fff96fed or `i2c_stop` fff981ac. All of 0x0000–0xFFFF in the A0 space is writable, including 0x400–0x47F. The first byte on the I2C bus is request byte 5 (→ addr), then byte 4 (→ addr+1); `0xF0` returns them in the same swapped order. At the last address of a page the second byte wraps to the page start (**I**).

**Side effects shared by these commands (C unless tagged):**

- They reach only the A0 space. `g_ee_dev_sel` bit 0 selects A2, no PC command sets it, and its users set and clear it around each access.
- They do not refresh the RAM mirrors, so a value written to EE 0xA0–0xFF can be overwritten by the next state-block save.
- `0xF0` and `0xF1` end with `i2c_stop`, not `ee_stop_finish`, so `SYS_EE_BUSY` (0x393CC bit 6) stays set until the next normal EE access. `isr_irq14_power_fail` fff8fd7a skips the state save while it is set, so a power cut in that window loses unsaved state (**I** for the outcome).
- ACK means the bytes were sent, not that the EEPROM finished its write cycle; the next access polls for that.
- `0xF1` waits for the I2C acknowledge of each byte with no timeout, so a missing acknowledge would hang the radio.

## 5. Hazards, for documentation

| Command | What can go wrong |
|---|---|
| entering PC mode | region forced to `0x30` and the sticky factory flag saved in EE |
| `0xF1` | writes anywhere in A0, including the RF alignment, ID, destination code and stamps at 0x400–0x47F. The alignment data is specific to the radio |
| `0xF4` | overwrites any settings or memories; may reach 0x400–0x43E from starts 0x4C1–0x4FF (**I**) |
| `0xFE` | writes the destination code at 0x47D, inside the block that `0xF4` protects |
| `0xF2` | erases all memories and settings and powers off |
| `0x35` | transmits, and does not stop when the PC goes away |
| `0x33`, `0x38`, `0x37` | raw power, deviation and tone levels while transmitting |

## 6. What is still unknown

- Confirmation of the 9600 bit/s speed on a radio, and the MAIN part's own SEMR table.
- The EEPROM type and page size, which decide the 0x4C1–0x4FF case.
- PLL register 8 bit 10 (`0xFB`), audio-IC registers 0x1A and 0x34, and the board functions of PA.2 and PB.7 (`0xFD`).
- The code-to-key mapping of the DTMF digits in `0x3D`.
- Which PC program uses the set.

## 7. Proposed edits

### 7.1 Names tables (88 cell edits)

The renames in `main_rA.tsv`, `main_vMA.tsv` and `main_vMB.tsv` belong together (power and deviation are swapped in all of them); apply all or none. `main_types.spec` and other comments that quote the old names need the same replacement. No new rows were needed, so there is no `main_oOJ.tsv`.

| file | address | column | old | new |
|---|---|---|---|---|
| annotations/main/main_backup.tsv | ffface20 | name | `pccmd_30_handler` | `pccmd_30_recall_mem` |
| annotations/main/main_backup.tsv | ffface20 | type | `void pccmd_30_handler(void)` | `void pccmd_30_recall_mem(void)` |
| annotations/main/main_backup.tsv | ffface20 | comment | `PC cmd 0x30 (table 0xFFF85D0C[0]); u16 param -> fffa583e, band select from param byte 2; meaning not analysed` | `PC cmd 0x30 [ch u16 BE][band 0=A else B]: recall memory channel (mem_recall_channel); NAK if band A transmits or channel unused; channel not checked against 1099` |
| annotations/main/main_backup.tsv | fffad37b | name | `pccmd_31_handler` | `pccmd_31_read_adc` |
| annotations/main/main_backup.tsv | fffad37b | type | `void pccmd_31_handler(void)` | `void pccmd_31_read_adc(void)` |
| annotations/main/main_backup.tsv | fffad37b | comment | `PC cmd 0x31: replies 7 values from fff96290/fff961db (len 8); meaning not analysed` | `PC cmd 0x31: reply len 8 = low bytes of ADC1 AN003 (supply), ADC0 AN004, AN002 (S-meter), AN003, AN001 (noise), 0, 0` |
| annotations/main/main_backup.tsv | fffacf85 | name | `pccmd_32_handler` | `pccmd_32_set_bpf_dac` |
| annotations/main/main_backup.tsv | fffacf85 | type | `void pccmd_32_handler(void)` | `void pccmd_32_set_bpf_dac(void)` |
| annotations/main/main_backup.tsv | fffacf85 | comment | `PC cmd 0x32: band select, fff95e71(5/6,param); meaning not analysed` | `PC cmd 0x32 [val][band 0=A else B]: serial DAC ch 5 (A) / 6 (B), the RX BPF tuning voltage; NAK if band A transmits; rf_set_bpf_tune_dac cache not updated` |
| annotations/main/main_backup.tsv | fffacf34 | name | `pccmd_33_handler` | `pccmd_33_set_tx_power_dac` |
| annotations/main/main_backup.tsv | fffacf34 | type | `void pccmd_33_handler(void)` | `void pccmd_33_set_tx_power_dac(void)` |
| annotations/main/main_backup.tsv | fffacf34 | comment | `PC cmd 0x33: fff95d98(param); meaning not analysed` | `PC cmd 0x33 [val]: serial DAC ch 7 = TX power drive, raw and unclamped; NAK unless band A transmits. HAZARD: PA drive` |
| annotations/main/main_backup.tsv | fffad1be | name | `pccmd_34_handler` | `pccmd_34_get_smeter` |
| annotations/main/main_backup.tsv | fffad1be | type | `void pccmd_34_handler(void)` | `void pccmd_34_get_smeter(void)` |
| annotations/main/main_backup.tsv | fffad1be | comment | `PC cmd 0x34: replies band A/B byte [0x3056C]/[0x3057C] (0xFF when inactive); meaning not analysed` | `PC cmd 0x34 [band 0=A else B]: reply [level 0-10, or 0xFF when sql_scope_flags bit5 is set][band]; NAK for band A while it transmits` |
| annotations/main/main_backup.tsv | fffacfd3 | name | `pccmd_35_handler` | `pccmd_35_tx_on` |
| annotations/main/main_backup.tsv | fffacfd3 | type | `void pccmd_35_handler(void)` | `void pccmd_35_tx_on(void)` |
| annotations/main/main_backup.tsv | fffacfd3 | comment | `PC cmd 0x35; meaning not analysed` | `PC cmd 0x35: KEYS THE TRANSMITTER on the main band (MODE_TX_ACTIVE, txrx_post_ptt_event, ui_evt_poll -> tx_start); ACK even if already on or refused` |
| annotations/main/main_backup.tsv | fffad003 | name | `pccmd_36_handler` | `pccmd_36_tx_off` |
| annotations/main/main_backup.tsv | fffad003 | type | `void pccmd_36_handler(void)` | `void pccmd_36_tx_off(void)` |
| annotations/main/main_backup.tsv | fffad003 | comment | `PC cmd 0x36: clears [0x397B8] bit3, fff8d80d; meaning not analysed` | `PC cmd 0x36: tx_end (back to receive), always ACK; also clears g_pccmd_flags bit3, which nothing reads` |
| annotations/main/main_backup.tsv | fffad017 | name | `pccmd_37_handler` | `pccmd_37_set_tone_level` |
| annotations/main/main_backup.tsv | fffad017 | type | `void pccmd_37_handler(void)` | `void pccmd_37_set_tone_level(void)` |
| annotations/main/main_backup.tsv | fffad017 | comment | `PC cmd 0x37: [0x393DF]=param*0xD1>>8; meaning not analysed` | `PC cmd 0x37 [val]: g_tone_lvl_cur = val*0xD1>>8 (CTCSS/DCS TX level); NAK unless band A transmits with sql_mode_word low byte bit5 or bit6 set` |
| annotations/main/main_backup.tsv | fffad061 | name | `pccmd_38_handler` | `pccmd_38_set_deviation_dac` |
| annotations/main/main_backup.tsv | fffad061 | type | `void pccmd_38_handler(void)` | `void pccmd_38_set_deviation_dac(void)` |
| annotations/main/main_backup.tsv | fffad061 | comment | `PC cmd 0x38: fff95ddc(param); meaning not analysed` | `PC cmd 0x38 [val]: serial DAC ch 1 = TX deviation (see tx_set_power_level note), raw; NAK unless band A transmits` |
| annotations/main/main_backup.tsv | fffad088 | name | `pccmd_39_handler` | `pccmd_39_set_ref_dac` |
| annotations/main/main_backup.tsv | fffad088 | type | `void pccmd_39_handler(void)` | `void pccmd_39_set_ref_dac(void)` |
| annotations/main/main_backup.tsv | fffad088 | comment | `PC cmd 0x39; meaning not analysed` | `PC cmd 0x39 [val][flags]: flags bit0 0 -> audio IC reg 0x34=0x0C + DAC ch 3, 1 -> 0x0D + DAC ch 8 (REFERENCE adjust values block2[0x2C]/[0x2D]); bit1 = skip the DAC write; always ACK` |
| annotations/main/main_backup.tsv | fffad13b | name | `pccmd_3c_handler` | `pccmd_3c_set_sql_vol` |
| annotations/main/main_backup.tsv | fffad13b | type | `void pccmd_3c_handler(void)` | `void pccmd_3c_set_sql_vol(void)` |
| annotations/main/main_backup.tsv | fffad13b | comment | `PC cmd 0x3C: stores 2 bytes into [0x39566/68] or [0x39567/69]; meaning not analysed` | `PC cmd 0x3C [sql][vol][band 0=A else B]: PC-mode squelch level and volume bytes, no range check, always ACK` |
| annotations/main/main_backup.tsv | fffad176 | name | `pccmd_3d_handler` | `pccmd_3d_send_tone` |
| annotations/main/main_backup.tsv | fffad176 | type | `void pccmd_3d_handler(void)` | `void pccmd_3d_send_tone(void)` |
| annotations/main/main_backup.tsv | fffad176 | comment | `PC cmd 0x3D; meaning not analysed` | `PC cmd 0x3D [n]: 0-0x0F DTMF digit, 0x11 1750 Hz T-CALL, any other value stops the tone; NAK unless band A transmits` |
| annotations/main/main_backup.tsv | ffface83 | name | `pccmd_3e_handler` | `pccmd_3e_set_vfo` |
| annotations/main/main_backup.tsv | ffface83 | type | `void pccmd_3e_handler(void)` | `void pccmd_3e_set_vfo(void)` |
| annotations/main/main_backup.tsv | ffface83 | comment | `PC cmd 0x3E: 6 BCD nibbles -> 0x386ED.. then fff894f7 (likely frequency entry, I)` | `PC cmd 0x3E [3 BCD freq][power][sql][tone][mode][band]: set VFO (vfo_freq_entry_commit); NAK if band A transmits or frequency invalid; writes the VFO record to EE on a band change` |
| annotations/main/main_backup.tsv | fffad415 | name | `pccmd_f0_ee_read_byte` | `pccmd_f0_ee_read2` |
| annotations/main/main_backup.tsv | fffad415 | type | `void pccmd_f0_ee_read_byte(void)` | `void pccmd_f0_ee_read2(void)` |
| annotations/main/main_backup.tsv | fffad415 | confidence | `I` | `C` |
| annotations/main/main_backup.tsv | fffad415 | comment | `PC cmd 0xF0: bit-banged I2C read at EEPROM0 addr from frame, 1 byte reply (I2C detail: main_eeprom)` | `PC cmd 0xF0 [addr u16 BE]: raw read of 2 bytes at A0 addr; reply [byte addr+1][byte addr]; length byte echoed; leaves SYS_EE_BUSY set` |
| annotations/main/main_backup.tsv | fffad4e8 | name | `pccmd_f1_ee_write_bytes` | `pccmd_f1_ee_write2` |
| annotations/main/main_backup.tsv | fffad4e8 | type | `void pccmd_f1_ee_write_bytes(void)` | `void pccmd_f1_ee_write2(void)` |
| annotations/main/main_backup.tsv | fffad4e8 | confidence | `I` | `C` |
| annotations/main/main_backup.tsv | fffad4e8 | comment | `PC cmd 0xF1: bit-banged I2C write of 2 bytes at EEPROM0 addr from frame, then ACK` | `PC cmd 0xF1 [addr u16 BE][byte for addr+1][byte for addr]: raw 2-byte A0 write, NO address check. HAZARD: can write EE 0x400-0x47F; leaves SYS_EE_BUSY set` |
| annotations/main/main_backup.tsv | fffad58c | name | `pccmd_f2_handler` | `pccmd_f2_factory_reset_off` |
| annotations/main/main_backup.tsv | fffad58c | type | `void pccmd_f2_handler(void)` | `void pccmd_f2_factory_reset_off(void)` |
| annotations/main/main_backup.tsv | fffad58c | comment | `PC cmd 0xF2: fff99340, ACK, delay, fff9072f; meaning not analysed` | `PC cmd 0xF2: settings_soft_reset (erases memories, loads defaults, keeps EE 0x400 block), ACK, delay, deep standby. HAZARD: data loss` |
| annotations/main/main_backup.tsv | fffad697 | name | `pccmd_f6_handler` | `pccmd_f6_disable_band_b` |
| annotations/main/main_backup.tsv | fffad697 | type | `void pccmd_f6_handler(void)` | `void pccmd_f6_disable_band_b(void)` |
| annotations/main/main_backup.tsv | fffad697 | comment | `PC cmd 0xF6; meaning not analysed` | `PC cmd 0xF6 [non-zero]: band B to memory mode with ui_mode_flags bit6 set (receive inhibited, PTT refused) until 0x30/0x3E for band B; NAK for 0` |
| annotations/main/main_backup.tsv | fffacf67 | name | `pccmd_f7_handler` | `pccmd_f7_set_auto_spur` |
| annotations/main/main_backup.tsv | fffacf67 | type | `void pccmd_f7_handler(void)` | `void pccmd_f7_set_auto_spur(void)` |
| annotations/main/main_backup.tsv | fffacf67 | comment | `PC cmd 0xF7: sets/clears [0x397C2] bit7; meaning not analysed` | `PC cmd 0xF7 [on]: g_disp_misc_flags bit7; non-zero re-enables the per-frequency spur tables in PC mode (pll_tune_current_band, tx_set_power_level)` |
| annotations/main/main_backup.tsv | fffad6ce | name | `pccmd_fb_handler` | `pccmd_fb_set_pll_r8_inhibit` |
| annotations/main/main_backup.tsv | fffad6ce | type | `void pccmd_fb_handler(void)` | `void pccmd_fb_set_pll_r8_inhibit(void)` |
| annotations/main/main_backup.tsv | fffad6ce | comment | `PC cmd 0xFB: sets/clears [0x397BE] bit3; meaning not analysed` | `PC cmd 0xFB [on]: g_rf_cal_flags bit3; non-zero leaves PLL R8 bit10 clear at the next TX tune in PC mode; NAK while band A transmits` |
| annotations/main/main_backup.tsv | fffad6fd | name | `pccmd_fc_handler` | `pccmd_fc_set_aic_reg1a` |
| annotations/main/main_backup.tsv | fffad6fd | type | `void pccmd_fc_handler(void)` | `void pccmd_fc_set_aic_reg1a(void)` |
| annotations/main/main_backup.tsv | fffad6fd | comment | `PC cmd 0xFC: [0x30357]=param (<0xF), fff8b03b; meaning not analysed` | `PC cmd 0xFC [0-0x0E]: RAM block2[0x2F] and audio IC reg 0x1A from g_aic_reg1a_cal_tbl; NAK unless band A transmits; not saved to EE` |
| annotations/main/main_backup.tsv | fffad732 | name | `pccmd_fd_handler` | `pccmd_fd_set_rx_att` |
| annotations/main/main_backup.tsv | fffad732 | type | `void pccmd_fd_handler(void)` | `void pccmd_fd_set_rx_att(void)` |
| annotations/main/main_backup.tsv | fffad732 | comment | `PC cmd 0xFD: port 0x8C02A bit2 + [0x3984A] by param 0/1/2; meaning not analysed` | `PC cmd 0xFD [0/1/2+]: PA.2 + memlist MEML_ATT_B (1, 2+), MEML_KEY_80 (2+ only, NAK if PB.7 high); rebuilds SQL and S-meter tables; DAC ch 4 not updated` |
| annotations/main/main_backup.tsv | fff90c31 | comment | `Boot init: SCI6 SMR=0 BRR=2 SCMR=F2 SEMR=0 (500 kbit/s @48 MHz I); SCI1 SMR=1 BRR=0x4D SCMR=F2 SEMR=0x40 (4800 bit/s I); IPR/IER for vectors 60/61/86/87/110` | `Boot init: SCI6 SMR=0 BRR=2 SCMR=F2 SEMR=0 (500 kbit/s @48 MHz I); SCI1 SMR=1 BRR=0x4D SCMR=F2 SEMR=0x40 (9600 bit/s I: BGDM=1); IPR/IER for vectors 60/61/86/87/110` |
| annotations/main/main_backup.tsv | fffaccd5 | comment | `Assembles [cmd][len][len-1 bytes][sum8] at 0x37B9E from ring 0x309F0; bad sum/cmd -> NAK; cmd 0x30-0x3F / 0xF0-0xFE dispatched via table 0xFFF85D0C` | `Assembles [cmd][len][len-1 bytes][sum8] at 0x37B9E from ring 0x309F0; bad sum/cmd -> NAK; cmd 0x30-0x3F / 0xF0-0xFE dispatched via table 0xFFF85D0C; no inter-byte timeout, handlers never check len` |
| annotations/main/main_backup.tsv | fffad7af | comment | `PC cmd 0xFE: EXP firmware only, variant <=15 (odd-only without strap, table 0xFFF83C85) -> [0x3942D], saved via fff97881` | `PC cmd 0xFE [code 0-15]: EXP firmware only; without the strap only odd codes 1-13 (table 0xFFF83C85); writes g_dest_code to EE 0x47D (fff97881), inside the identity block. HAZARD: takes effect at the next region evaluation` |
| annotations/main/main_backup.tsv | fffad2a5 | comment | `PC cmd 0xFA: replies 3 bytes from SUB frame bytes 0x37196/0x37197 (SUB firmware version, I)` | `PC cmd 0xFA: reply 3 bytes, SUB firmware version from SUB frame +0x3E (BCD to binary) and the two nibbles of +0x3F (SUB link_build_reply ffe41051 fills them from its version string)` |
| annotations/main/main_backup.tsv | fffad2a5 | confidence | `I` | `C` |
| annotations/main/main_backup.tsv | fff902c7 | confidence | `I` | `C` |
| annotations/main/main_rA.tsv | fff8dd2f | name | `tx_set_power_level` | `tx_set_deviation` |
| annotations/main/main_rA.tsv | fff8dfb0 | name | `tx_set_mod_cur` | `tx_set_power_cur` |
| annotations/main/main_rA.tsv | fff8e008 | name | `tx_set_mod_level` | `tx_set_power_drive` |
| annotations/main/main_rA.tsv | fff8e008 | type | `void tx_set_mod_level(char uhf, char mode)` | `void tx_set_power_drive(char uhf, char mode)` |
| annotations/main/main_rA.tsv | fff8e11e | name | `tx_mod_off` | `tx_power_drive_off` |
| annotations/main/main_vMA.tsv | 3807e | name | `g_dac_txpwr_want` | `g_dac_txdev_want` |
| annotations/main/main_vMA.tsv | 3807f | name | `g_dac_txpwr_cur` | `g_dac_txdev_cur` |
| annotations/main/main_vMA.tsv | 38086 | name | `g_dac_txmod_want` | `g_dac_txdrive_want` |
| annotations/main/main_vMA.tsv | 38087 | name | `g_dac_txmod_cur` | `g_dac_txdrive_cur` |
| annotations/main/main_vMB.tsv | fff80759 | name | `g_txpwr_trim_vhf_tbl` | `g_txdev_trim_vhf_tbl` |
| annotations/main/main_vMB.tsv | fff80781 | name | `g_txpwr_trim_uhf_tbl` | `g_txdev_trim_uhf_tbl` |
| annotations/main/main_vMB.tsv | fff807ae | name | `g_txmod_trim_vhf_tbl` | `g_txdrive_trim_vhf_tbl` |
| annotations/main/main_vMB.tsv | fff807c4 | name | `g_txmod_trim_uhf_tbl` | `g_txdrive_trim_uhf_tbl` |
| annotations/main/main_timers_popup.tsv | 39566 | name | `g_pc_sql_noise_a` | `g_pc_sql_level_a` |
| annotations/main/main_timers_popup.tsv | 39567 | name | `g_pc_sql_noise_b` | `g_pc_sql_level_b` |
| annotations/main/main_rA.tsv | fff8dd2f | comment | `TX power: EE cal g_ee_block2[0x12] (VHF) / [0x13] (UHF) + ROM per-freq table fff80759/fff80781, halved if 0x304f8.5 (low power), spur corrections; fff95ddc(level) (serial DAC ch1)` | `TX deviation: EE cal g_ee_block2[0x12] (VHF) / [0x13] (UHF) (the bytes adjust item 3 DEVIATION edits) + ROM trim fff80759/fff80781, halved for MODE_NARROW, spur corrections; fff95ddc(level) (serial DAC ch1)` |
| annotations/main/main_rA.tsv | fff8e008 | comment | `Modulation level = EE g_ee_block2[10+mode+uhf] (+ per-freq ROM fff807ae/fff807c4 trim), fff95d98(level) (DAC ch7), then tx_mod_state` | `TX power drive = EE g_ee_block2[10+power+uhf] (the bytes adjust item 2 POWER edits; power 0 high, 2 mid, 4 low) + ROM trim fff807ae/fff807c4, folded back by g_pa_temp_state; fff95d98(level) (DAC ch7)` |

### 7.2 docs/writeup/05-main-sub-link.md

§5.1, old: `| MAIN | SCI1 (`0x8A020`) | PC command port | 4800 bit/s | **C** (registers), **I** (baud) |`

New: `| MAIN | SCI1 (`0x8A020`) | PC command port | 9600 bit/s, 8N1 | **C** (registers), **I** (baud) |`

§5.7, replace everything from the line `| Item | Value | Tag |` to the line `Most other handlers (`pccmd_XX_handler`) are not understood yet; that is an open question.` with:

```markdown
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
| `0xFB` | on/off | keep PLL register 8 bit 10 clear in TX (purpose unknown) | ACK | **C** |
| `0xFC` | 0–14 | audio-IC register `0x1A` setting, RAM only (TX only) | ACK | **C** |
| `0xFD` | 0, 1, 2 | receiver line PA.2, probably an attenuator | ACK | **C**, **I** (purpose) |
| `0xFE` ⚠ | code | write the destination code to EE `0x47D` (EXP firmware only) | ACK | **C** |
```

Footer, old: `#13 (most PC-command` + newline + `handlers), ` New: `#13 (the PC-command set on hardware), `

### 7.3 docs/writeup/04-settings-storage.md §4.7

Old: `A 64-byte poke just below `0x400` wraps within its EEPROM page, so it cannot reach the block either. **C** (refusal), **I** (the wrap argument)`

New: `Only the start address is checked. A 64-byte poke just below `0x400` wraps within its EEPROM page and cannot reach the block, but one that starts at `0x4C1`–`0x4FF` would wrap to `0x400` and up if the EEPROM has 256-byte pages, as inferred. **C** (refusal, no end check), **I** (both wrap arguments)`

Old: `So a PC can overwrite the identity and RF-alignment block two bytes at a time. **I** (static reading; not tested on a radio)`

New: `So a PC can overwrite the identity and RF-alignment block two bytes at a time. **C** (code; not tested on a radio). PC command `0xFE` also writes one byte of the block, the destination code at `0x47D`. **C**`

### 7.4 docs/notes/link_protocol.md

Line 33, old: `PCLK/(64*2*78) = **4800** @ 48 MHz` New: `PCLK/(32*2*78) = **9600** @ 48 MHz (SEMR bit 6 = BGDM halves the divisor; notes/open_OJ.md §1)`

Line 35, old: `restores the 4800-baud PC-port setting` New: `restores the 9600-baud PC-port setting`

### 7.5 docs/notes/main_rA.md

Old: `[0x12]/[0x13] TX power VHF/UHF, [10..] modulation level` New: `[0x12]/[0x13] TX deviation VHF/UHF, [10..] TX power drive`

### 7.6 docs/open-questions.md

Contents table, old: `| 13 | [Most PC-command handlers](#13-most-pc-command-handlers) | main |` New: `| 13 | [The PC-command set on hardware](#13-the-pc-command-set-on-hardware) | main |`

Replace section 13 with:

```markdown
## 13. The PC-command set on hardware

Label: `main`

- **Addresses:** the PC-command handler table `g_pccmd_handler_tbl` `MAIN fff85d0c` (31 entries).
- **Known:** all 31 handlers, the framing and the entry gate are documented from the code (**C**, `notes/open_OJ.md`; summary in `writeup/05-main-sub-link.md` §5.7). `0xF1` has no address check and `0xF4` checks only its start address (**C**).
- **Unknown:** the line speed is 9600 bit/s by the register setting (**I**); the EEPROM page size decides whether a `0xF4` write starting at `0x4C1`–`0x4FF` wraps into `0x400` (**I**); PLL register 8 bit 10 (`0xFB`), and the lines PA.2 and PB.7 (`0xFD`).
- **Approach:** listen for the `0x20` probe byte at power-up to settle the speed, which needs no reply and changes nothing. Read the EEPROM marking for the page size. Do not test the write commands on a radio whose alignment block has not been saved.
```

## New open items

- `g_pccmd_flags` 0x397B8 has one reference in the image, the clear in `0x36`. It is a leftover, or its other users were compiled out.
- `tx_mod_state_10` / `_7` / `_3` follow the power level in fff8e008 (high, mid, low), so their names probably need the same power/deviation correction. Not checked here.
- `sql_scope_flags` bit 5 looks like "PLL not locked" (P0.2 / PA.1 debounced by `tick_8hz` fff9295b; ends TX, blanks the S-meter). If confirmed, it deserves a name in `work_hold_flags_t`.
- `sci1_poll_text_tx` fffad7fb runs only in the normal loops, so its text output is separate from the PC-command set. Nothing sets its trigger, 0x397A6 bit 2, by a direct bit-set, and no code references its text buffer 0x37DAE except to read it.
