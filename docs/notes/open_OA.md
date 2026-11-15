# Open items, work list OA (MAIN)

*Source: MAIN open items after the variable pass (work list OA). Dated 2026-11-15. Cleaned copy of the workspace findings file.*

Brief: `agents/open-items-brief.md`. Sources: `work/bundle/main` (decomp/disasm/globals), the BE ROM image. New rows are in
`annotations/main/main_oOA.tsv` (5 rows, all `C`); `tools/names_check.py` gives 0 errors and 0 warnings. Spec lines below go into
`annotations/main/main_merge.spec`. I checked every retype range against all `annotations/*/*.tsv` and the existing spec retypes.

---

## 1. fff85cdc is not a menu table (MC): **confirmed**

**Evidence.** No code loads 0xfff85cdc (no `fff85cdc` in disasm/decomp). The only table base in that area is
`sched_set_link_state` fffabf9b:

```
fffabfb3  MOV.L #0xfff85cc8,R1      ; base
fffabfb9  ADD [SP].L,R1             ; + st<<2
fffabfc0  MOV.L [R1],[R14]          ; g_link_handler (0x300e4) = tbl[st]
```

The ROM dwords at fff85cc8 are `[0-2] link_st_reset, [3] link_st3_follow_sub, [4] link_st4_wait_card,
[5] link_st5_idle (= fff85cdc), [6,7] link_st6_7_nop, [8,9] link_st_nop, [10] link_st10_after_write,
[11] link_st11_after_read, [12-16] link_st_nop`, and `g_pccmd_handler_tbl` starts at fff85d0c. The code sets states
0, 4, 5, 7, 10 and 11, plus state 0-3 copied from the SUB SD state in link_sm_poll / link_st3_follow_sub. So the
table has 17 slots (68 bytes): 12 used and 5 filled with `link_st_nop`.

The 64 "entries" at fff85cdc..fff85ddb are really five other tables placed one after another:
[0-11] link states 5-16, [12-42] PC-command handlers (fff85d0c, 31), [43-52] voice-unit task states
(`g_task_sub_tbl` fff85d88, 10), [53-58] voice-unit command handlers (`g_vu_cmd_handler_tbl` fff85db0, 6),
[59-63] BT/main task states (`g_task_main_tbl` fff85dc8, 5). Then `g_menu_change_handler_tbl` starts at fff85ddc.
main_rE.md also has the split wrong ("0-42 link, 43-63 VU/BT"), so I fix that too.

**Doc edits**

- `settings_menu_map.md` (in the ftm150-backup repo)
  - old: ``| `0xFFF85CDC` + 4·k | Per-item handler (not traced) |``
  - new: ``| (`0xFFF85CDC` is **not** a menu table: it is entry 5 of the link-state handler table `0xFFF85CC8`, followed by the PC-command, voice-unit and BT task tables; no code uses this address) | |``
  - The "six parallel ROM tables" sentence stays correct once this row is removed: two name tables plus 0xFFF85DDC,
    0xFFF85EDC, 0xFFF85FDC (8-byte entries, so 0xFFF860DC is not a separate table) and 0xFFF861DC.
- `main_rF.md`
  - old: `The menu item tables (all 64 entries, indexed by `g_menu_item`): 0xFFF85CDC (not in range), 0xFFF85DDC change`
  - new: `The menu item tables (all 64 entries, indexed by `g_menu_item`): 0xFFF85DDC change`
- `main_rE.md`
  - old: `The "per-item handler" table 0xFFF85CDC in settings_menu_map.md is **not a real menu table**. Entries 0–42 are the link-state table`
  - new: `The "per-item handler" table 0xFFF85CDC in settings_menu_map.md is **not a real menu table**. Entries 0–11 are link states 5–16 of the link-state table`
  - old: `(fff85cc8 + 0x14…) and entries 43–63 are the voice-unit (fff85d88) and Bluetooth (fff85dc8) task tables, which are stored next to it. **C**`
  - new: `(fff85cc8 + 0x14…), 12–42 the PC-command handlers (fff85d0c), 43–52 the voice-unit task states (fff85d88), 53–58 the voice-unit command handlers (fff85db0) and 59–63 the Bluetooth/main task states (fff85dc8). **C**`

**New row** (`main_oOA.tsv`): `fff85cc8 g_link_state_handler_tbl pointer[17]`.

**Spec lines**
```
relabel fff85cc8 ptr_table_FFF85CC8 g_link_state_handler_tbl
retype  fff85cc8 pointer[17] 68
```
(fff85cc8..fff85d0b contains no other named item; fff85d0c is `g_pccmd_handler_tbl`.)

---

## 2. VM RX MUTE polarity (MC): **confirmed**. The stored bit is "RX MUTE OFF"

**Evidence.**
- Display, `menu_scr_voice_memory` fffba12a, row 4: `local_7 = 0x78; if ((vm_beep >> 2 & 1) == 1) local_7 = 0x84;`
  and the cell is copied from `g_menu_scr_vm_val_lbl` fff852dd + local_7. ROM fff852dd+0x78 = `64 64 64 64 18 17 64…`
  = "    ON", and +0x84 = `64 64 64 64 18 0F 0F…` = "    OFF". So bit clear shows **ON**, bit set shows **OFF**.
- Change handler, `menu_chg_voice_memory` fffb457e, sub 4: toggles bit 2 and calls `snd_beep_02()` (the
  factory-default beep) when the **new** bit is clear. So the default is bit 2 = 0 = ON.
- Behaviour: `audio_eval_rx_gates` fff95301 clears the band audio gates and, when the voice-unit task is in state 2..3
  (`g_audio_gates` bit 0), returns early **only if bit 2 is clear**. `audio_rx_gate_out` fff957a3 likewise skips
  driving PORT9.3/PORTD.0 when `(g_audio_gates & 1) && !(vm_beep & 4)`. So bit 2 = 0 mutes the receiver while the voice
  unit is speaking or playing (RX MUTE ON), and bit 2 = 1 leaves RX audio on (RX MUTE OFF). The state 2..3 meaning is I.

**Stored polarity: `vm_beep` (EE 0xEB) bit 2 = 1 means RX MUTE OFF; 0 means RX MUTE ON, the default.**

**Spec edit** (`annotations/main/main_types.spec:201`, comment only; I keep the member name so the decomp output does not churn.
The integrator may rename it `VMB_VM_RX_MUTE_OFF` if it wants.)
- old: `  VMB_VM_RX_MUTE          0x04 C  VOICE MEMORY > RX MUTE (fffb457e)`
- new: `  VMB_VM_RX_MUTE          0x04 C  VOICE MEMORY > RX MUTE, INVERTED: set = RX MUTE OFF, clear = ON (default; RX audio muted while the voice unit plays) (fffb457e, menu_scr_voice_memory, audio_eval_rx_gates)`

**Doc edits**
- `settings_menu_map.md`
  - old: ``| `0xEB` | bit 2 | VOICE MEMORY (50) › RX MUTE | 0/1 | 0 | `fffb457e` | 0 |``
  - new: ``| `0xEB` | bit 2 | VOICE MEMORY (50) › RX MUTE, **inverted**: shown "ON" when the bit is clear (`fffba12a`); ON mutes RX audio while the voice unit plays (`fff95301`) | 0 = ON, 1 = OFF | 0 (ON) | `fffb457e` | 0 (ON) |``
- `main_types.md`
  - old: `| EB | 3983D | `g_vm_beep_flags` | `vm_beep_flags_t` | 2 VM RX MUTE, 3 BEEP on, 6 VM language (C); 1/5 ? |`
  - new: `| EB | 3983D | `g_vm_beep_flags` | `vm_beep_flags_t` | 2 VM RX MUTE (inverted: 1 = OFF), 3 BEEP on, 6 VM language (C); 1/5 ? |`

---

## 3. Sub-kHz digit table base (MB): **confirmed**. The base is fff81b3b, byte[64]

**Evidence.** Each user loads the base fff81b3b and indexes it by `code*4` (`AND #0x3c` of the high-nibble code), then
reads +0, +1 and +2. medit_begin_rx_freq fffa0db1..fffa0ddf:
```
MOV.L #0xfff81b3b,R15 ; MOVU.B [R15,R14],R14       ; +0
MOV.L #0xfff81b3b,R14 ; ADD [R15].L,R14 ; MOV.B 0x1[R14],[R6]   ; +1 (fff81b3c)
MOV.L #0xfff81b3b,R14 ; ADD [R15].L,R14 ; MOV.B 0x2[R14],[R6]   ; +2 (fff81b3d)
```
The same pattern appears at fffa0ea9 (tx), fffa80ae, fffa8b54, fffa8df2 (disp_build_edit_screen), fffab6fb
(disp_freq_digits) and fffaf6b4 (vg_add_frequency). ROM fff81b3b, 16 x [d0 d1 d2 00]:
`00 64 64 | 00 08 03 | 01 02 05 | 01 06 06 | 02 05 00 | 03 03 03 | 03 07 05 | 04 01 06 | 05 64 64 | 05 08 03 |
06 02 05 | 06 06 06 | 07 05 00 | 08 03 03 | 08 07 05 | 09 01 06` = "0", 083, 125, 166, 250, 333, 375, 416, "5", 583, 625,
666, 750, 833, 875, 916. It ends at fff81b7a; `g_disp_wx_freq_text_tbl` starts at fff81b7b. `g_disp_band_label_tbl`
(fff81b27, byte[20]) ends at fff81b3a, so there is no overlap. Inside fff81b3b..fff81b7a the only named item is the
misplaced label itself. The work-list rows DAT_fff81b3b and DAT_fff81b3d become part of the array.

**Names-table edit** `annotations/main/main_vMB.tsv:70`
- address: `fff81b3c` → `fff81b3b`
- type: (empty) → `byte[64]`
- comment: old `Sub-10 kHz digit glyphs: table of 16 x 4 bytes at fff81b3b indexed code*4 (+0 read via fff81b27+0x14, this = +1, +2): 0 "0", …`
  → new `Sub-10 kHz digit glyphs, 16 x 4 bytes [d0 d1 d2 00] indexed code*4 (base fff81b3b, +0/+1/+2 read): 0 "0", 1 "083", 2 "125", 3 "166", 4 "250", 5 "333", 6 "375", 7 "416", 8 "5", 9 "583", A "625", B "666", C "750", D "833", E "875", F "916" (disp_freq_digits, disp_build_edit_screen, medit_begin_rx/tx_freq, vg_add_frequency)`

**Spec lines**
```
delabel fff81b3c g_disp_subkhz_digits
retype  fff81b3b byte[64] 64
```

---

## 4. Band-A display table fff85bb8 (MC): **confirmed**. It is pointer[3]; the band-B twin is fff85bc4

**Evidence.** disp_build_frame_a fffa9fb7:
```
fffaa332  MOV.L #0xfff85bb8,R14
fffaa338  MOVU.B 0x7[SP],R6        ; mode index
fffaa33a  MOV.L [R6,R14],R6        ; tbl[idx] (scaled x4)
fffaa341  JSR R6
```
The index is `band_a.mode` (0x39812), or 1 (memory) when 0x3984d bit 1 is set, or 0x39749 when that override path
is taken. ROM: fff85bb8 = fffaa727 `disp_band_a_vfo`, fff85bbc = fffaa416 `disp_band_a_memory`, fff85bc0 = fffaa3da
`disp_band_a_home`. fff85bc4 already starts `g_disp_band_b_mode_tbl` (disp_band_b_area fffaa9c3, same pattern:
disp_band_b_vfo / _memory / _home_thunk). So the length is 3 and the band-B table is the existing fff85bc4 pointer[3].
The author's GUI label `ptr_table_FFF85BB8` is not contradicted by the code; only the generic name is replaced.
fff85bbc (work-list `PTR_disp_band_a_memory_fff85bbc`) is entry 1 and gets no name of its own.

Minor fix: the rD comment says `fff85bb8[band*3+mode]`, but this dispatch covers band A only. Band B uses fff85bc4.

**New row** (`main_oOA.tsv`): `fff85bb8 g_disp_band_a_mode_tbl pointer[3]`.

**Names-table edit** `annotations/main/main_rD.tsv:150` (fffa9fb7 disp_build_frame_a), comment:
- old: `… per-band areas via ROM table fff85bb8[band*3+mode], S-meter symbol, lock/mute bits`
- new: `… band A area via g_disp_band_a_mode_tbl fff85bb8[mode] (band B: disp_band_b_area, fff85bc4), S-meter symbol, lock/mute bits`

**Spec lines**
```
relabel fff85bb8 ptr_table_FFF85BB8 g_disp_band_a_mode_tbl
retype  fff85bb8 pointer[3] 12
```
(fff85bb8..fff85bc3 contains no named item. The existing `retype fff85bc4 pointer[3] 12` stays.)

---

## 5. g_entry_buf spans 0x54 bytes (MA): **confirmed**. Retype it to byte[84]

**Evidence.**
- `ui_entry_buf_clear` fffa5f71: `local_2 = 0x53; do { g_entry_buf[local_2] = 0xca; } while (--local_2 != 0xff);`
  fills 0x386ED..0x38740 (84 bytes).
- `ui_entry_buf_zero` fffa5f9d clears words from +0x54 down to +0, which is 0x386ED..0x38742. It covers
  `g_entry_name_layout` (0x38741, word, main_vMA.tsv:46) as well. That word is a separate variable (medit_commit_name /
  medit_name_begin), so the buffer ends at 0x38740.
- Neighbours: the nearest named items are `g_menu_fvs_aux1` 0x386E2 (below) and `g_entry_name_layout` 0x38741
  (above). Nothing named lies inside 0x386ED..0x38740. The globals there (386ee..386f6, 386fc, 3870b, 3873f, 38740)
  are all element accesses. 0x3873F and 0x38740 are written only by the two clear loops: they are the first stores of
  each loop, at constant addresses.
- 0x386EB (work list) is an alias artefact, `g_entry_buf - 2`. medit_backspace (`*(u16*)(0x386eb + 2*len)` with
  len ≥ 1), medit_name_trim (index ≥ 2) and dtmf_edit_backspace (`0x386eb + i + 1`, i ≥ 1) all land at or above 0x386ED.
  Do not name it. 0x386EC (dent_commit_mem_ch, not on my list) is likely the same kind of alias.

**Names-table edit** `annotations/main/main_rC.tsv:157` (386ed g_entry_buf)
- type: `byte[32]` → `byte[84]`
- comment: old `Direct-entry / memory-edit buffer: digits (0xCA = blank) or 2-byte name chars; shown on LCD`
  → new `Direct-entry / memory-edit buffer, 0x54 bytes (ui_entry_buf_clear fills 0..0x53 with 0xCA): digits (0xCA = blank) or 2-byte name chars; shown on LCD. g_entry_name_layout follows at +0x54`

**Spec line**
```
retype  000386ed byte[84] 84
```

---

## 6. Spur-code bit 3 is never produced (MC): **confirmed**

**Evidence.**
- `pll_lookup_spur_flags` fff89d46 returns either 0 (a 100 MHz digit other than 1/2/4, or no TX 2xx table) or the low
  byte of a table dword. I walked all eight tables to the end marker (bit 7). These are every flag byte that occurs:

  | table | entries | flag bytes |
  |---|---|---|
  | TX 1xx fff832ef | 39 | 00 x19, 41 x19, C0 |
  | TX 4xx fff8338b | 197 | 00 x98, 41 x56, 42 x18, 43 x13, 44 x2, 45 x9, C0 |
  | RX 1xx fff8369f / 2xx fff836eb / 4xx fff836f7 | 19 / 3 / 115 | 00, 41, C0 |
  | alt 1xx fff838c3 / 2xx fff8394f / 4xx fff8395b | 35 / 3 / 79 | 00, 41, C0 |

  No byte has bit 3 (0x08) set. `pll_lookup_spur_flags_alt` returns only `(dword & 1) != 0` (bool).
- `pll_tune_current_band` fff8a25b clears bits 5/4/3 (`BCLR #5/#4/#3, 0x963a[R6]` = 0x397c4), then
  `fff8a2e9 BTST #0x3,0xb[SP]` / `fff8a2ed BSET #0x3,0x963a[R6]`. That BSET is the **only** place in MAIN that sets
  `g_pll_spur_flags` bit 3 (I checked every `397c4` reference). So the bit-3 branches in `pll_calc_vco_regs`
  (`g_pll_vco_r6/r5_spur08_tbl` fff85502/fff8551c) and in pll_tune_current_band (`g_pll_ref_spur08_tbl` fff85a6c) are
  dead.
- A second dead path not noted before: `tx_set_power_level` fff8dd2f (call at fff8debc) also tests the lookup result's
  bit 3 (`local_7 * 0xcd >> 8`, power x0.80). That never happens either.

**Doc edit** `main_vMC.md`
- old: `  (fff85502/1c) and reference table fff85a6c are never selected. fff85a6c holds only 13 valid dwords before other`
- new: `  (fff85502/1c), reference table fff85a6c and the bit-3 power scaling in tx_set_power_level (x0xCD/256) are never selected (open_OA.md §6: all 8 tables walked; the BSET #3 at fff8a2ed is the only setter of g_pll_spur_flags bit 3). fff85a6c holds only 13 valid dwords before other`

**Names-table edit** `annotations/main/main_rA.tsv:244` (397c4 g_pll_spur_flags), comment and confidence:
- old: `bits 3-5 spur-table select (pll_lookup_spur_flags), bit7/6 busy latch A/B` (I)
- new: `bit5/4/3 = spur code bit1/2/3 from pll_lookup_spur_flags (set in pll_tune_current_band, select the spur20/10/08 R5/R6 and ref tables; bit3 is never set because no spur table entry has code bit3), bit7/6 busy latch A/B, bits 0-2 set elsewhere` (C)

---

## 7. Remaining MAIN variables (the OA work list, 14 rows)

| Row | Result |
|---|---|
| fff81b3b, fff81b3d | Item 3: base and interior of the sub-kHz digit table (row moved from fff81b3c) |
| fff85bbc | Item 4: entry 1 of `g_disp_band_a_mode_tbl` |
| 386eb | Item 5: `g_entry_buf - 2` alias artefact, not named |
| 3873f, 38740 | Item 5: interior of `g_entry_buf` byte[84] |
| fff830ef | **new** `g_menu_item_short_name_tbl` char[512]: 64 x 8-byte ASCII short names (KEYPAD … SETUP), menu_draw_item_list `[item<<3]`, 7 chars. It ends exactly at fff832ef (`g_pll_spur_tx_1xx_tbl`) and starts right after `g_menu_item_name_tbl` (fff82c2f + 1216). |
| fff851de | **new** `g_menu_scr_sd_info_lbl` byte[36]: "Used space" / "Free space" / "Capacity" (menu_scr_sd_information) |
| 38bef | **new**, named at its record base 38bed: `g_scope_save_rec_b` vfo_record_t. 38bef is its rx_freq (+2); the band A twin `g_scope_save_rec_a` is 38bdd (16 bytes, ends 38bec). |
| fff84fdf | **Base fix, not a new name.** It is the real base of the BAND SKIP rows. menu_scr_band_skip fffb933e does `MOV.L #0xfff84fdf,R1; ADD off,R1; MOV.B 0x1[R1],…` with off = 0/0x0D/0x1A/0x34. ROM fff84fdf = 5 x 13 bytes [attr][12 chars]: `00`AIR, `00`VHF, `00`UHF, `00`OTHER, `40`(blank). That is 65 bytes, ending exactly at fff85020 (`g_menu_scr_band_skip_val_lbl`). MC's label sits at fff84fe0 with byte[64], one byte too high (the same mistake as item 3). |
| 00000400 | False reference: the immediate `#0x400` (fff96428 `MOV.W #0x400,0x6[R14]`, fff97f09 `MOV.W #0x400,…`). |
| 00089160 | False reference: only used as a base register in clk_init_module_a16 (`MOV.L #0x89160,R1; MOV.B #3,0x3[R1]` → S12AD1_ADSAMPR 0x89163, `0xe[R1]` → S12AD1_ADSAM 0x8916E). 0x89160 itself is never accessed. |
| 00030193 | False reference: fff98afa `MOV.B …,[R1]` with R1 = record pointer − 7 (vfo_load_defaults, byte +9 of the record just written). Ghidra's constant guess. |
| 0003fffc | False reference: loop end bound in ram_clear_globals (`while (p < 0x3fffc)`). |

**Names-table edit** for fff84fdf, `annotations/main/main_vMC.tsv:64` (g_menu_scr_band_skip_lbl)
- address: `fff84fe0` → `fff84fdf`
- type: `byte[64]` → `byte[65]`
- comment: old `BAND SKIP rows, 13-byte stride (12 chars + next row attr): AIR, VHF, UHF, OTHER, blank; …`
  → new `BAND SKIP rows, 5 x 13 bytes [attr][12 chars] at base fff84fdf (menu_scr_band_skip reads base+row*13+1..12): AIR, VHF, UHF, OTHER, blank (attr 0x40); without region bit4 only VHF (+0x0D) / UHF (+0x1A) (menu_scr_band_skip)`

**Spec edits** for `annotations/main/main_merge.spec`
- old line 28: `retype  fff84fe0 byte[64] 64` → new: `retype  fff84fdf byte[65] 65`
- add:
```
delabel fff84fe0 g_menu_scr_band_skip_lbl
retype  fff830ef char[512] 512
retype  fff851de byte[36] 36
retype  00038bed vfo_record_t 16
```
Ranges checked: fff84fdf..fff8501f lies between `g_menu_scr_pmg_val_lbl` (ends fff84fd5) and fff85020.
fff830ef..fff832ee lies between fff82c2f+1216 and fff832ef. fff851de..fff85201 lies between
`g_menu_scr_backup_list_title` (ends fff851dd) and fff85202. 38bed..38bfc contains no named item. Auto string data at
fff830ef… (if Ghidra made "KEYPAD " strings) is cleared by the retype.

---

## Counts
- New rows: 5 (`annotations/main/main_oOA.tsv`).
- Names-table edits to existing rows: 6 (main_vMB.tsv:70, main_rC.tsv:157, main_vMC.tsv:64, main_rD.tsv:150,
  main_rA.tsv:244, plus the spec comment main_types.spec:201).
- Doc edits: 7 (settings_menu_map.md x2, main_rF.md, main_rE.md x2, main_types.md, main_vMC.md).
- Spec lines: 2 relabel, 2 delabel, 8 retype (one of them replaces line 28).
- Work-list rows: 14 handled. 3 got new names (one at its record base), 6 are covered by items 3–5 and the
  fff84fdf base move, 1 is an alias artefact, and 4 are false references.
