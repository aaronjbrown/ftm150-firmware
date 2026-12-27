# Open items OE: IRQ14 source (question 5) and the two unexplained power-off paths (question 6)

Program: MAIN V01.03. Sources: `work/bundle/main/{disasm.asm,decomp.c,globals.tsv}`, the interrupt vector table in the ROM image, and public Renesas documents:

- RX65N/RX651 datasheet R01DS0276EJ0240, Table 1.8 "List of Pin and Pin Functions (144-Pin LFQFP)": <https://www.renesas.com/en/document/dst/rx65n-group-rx651-group-datasheet>
- RX72N datasheet, Table 1.9 (144-pin LFQFP): <https://www.renesas.com/en/document/dst/rx72n-group-datasheet>
- Renesas board support package (`r_bsp`: register headers, vector numbers and missing-pin masks per part), commit `bcc409d`: <https://github.com/renesas/rx-driver-package>

C = shown by code, data or a cited document; I = reasoned.

## Question 5: the physical source of IRQ14

**Verdict: resolved at chip level (C); the board net behind the pin is still I.** IRQ14 is pin **PC0** (pin 75 on the 144-pin package), the same pin that is read as `PIDRC.0`. It is an external input, not the low-voltage detector: MAIN never touches an LVD register and uses no digital filter on the interrupt pins. The PFS writes do not narrow the part number, but other evidence points to **RX65N/RX651, 144/145-pin (I)**, not to an RXv3 part.

### Evidence: the pin

- `port_init` `MAIN fff90b84` writes `0x40` to `0x8C1A0`. PFS registers are at `0x8C140 + 8 × port + pin`, so this is PC0PFS, and `0x40` is the ISEL bit (bit 6, "use as IRQn input"). `port_init` leaves PC0 as an input (`PDRC` = `0x02`, `MAIN fff90a3d`) and never sets a mode bit for port C. **C**
- The datasheet offers three IRQ14 pins on the 144-pin package: PC0, PC7 and P46 (IRQ14-DS). MAIN never writes PC7PFS, and P46PFS (`0x8C166`) gets `0x80`, the analogue bit. PC0 is the only one with ISEL set. **C**
- `irq14_power_fail_enable` `MAIN fff90618` sets IRQCR14 (`0x8750E`) = `0x04`, falling edge, priority 15, clears the request and enables it. `sys_init_and_run` calls it at `MAIN fff90244`, straight after a last check that `PIDRC.0` is 1. **C**
- `pwr_ports_safe_state` `MAIN fff90880` clears PC0PFS, so the interrupt pin is disconnected once a shutdown begins. **C**

All PFS writes in `port_init`, with the function on both the RX65N and the RX72N 144-pin tables:

| Pin | PFS address | Value | Function |
|---|---|---|---|
| P03, P05 | 8C143, 8C145 | 80 | DA0, DA1 |
| P15, P17 | 8C14D, 8C14F | 40 | IRQ5, IRQ7 |
| P26, P30 | 8C156, 8C158 | 0A | TXD1, RXD1 |
| P32, P33 | 8C15A, 8C15B | 0A | TXD6, RXD6 |
| P41–P47 | 8C161–8C167 | 80 | AN001–AN007 |
| P55 | 8C16D | 40 | IRQ10 |
| PC0 | 8C1A0 | 40 | **IRQ14** |
| PC6 | 8C1A6 | 40 | IRQ13 |
| PD4 | 8C1AC | 08 | MTIOC8B |
| PE2, PE5 | 8C1B2, 8C1B5 | 80 | AN100, AN103 |

The pins and values are **C**. The ISEL and ASEL pin names are from the datasheet (**C**); the SCI and MTIOC names are also what the code does with those channels (SCI1, SCI6, MTU8).

### Evidence: filter and LVD

- **Digital filter.** The IRQ filter registers IRQFLTE0/1 and IRQFLTC0/1 (`0x87510`–`0x87517`) have no access, so the filters keep their reset state (off). Only IRQCR5, 7, 10, 13 and 14 are written. IRQ13 is set up by `tone_decoder_start` `MAIN fff8daf7` and `tone_setup_band` `MAIN fffb4d97`; it has nothing to do with power. **C**
- **LVD.** No access to LVD1CR1/SR, LVD2CR1/SR (`0x800E0`–`0x800E3`), LVCMPCR (`0x8C297`), LVDLVLR (`0x8C298`), LVD1CR0/LVD2CR0 (`0x8C29A`/`0x8C29B`), or to the reset-status registers around them. The deep-standby wake set-up touches only DPSIER0, DPSIFR0 and DPSIEGR0. **C** for the absence in this image. Voltage monitor 0 can still be on through the option-setting memory, which is not in the image.
- Search method: every resolved `0x8xxxx` and `0xCxxxx` reference in `disasm.asm`, plus a text search for base + displacement forms (`0xc29x[Rn]`) and literal bases near those registers. An address computed at run time would escape this.

### Evidence: all readers of PIDRC.0

`PORTC_PIDR` (`0x8C04C`) has 31 reads: 11 test bit 0, 18 test bit 2 (I2C data) and 2 take bit 6 (`isr_tpu3_tgi3a` `MAIN fffb5c73`, `fffb5e7d`). The bit-0 readers:

| Reader | Result when bit 0 = 0 |
|---|---|
| `main` fff8fdd4, fff8ff35, fff8ff87, fff90023 | `pwr_off_or_reset` |
| `sys_init_and_run` fff9023e | `pwr_off_or_reset` |
| `boot_scan_poweron_keys` fff903b4 | `pwr_off_or_reset` |
| `ee_load_chan_used_cache` fff986ad | `pwr_off_or_reset`, tested for each of the 1099 channels |
| `pwr_off_or_reset` fff9069d | deep standby; when 1, software reset instead |
| `pwr_shutdown` fff906d7, fff906ef | stops waiting and goes to deep standby at once |
| `pwr_release_hold` fff90741 | runs its body; when 1, does nothing |

All eleven agree with "1 = supply present, 0 = supply gone". The code behaviour is **C**. That the net is the DC input (and not, for example, the output of a voltage-detector chip) is **I**. The supply level itself is measured separately, on AN103 (PE5), by `adc1_read(8)`.

`pwr_release_hold` `MAIN fff9073a` does not drop a power-hold line. With the supply gone it drives PC0, the sense pin, low as an output (`PDRC` = 3), waits 20 × `delay_loop(50)`, then makes it an input again (`PDRC` = 2). **C**. This looks like discharging the sense node before standby (**I**). PC1, the other bit it touches, is a line that `audio_speaker_mute` `MAIN fff95b84` also drives.

### Evidence: the part number

| Evidence | RX65N/RX651 | RX72N / RX72M | RX66N | RX671 |
|---|---|---|---|---|
| Missing-pin masks. `port_init` ORs P0 `50`, P1 `03`, P5 `80`, P8 `30`, P9 `F0`, PF `DF`, PG `FF`, PJ `D7` into the direction registers (`MAIN fff90a84`–`fff90adf`). `r_bsp` 144/145-pin masks: | all equal | RX72N equal, but it also has ports H, K, L, M, N, Q, which MAIN never writes; RX72M differs (P0 `D0`, P9 `30`) | as RX72N | no port G |
| `0x8101C`, written 0 and read back in `clk_init` `MAIN fff9643f` | ROMWT | MEMWAIT | not in the header | ROMWT |
| Vector slots 17 and 46–48, which are 0 in MAIN's table | not assigned | GROUPIE0, SSIE0, SSIE1 | same as RX72N | assigned |
| `0x89066`, written in `adc_init` | ADSHCR | ADSHCR | ADSHCR | not in the header |

- The vector table has a stub in nearly every slot that has a source on the RX65N (exceptions: slots 50 and 51 below; slot 94 has a stub but no source in any of these headers), so the zeros in slots 17 and 46–48 speak against RX72N, RX72M, RX66N and RX671. **C** (data), **I** (conclusion).
- RAM use fits as well: `ram_clear_globals` `MAIN fff90e4c` clears `0x30000`–`0x3FFFF`, which ends exactly at the top of the RX65N's 256 KB. ICLK = 48 MHz with ROMWT = 0 is inside the RX65N zero-wait limit of 50 MHz. **I**
- **The RXv3 argument in `main_core.md` §1 is wrong.** EXTB is not unique to RXv3: SUB, which this repo documents as RXv2, writes it too (`sub_core.md` §2), and the `r_bsp` start-up code sets it for the RX65N, an RXv2 part. The MAIN disassembly has no RXv3-only instruction (no `SAVE`/`RSTR`, `BFMOV`/`BFMOVZ`, double-precision instruction or three-operand `XOR`). Compiler settings could also explain that absence, so it supports RXv2 but does not prove it.
- Slots 50 and 51 (RIIC1) are 0 too. The header defines RIIC1 for the whole RX65N group, so either the table came from an older header or the part has no RIIC1. The flash size is not determined.

### What is still unknown

- The circuit between PC0 and the DC input: threshold, delay and hold-up time. This needs a schematic or a probe.
- The exact part number. The marking on the chip would settle it.

## Question 6: the power-off paths in fff8f9ab and fffa4251

**Verdict: resolved (C for the mechanism, I for the design intent).** Neither path is a timer, a user function or a menu setting. Both are fail-safes for a memory-channel search that finds nothing. `0x39A92` counts channels tried within one call; it has no time unit. APO is a separate path.

### `mem_search_check_slot` fff8f9ab (call at fff8f9ed)

- The search loop `mem_search_loop` `MAIN fff8f94d` steps the candidate (`0x30186`) and wraps from 1099 (`0x44B`) to 0. `mem_search_check_slot` compares it with the start channel (`0x38777`). If they are equal, the whole list has been searched. In "find a free channel" mode it returns 1 (`MAIN fff8f9c8`). In "find a used channel" mode it sets the current band's mode byte (`0x39812` or `0x39822`) to 0 = VFO, sets the dirty bit and calls `pwr_off_sequence`. **C**
- Its two callers are `mem_find_first_used` `MAIN fff8f8e8` and `mem_search_loop` `MAIN fff8f976`. `mem_find_first_used` cannot reach the power-off: it sets the start to 999, sets `0x393CD` bit 3, and with that bit the loop stops before 999 (`MAIN fff8f95f`–`fff8f969`). That leaves `mem_search_next_used` `MAIN fff8f90d`, whose only caller is `mem_recall_validate_cur` `MAIN fff8f831`. **C**
- **Trigger:** a band is recalled in memory mode, its channel is empty, and none of the channels 0–1098 is marked used in `g_mem_used_cache` (`0x305A4`). **C**
- Normal use cannot produce this. `mem_delete_channel` `MAIN fffa01cd` refuses channel index 0, and `mem_clear_all` `MAIN fff98757` always writes channel 0 as used. It needs a corrupted or unreadable EEPROM, or an outside write to it. **I**

### `mem_step_next_used` fffa4251 (call at fffa4788)

- `g_mem_step_count` `0x39A92` has one user, this function: cleared on entry (`MAIN fffa425b`), incremented once per channel tried in the upward loops for band A (`MAIN fffa432f`) and band B (`MAIN fffa45b9`), and compared with 1999. `globals.tsv` and the disassembly show no other reference. **C**
- Without a scan running the limit cannot be reached: the upward step returns with an error once the index passes `0x44A`, and in PMG mode once it passes 5. Only the scan case wraps, from 999 to 0. 2000 tries is therefore two full passes. **C**
- **Trigger:** an upward memory scan step finds no channel in two passes that is used, not marked skip, and inside the memory-group or band filter. It then sets the mode to VFO, sets the dirty bit and powers off. **C**
- The scan start already guards against this: `key_mem_scan_hold_b` `MAIN fffa3abe` and `_a` `MAIN fffa3b6f` call `mem_find_first_used` and show the "no memory" popup when nothing matches, and `band_a_reload` `MAIN fffa1f36` / `band_b_reload` `MAIN fffa1fde` drop to VFO. The power-off should need the list or the filter to change while the scan runs. **I**
- The **downward** loops have no counter. In a downward scan with no eligible channel, the wrap 0 → 998 repeats without an exit. **C** (static reading, not observed on a radio).

Setting VFO and the dirty bit first means the saved state block restarts the radio in VFO mode, away from the failing search. **I**

### All callers of `pwr_off_sequence` fff90e73

There are six call sites, all `BSR`. No branch jumps to the function, and its address does not occur as a 32-bit pointer in the ROM image.

| Call | Function | Trigger | Status |
|---|---|---|---|
| fff9212f | `pwrkey_poll` fff92081 | Power-key bit (`0x3715E` bit 0, from the SUB frame) held for 40 polls at 20 Hz = 2 s: `g_pwrkey_timer` counts `0xD8` → `0x100` | C |
| fff926a4 | `timers_countdown_40hz` fff9216f | SUB link lost: no complete SCI6 frame since the last check (`0x39798` bit 5, set by `isr_sci6_rxi` fffa6f78; checked at 10 Hz) **and** P33 low for 5 s | C |
| fff92ab6 | `timers_tick_apo` fff92a86 | APO timer `0x39AAA` (1 Hz countdown) reaches 0 while PTT is not active (with PTT active it is reloaded); SET item 27 "APO", byte `0x397F6` (EE `0xA4`) | C |
| fff93808 | `pwr_supply_voltage_poll` fff9370a | Supply reading `g_supply_volt` > `0xA9` (17.0 V if the unit is 0.1 V), unless special mode or PC-probe mode is on | C (path), I (unit) |
| fff8f9ed | `mem_search_check_slot` fff8f9ab | No used memory channel at all | C |
| fffa4788 | `mem_step_next_used` fffa4251 | Upward memory scan, no eligible channel in 2000 tries | C |

### Time base

- `isr_tpu1_tgi1a` runs `tick_soft_timers` `MAIN fff918d7` at 80 Hz. That function toggles `0x39796` bit 1, and on every second call toggles bit 2, which selects `0x3979D` bit 5 or bit 4 (`MAIN fff919d2`–`fff91a0a`). Each of those events therefore comes at **20 Hz**, not 40 Hz. **C**
- Bit 5 → `timers_tick_40hz` `MAIN fff92168`: 20 Hz. Bit 4 → `pwrkey_poll`: 20 Hz, and every fifth time (`MAIN fff91a9e`) `tick_8hz` `MAIN fff9295b`: **4 Hz**. Every fourth `tick_8hz` (`MAIN fff92a7c`) → `timers_tick_apo`: **1 Hz**. **C**
- Cross-check: `apo_timer_reload` `MAIN fff96824` loads setting × 1800, and the menu labels run 0.5–12.0 hours for settings 1–24. That needs exactly 1 Hz. The "40hz" and "8hz" in three function names are twice the real rate.
- `g_pwr_hold_timer` `0x39AFE` is loaded with 400 while P33 is high and counts down in `tick_soft_timers`, at 80 Hz: 5 s. **C**

### P33 is the SUB link's receive line

P33 is RXD6 (PFS `0x0A`, `PMR3` = `0x0D`), the receive pin of the MAIN↔SUB link, and MAIN also reads its level through `PIDR3.3`. Before standby it becomes IRQ3 (PFS `0x40`, `MAIN fff90872`), with a rising-edge wake (DPSIEGR0 bit 3, `MAIN fff907a4`). **C**. So MAIN wakes, and stays on, when SUB drives its transmit line high; the "power key = P33" wording in older notes describes this indirectly at best. The key itself reaches MAIN as a bit in the SUB frame. **I**

### What is still unknown

- Whether a scan-skip or memory-group change during a scan can really reach either no-match case. The key handlers that run during a scan were not traced.

## Proposed edits

### `docs/open-questions.md`

Remove the sections "## 5. The physical source of IRQ14 (power fail)" and "## 6. What triggers the power-off paths at fff8f9ab and fffa4251" with their contents rows. If the numbering has to stay, replace the bodies with:

> **5.** Resolved at chip level (`notes/open_OE.md`): IRQ14 is PC0, the pin read as `PIDRC.0`; no LVD register is used (**C**). Still open: the circuit between PC0 and the DC input, and the exact MAIN part number (RX65N/RX651, 144/145-pin, **I**). Both need the board.

> **6.** Resolved (`notes/open_OE.md`): both are fail-safes for a memory search that finds no channel (**C**). They are not tied to a timer or a menu setting.

### Other documents

| File | Old text | New text |
|---|---|---|
| `docs/notes/main_core.md` | `RXv3 core with an FPU (EXTB exists only on RXv3). **CONFIRMED**` | `RXv2 or RXv3 core with an FPU (both have EXTB; SUB, an RXv2 part, writes it too). **CONFIRMED**` |
| `docs/notes/main_core.md` | `PC6/PC0 (IRQ13/14). **INFERRED** from RX65N pin tables.` | `PC6/PC0 (IRQ13/14). **CONFIRMED** from the ISEL bits and the RX65N/RX72N 144-pin tables (open_OE.md).` |
| `docs/notes/settings_writeback.md` | `\| fff9216f \| SUB heartbeat `0x39798.5` lost \| I \|` | `\| fff9216f \| SUB link lost: no SCI6 frame (`0x39798.5`) and P33 (RXD6) low for 5 s \| C \|` |
| `docs/notes/settings_writeback.md` | `\| fff8f9ab / fffa4251 \| set mode = VFO + dirty, then power-off \| I \|` | `\| fff8f9ab / fffa4251 \| fail-safe: memory search or upward memory scan finds no channel; mode = VFO + dirty, then power-off (open_OE.md) \| C \|` |
| `docs/notes/settings_writeback.md` | open questions 1 and 2 at the end of the file (IRQ14 source; callers fff8f9ab and fffa4251) | remove, with a pointer to `open_OE.md` |
| `docs/writeup/02-main-platform.md` | `an RXv3 core with an FPU; EXTB exists only on RXv3` | `an RXv2 or RXv3 core with an FPU (both have EXTB)` |
| `docs/writeup/02-main-platform.md` | `an RXv3 member of that group: **RX66N / RX72N / RX72M**` | `most likely **RX65N / RX651**, 144/145-pin (vector slots 17 and 46–48 are empty, and the missing-pin masks match)`; also drop the RX671 remark that follows in the same cell |
| `docs/writeup/02-main-platform.md` | `IRQ14, falling edge: supply sense \| **C** (code), **I** (pin)` | `IRQ14 on PC0, falling edge: supply sense \| **C** (code, pin), **I** (board net)` |
| `docs/writeup/02-main-platform.md` | `wake on the power key (P33 via DIRQ3)` | `wake on a rising edge of P33 (RXD6, the line from SUB) via DIRQ3` |
| `docs/writeup/04-settings-storage.md` | `normal power-off (power key, APO timer, supply too high, SUB heartbeat lost)` | `normal power-off (power key, APO timer, supply too high, SUB link lost, no memory channel found)` |
| `docs/writeup/04-settings-storage.md` | `#5 (the IRQ14 pin), #6 (the power-off triggers` … `at MAIN fff8f9ab and MAIN fffa4251), ` | remove |
| `docs/writeup/00-overview.md` | `RXv3 with FPU; RX72N/RX66N/RX72M class (**I**)` | `RXv2 with FPU; RX65N/RX651 class (**I**)` |
| `docs/notes/README.md` | (add beside the `open_OA.md` row) | `\| [`open_OE.md`](open_OE.md) \| MAIN IRQ14 source, MAIN part number, power-off callers, tick rates \|` |
| `AGENTS.md` | `(RXv3 with FPU, RX72N/RX66N-class, **I**)` | `(RXv2 with FPU, RX65N/RX651-class, **I**)` |

The Ghidra language `RX:BE:32:RXv3` can stay for now. No instruction in the current disassembly depends on RXv3.

### Annotations

`file | address | column | old | new`

- `main_rA.tsv | fff8f9ab | confidence | I | C`
- `main_rA.tsv | fff8f9ab | comment | full wrap with no match -> mode VFO and pwr_off_sequence(?) | full wrap with no match: 1 in free-channel mode, else fail-safe mode VFO + dirty + pwr_off_sequence`
- `main_rA.tsv | fff8f894 | comment | returns found flag | returns 1 when NO channel matches, 0 when at least one does`
- `main_rD.tsv | fffa4251 | comment | falls back to VFO when none | upward scan with no match in 2000 tries: mode VFO + dirty + pwr_off_sequence; the downward scan loop has no limit`
- `main_settings.tsv | fff9073a | comment | probably drops the power-hold line | PC0 is the supply-sense/IRQ14 pin, driven low then released (discharge, I); PC1 is also driven by audio_speaker_mute`
- `main_core.tsv | fff906cd | comment | Waits for power key (P33 = PIDR3.3, IRQ3 pin) release | Waits for P33 (RXD6 line from SUB, IRQ3-DS wake pin) to go low`
- `main_vMA.tsv | 39afe | comment | (append) | ; 400 x 12.5 ms = 5 s; P33 = RXD6, so 0 means the line from SUB has been low for 5 s`
- `main_vMA.tsv | 39afe | confidence | I | C`
- `main_rB.tsv | fff92168 | name | timers_tick_40hz | timers_tick_20hz`
- `main_rB.tsv | fff9216f | name | timers_countdown_40hz | timers_countdown_20hz`
- `main_rB.tsv | fff9295b | name | tick_8hz | tick_4hz`

The three renames also affect comments that cite the old names (search for `40hz` and `8hz`). They are optional; the rates should at least go into the comments. `functions.tsv` keeps its own copy of the names.

## New open items

- **Runaway downward scan** (`MAIN fffa4251`): an overwrite from the recall list on the other band can remove the last M-GRP channel (open_OL.md, question 23); confirm the hang on a radio. The firmware has no watchdog refresh.
- **`main_core.tsv` comments** say "RX65N-family register map (RXv3 part)" on every register row. If the RX65N reading is accepted, "(RXv3 part)" should go.
- **PC6 / IRQ13, P15 / IRQ5, P17 / IRQ7 and P55 / IRQ10** are now confirmed pins for the tone-decoder inputs; which receiver drives which pin was not traced here.
