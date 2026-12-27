# MAIN open items OH: band limits (Q4) and region codes (Q10)

Source: `work/bundle/main` (decomp.c, disasm.asm) and `FTM-150_MAIN_EXP_V0103.SFL.FFF80000.flash.bin`. New rows: `annotations/main/main_oOH.tsv`. C = shown by code or data, I = reasoned.

"Region nibble" = low 4 bits of the region byte, `g_state_block.region` (RAM `0x397F2`, EE `0xA0`).

## Item 1 (Q4): the R1 argument of `vfo_freq_out_of_range`

**Verdict: resolved, C.** The argument is a byte offset into both ROM tables. The TX check always uses the region's TX window (entries 0–31) and ignores region bit 4. The current prototype, which came from the GUI harvest, already keeps the argument, so the decompiler no longer shows `in_R1`.

**Evidence**

`vfo_freq_out_of_range` (MAIN fff88517) has two callers. The only two `BSR` references are MAIN fff884ac and MAIN fff8850a. No data word in the image holds the address of any of the three functions (4-byte search in both byte orders), so no pointer table reaches them.

| Function | R1 on entry | R2–R4 | Returns |
|---|---|---|---|
| `tx_freq_out_of_band` fff884ba | none: R1 is overwritten by `band_select_ofs` (fff96ae8) before any read | not read | R1 = 0/1, zero-extended byte (fff88512) |
| `vfo_freq_invalid_cur` fff88443 | none, same reason | not read | R1 = 0/1, zero-extended byte (fff884b5) |
| `vfo_freq_out_of_range` fff88517 | 32-bit byte offset: saved with `MOV.L` at fff88522/fff88524, added with `.L` at fff8852c and fff8856c | not read before being written | R1 = 0/1, zero-extended byte (fff88610) |
| `freq_bcd_cmp` fff86abd | pointer to the table entry (fff88550, fff88590) | R2 = pointer to the frequency (fff8854e, fff8858e); R3, R4 not read | R1 = 0 (a > b), 1 (equal), 2 (a < b) |

Index arithmetic, `ofs` in bytes, entry number = `ofs / 3`:

| Caller | Condition | `ofs` | Entries |
|---|---|---|---|
| `tx_freq_out_of_band` | VFO band 1 (VHF) | `(region & 0xF) * 3` (fff884d2–fff884f0) | 0–15 |
| `tx_freq_out_of_band` | VFO band 3 (UHF) | `(region & 0xF) * 3 + 0x30` (fff884f9) | 16–31 |
| `tx_freq_out_of_band` | any other VFO band | no call, returns 1 (fff88504) | – |
| `vfo_freq_invalid_cur` | VFO band 4 | no call, returns 1 (fff88460) | – |
| `vfo_freq_invalid_cur` | region bit 4 set (fff88465) | `vfo_band * 3 + 0x60` (fff8848e–fff884a8) | 32–35 |
| `vfo_freq_invalid_cur` | region bit 4 clear | `(region & 0xF) * 3`, `+ 0x30` if VFO band 3 (fff8846b–fff88486) | 0–31 |

The callers do the `* 3` in 8 bits and then widen the result. The largest values are 45, 93 and 105, so nothing overflows.

The callee compares the working frequency of the selected band with `(uchar *)g_band_upper_freq_lut + ofs` and `(uchar *)g_band_lower_freq_lut + ofs`. It returns 1 if upper < freq (result 2, fff88559) or lower > freq (result 0, fff88599), so **both edges are inside the window**. It also returns 1 if any BCD digit of the frequency is above 9 (fff885a1–fff88605).

What the TX check sees: `tx_start` (MAIN fff899a2) is the only caller of `tx_freq_out_of_band` (fff89a7b). Before the call it applies the repeater shift or the split TX frequency to the working record (`txrx_apply_rpt_offset`, fff89a38), so the check is made on the frequency that will be transmitted. A result of 1 goes to `tx_inhibit_reject` (fff89a81). In the split case the VFO band is recomputed from the TX frequency; in the shift case it is not.

So the open point in `main_rA.md` ("what this means for TX inhibit") is answered: region bit 4 widens the dial limits and the receive check to the RX band edges, and has no effect on the TX window.

**What is still unknown**

Nothing that blocks the item. Whether the original source declared the offset as `int`, `uint` or `size_t` cannot be told from the code. A 16-bit parameter is unlikely, because the callee stores the argument with `MOV.L`, while a `uchar` parameter elsewhere is stored with `MOV.B` (fff992a0).

**Proposed edits**

Prototypes. No callee change is needed for `vfo_freq_out_of_range`; only its confidence and comment change.

file | address | column | old | new
---|---|---|---|---
annotations/main/main_gui_harvest.tsv | fff88517 | confidence | `I` | `C`
annotations/main/main_gui_harvest.tsv | fff88517 | comment | `harvested from GUI 2026-11-15` | `harvested from GUI 2026-11-15; argument confirmed at both call sites (fff884ac, fff8850a), docs/notes/open_OH.md`
annotations/main/main_rA.tsv | fff88517 | confidence | `I` | `C`
annotations/main/main_rA.tsv | fff88517 | comment | `Compares freq with band limits (ROM fff82390/fff823ff via freq_bcd_cmp) and checks BCD digits <10; returns 1 if invalid` | `Arg = byte offset (entry * 3) into both band LUTs (ROM fff82390 upper / fff823ff lower). Returns 1 if the working freq is above upper, below lower (edges are inside) or has a BCD digit > 9`
annotations/main/main_rA.tsv | fff884ba | type | (empty) | `bool tx_freq_out_of_band(void)`
annotations/main/main_rA.tsv | fff884ba | confidence | `I` | `C`
annotations/main/main_rA.tsv | fff884ba | comment | `Band index 1 or 3 -> vfo_freq_out_of_range, else 1 (TX not allowed outside 144/430 bands); used by tx_start` | `VFO band 1 or 3 -> vfo_freq_out_of_range((region & 0xF)*3, +0x30 for band 3), i.e. the TX window of the region nibble; any other band returns 1. Region bit 4 not tested. Only caller: tx_start`
annotations/main/main_rA.tsv | fff88443 | type | (empty) | `bool vfo_freq_invalid_cur(void)`
annotations/main/main_rA.tsv | fff88443 | confidence | `I` | `C`
annotations/main/main_rA.tsv | fff88443 | comment | `Returns 1 if band index 0x30500==4 else vfo_freq_out_of_range` | `VFO band 4 returns 1; else vfo_freq_out_of_range with vfo_band*3+0x60 (RX band edges) if region bit 4 is set, or the region's TX window if it is clear`

`docs/open-questions.md`: remove section 4 and its row in the contents table, or replace the section body with: "Resolved 2026-12-27, **C**: the argument is a byte offset into both tables. The TX check uses `(region & 0xF)*3`, plus `0x30` for UHF. See `notes/open_OH.md`."

## Item 2 (Q10): region nibble, strap and destination code

**Verdict: resolved for the code and data (C); the market names behind the labels stay I.**

- Bit 0 does predict the window type for all 16 values: even = wide, odd = narrow (**C**, ROM data).
- "Bits 1–3 = region" is **wrong**. The two variants of one region are `(1,2) (3,4) (5,6) (7,8) (9,10) (11,12) (13,14)`, not `(0,1) (2,3) …`. 0 and 15 stand alone (**C**).
- No reader found tests bit 0 alone or isolates bits 1–3. The nibble is always used whole, as an index or in range compares (**C**).
- There is one hardware strap, not a 3-bit region jumper. It selects between the two members of a pair (**C**).

**Evidence: the chain from strap to region byte**

1. `boot_read_dest_code` (MAIN fff99302) reads `0x8C042` (PORT2 PIDR), shifts it left 4, inverts it and keeps mask `0x20`. So `g_dest_strap_flags` (`0x397B6`) bit 5 = NOT P21: **strap set = P21 low**. `port_init` (MAIN fff90963) sets PORT2 PDR to `0xED`, so P21 is an input then.
2. It then reads EE `0x47D` into `g_dest_code` (`0x3942D`). `ee_access_dest_code` (MAIN fff978a9) moves bit 7 of the stored byte to `0x397B6` bit 4 (the strap as it was when the code was saved) and clears it in the code. `ee_write_dest_code` (MAIN fff97881) puts the current strap into bit 7.
3. `boot_check_state_magic` (MAIN fff99146), with magic `0xAA`, `0x3984B` bit 7 clear and code ≤ 15, computes the region from the code:
   - region byte differs from EE `0xA0` → soft reset only (fff9918d → fff991b4), **no** re-map;
   - region matches and bits 5 and 4 agree → keep;
   - region matches, bits differ and the ROM market code is not 2 → `dest_code_apply_strap`, write EE `0x47D`, soft reset (fff991ae–fff991b4).
   - Code > 15, or a magic other than `0x55`/`0xAA`, → factory reset.
4. `dest_code_apply_strap` (MAIN fff99258) uses ROM `fff808a4[code + 0x10 * strap]`. Without the strap, 1 and 2 → 1, 3 and 4 → 3, … 13 and 14 → 13. With it, 1 and 2 → 2, … 13 and 14 → 14. 0 and 15 never change.
5. `state_region_from_dest` (MAIN fff99284) stores `dest_code_to_region(code)` = ROM `fff808c4[code]` in the region byte during a soft reset or factory init. The low nibble of every entry equals the code, so **region nibble = destination code**. The high nibble is 3 for all codes except 11, whose byte is `0x0B`. Market code 1 (this EXP image, ROM `fff807fd`) rejects nibble 15 and market code 2 accepts only 15; a rejected code sets `0x397CC` bit 6 ("Region ERR").

`dest_code_default` (MAIN fff9922a) starts from code 3, or 4 with the strap, in market 1, and from 15 otherwise.

The region byte has one more writer: `pccmd_probe_at_boot` (MAIN fff90604) sets it to `0x30` in PC-probe mode. EE `0xA0` can also be written as part of a block (resume block, SD restore, cable clone, PC commands `0xF1`/`0xF4`); a mismatch with the code then triggers the soft reset in step 3 at the next boot.

**Evidence: the pairs**

| Source | Pairs it shows |
|---|---|
| ROM `fff808a4` (strap re-map) | (1,2) … (13,14); 0 and 15 fixed |
| ROM `fff80954` (`dest_key_next`, MAIN fff9e56e) | swaps 1↔2, 3↔4, … 13↔14; 0 and 15 = `FF` (no partner) |
| ROM `fff83c85` (PC command `0xFE`) | even codes and 15 need the strap; odd codes 1–13 do not |
| ROM `fff853a6` (labels) | A2/A3, B2/B3, C2/C3, A4/A4B3, TH/THB3, TW/TWB3, F2/F3; ALL (0) and FW (15) alone |
| ROM `fff82150`, `fff82260` (default VFO records by nibble) | the two records of every (2k−1, 2k) pair are byte-identical in both tables; under (2k, 2k+1) most pairs differ |
| Range compares in the readers | 1–2, 3–4, 5–6, 7–8, 9–12, 11–12, ≥ 13 (table below) |

**Evidence: table dimensions, units and contents**

Both tables are 37 entries × 3 bytes = 111 bytes: upper `fff82390`–`fff823fe`, lower `fff823ff`–`fff8246d`. Layout: 16 VHF windows, 16 UHF windows (`+0x30`), 5 RX bands (`+0x60`). An entry is BCD: byte 0 low nibble = 100 MHz, byte 1 = 10 and 1 MHz, byte 2 = 100 and 10 kHz, byte 0 high nibble = sub-10 kHz code (4 = 2.5 kHz, 8 = 5 kHz). The resolution without the code is 10 kHz. All 32 TX entries have code 0.

| Nibble | Label | Strap | VHF window (MHz) | UHF window (MHz) |
|---|---|---|---|---|
| 0 | ALL | needed | 137–174 | 400–480 |
| 1 | A2 | no | 144–148 | 430–450 |
| 2 | A3 | needed | 137–174 | 420–470 |
| 3 | B2 | no | 144–146 | 430–440 |
| 4 | B3 | needed | 137–174 | 400–480 |
| 5 | C2 | no | 144–146 | 430–440 |
| 6 | C3 | needed | 137–174 | 400–480 |
| 7 | A4 | no | 144–148 | 430–440 |
| 8 | A4B3 | needed | 137–174 | 400–480 |
| 9 | TH | no | 144–147 | 430–440 |
| 10 | THB3 | needed | 137–174 | 400–480 |
| 11 | TW | no | 144–146 | 430–440 |
| 12 | TWB3 | needed | 137–174 | 400–480 |
| 13 | F2 | no | 144–146 | 430–440 |
| 14 | F3 | needed | 137–174 | 400–480 |
| 15 | FW | needed (PC command only) | 144–146 | 430–440 |

The windows, labels and strap column are **C**. "Wide" and "amateur" as names for the two window types are descriptions of these numbers. Readings such as TH = Thailand, TW = Taiwan, A = Americas and F = Japanese domestic are **I**.

Entry 2 shows the pairing error best: its 420–470 MHz UHF window belongs with A2 (430–450), not with B2 (430–440).

**Evidence: readers of the region byte**

Search method: every instruction in `disasm.asm` with a resolved reference to `0x397F2` (32 functions), then a second pass over each function for any literal base plus displacement equal to `0x397F2` that carries no reference (none found), then every pointer formed into `0x397E0`–`0x397FF` (the EEPROM block transfer, and defaults copies that start at `0x397F3`). For the readers, each load of the byte was followed to its mask or bit test.

| Bits used | Functions |
|---|---|
| Nibble as an index | `tx_freq_out_of_band` fff884ba, `vfo_freq_invalid_cur` fff88443, `vfo_load_band_limits` fff88615, `mem_clear_all` fff98757 (`region << 4`, 8 bits), `vfo_load_defaults` fff989be, `home_load_defaults` fff98c6b |
| Nibble in compares | `vfo_auto_step_lookup` fff868a0 (≥13; 1–2; 11–12; rest), `ars_auto_shift_lookup` fff87c9e (144 MHz: 1–2, 3–8; 430 MHz: 1–2, 3–4 and 7–8, 5–6, 9–12 none, ≥13; 220 MHz: 1–3), `mode_auto_am_select` fff881a7 (1–2 or ≥11; ≥13), `band_validate_and_init` fff89106 (≥13), `settings_state_defaults` fff9889a (0; 1–2; ≥13; 7–8; 3–6), `menu_tot_change` fffb22eb and `menu_scan_resume_change` fffb3cd5 (1–2), `menu_sql_type_change` fffb34ce, `menu_tone_sql_freq_change` fffb3688 and `menu_chg_voice_memory` fffb457e (≥13) |
| Nibble ≤ 12 **and** bit 4 set | `wx_mode_toggle` fffa2c70, `menu_enter_category` fffb15b1, `softkey_edit_list` fffb1728, `menu_on_dial_alt` fffb1c49, `menu_mic_program_key_change` fffb2c0b, `menu_draw_item_list` fffb6d01, `menu_title_set_item_number` fffb8ef3 |
| Bit 4 | `vfo_freq_invalid_cur`, `vfo_load_band_limits`, `settings_state_defaults`, `vfo_load_defaults`, `home_load_defaults`, `mem_band_step` fffa2ed4, `vfo_band_step` fffa3176, `menu_tx_power_change` fffb1fbc, `menu_band_skip_change` fffb2806, `menu_disp_wx_alert` fffb8755, `menu_scr_band_skip` fffb92e3 |
| Whole byte | `boot_check_state_magic` fff99146 (equality), `ee_write_resume_block` fff981e3 (copy) |

One compare cuts across a pair, so the pairs are not a rule the code enforces: the 220 MHz ARS test accepts 1–3, which includes B2 but not B3 (fff87df1). The decompiler also seems to show `home_load_defaults` separating nibble 1 from 2, but that compare (fff98dca) is on the VFO band (`0x39816`), not the region. Bits 5–7 are never tested; the value 3 in the high nibble therefore matters only through bit 4 and the equality check.

Bit 4 in practice: it is clear only for code 11 (TW). That radio's dial limits, receive check and band list are restricted to its VHF and UHF TX windows. TWB3 (12) has it set.

**What is still unknown**

- The market names behind the labels, and what bit 5 of the region byte stands for.
- Why the 220 MHz ARS test includes nibble 3. It may be a slip in the source.
- Where the strap is on the board. The firmware only shows that it pulls P21 low. The same pin is later the FVS-2 serial output (`vu_st0_init` MAIN fffaf74a sets PORT2 PDR to `0xEF`).
- The reader search relies on resolved references plus a literal-base scan. A read through a pointer passed in from another function would be missed; none was seen.

**Proposed edits**

`docs/open-questions.md`: remove section 10 and its row in the contents table, or replace the section body with: "Resolved 2026-12-27, **C**: the region nibble equals the destination code (EE `0x47D`). Even codes have the wide TX windows, odd codes the narrow ones, but the two variants of one region are (1,2), (3,4) … (13,14), not (0,1), (2,3) …; no code splits the nibble into bits. One strap (P21 low) selects within the pair. The market names of the labels stay **I**. See `notes/open_OH.md`."

`docs/writeup/03-main-subsystems.md`, old text:

> Reading each pair as "wide TX / amateur TX" for one region jumper is an interpretation, **I**. Which entry the TX range check `vfo_freq_out_of_range` (MAIN fff88517) uses is not known, because its offset arrives in a register the decompiler loses. That is an open question.

New text:

> The nibble equals the destination code (EE `0x47D`). Even codes hold wide windows and odd codes narrow ones; the two variants of one region are codes (1,2), (3,4) … (13,14), and a strap on P21 selects between them. **C** The TX check `tx_freq_out_of_band` (MAIN fff884ba) always uses these entries, `(region & 0xF) * 3` bytes in, plus `0x30` for UHF. Region bit 4 only switches the dial limits and the receive check to the RX bands above. **C** ([../notes/open_OH.md](../notes/open_OH.md))

`docs/writeup/03-main-subsystems.md`, "Open questions" line: remove "#4 (`vfo_freq_out_of_range`), " and "#10 (the region nibble), ".

`docs/writeup/04-settings-storage.md`, old text:

> check the destination code against the region byte; re-map and soft-reset on a mismatch

New text:

> check the destination code against the region byte: soft-reset on a mismatch; if they match but the strap has changed, re-map the code and soft-reset

`docs/notes/settings_writeback.md`, old text:

> check dest code (fff99298) vs g_region; mismatch → re-map (fff99258) + EEwrite 0x47D (fff97881), soft reset

New text:

> check dest code (fff99298) vs g_region; mismatch → soft reset; match but strap changed (0x397B6 bit 5 ≠ bit 4) → re-map (fff99258) + EEwrite 0x47D (fff97881), soft reset; code > 15 → full init

`docs/notes/main_rB.md`, old text:

> runs when the magic is not 0xAA/0x55 or the dest code does not match the region.

New text:

> runs when the magic is not 0xAA/0x55 or the dest code is above 15. A dest code that does not match the region only causes a soft reset.

`docs/notes/main_rA.md`, reader table, `vfo_freq_out_of_range` row. Old text:

> | `in_R1` (the decompiler loses this register argument) | TX/range check straight against the ROM tables. Offset not yet traced. **I** |

New text:

> | byte offset in R1: `(region & 0xF)·3`, + 0x30 for UHF, from `tx_freq_out_of_band`; from `vfo_freq_invalid_cur` (fff88443) the same when region bit 4 = 0, or `vfo_band·3 + 0x60` when it is 1 | Range check straight against the ROM tables, edges included. **C** (`open_OH.md`) |

`docs/notes/main_rA.md`, old text:

> What this means for TX inhibit depends on the `vfo_freq_out_of_range` offset. **I**

New text:

> Bit 4 does not affect TX inhibit: `tx_freq_out_of_band` always uses the TX windows. **C** (`open_OH.md`)

`docs/notes/main_rA.md`, "Entries [0]–[31]": replace everything from "The firmware indexes by the region low nibble (0–15)." to the end of the region-slot table with:

> The firmware indexes by the region low nibble (0–15), which equals the destination code. VHF uses entry [n] and UHF uses [16+n]. Even codes hold wide windows and odd codes narrow ones, but the two variants of one region are (1,2), (3,4) … (13,14); 0 (ALL) and 15 (FW) stand alone. The earlier reading, "region jumper 0–7 owns entries [2r, 2r+1]", was wrong. **C** The table by code and the evidence are in `open_OH.md`, item 2.

file | address | column | old | new
---|---|---|---|---
annotations/main/main_rB.tsv | fff99146 | comment | `Boot: magic 0x55 -> boot_soft_reset; 0xAA with dest code < 0x10 matching region -> keep (or re-apply strap); otherwise boot_factory_reset` | `Boot: magic 0x55 -> boot_soft_reset; 0xAA: keep if 0x3984B.7; dest code > 15 -> boot_factory_reset; region mismatch -> boot_soft_reset; match but strap changed (0x397B6 bit 5 != bit 4, market != 2) -> re-map code, write EE 0x47D, boot_soft_reset; other magic -> boot_factory_reset`
annotations/main/main_settings.tsv | fff99302 | comment | `Latches strap from port 0x8C042 into 0x397B6.5 and reads EE 0x47D -> 0x3942D (fff9786c)` | `Latches the strap, P21 (PORT2 PIDR 0x8C042 bit 1), inverted into 0x397B6.5 (1 = pin low) and reads EE 0x47D -> 0x3942D (fff9786c)`

## New open items

- `pccmd_probe_at_boot` (MAIN fff90555) also forces the region byte to `0x30` when `0x3984B` bit 7 is already set, and `boot_check_state_magic` skips the region check in that state. The reset to defaults clears it (open_OL.md, question 25).

## Counts

New rows: 4 (`comment` rows). Proposed edits to existing rows: 12 cells in 6 rows. Proposed document edits: 10 in 6 files.
