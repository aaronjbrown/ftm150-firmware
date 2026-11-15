# Open items, work list OB (program `sub`), 2026-11-15

*Source: SUB open items after the variable pass (work list OB). Dated 2026-11-15. Cleaned copy of the workspace findings file.*

Sources: `work/bundle/sub` and `work/bundle/main` (decomp, disasm, globals), SUB flash `FFE00000` (LE) and MAIN ROM `FFF80000` (BE).
Glyph bytes were decoded with `{u16 w; u16 h; u32 pix; u32 0}` descriptors and 1 byte per pixel.
New rows are in `annotations/sub/sub_oOB.tsv` (64 rows, 64 C). `tools/names_check.py` reports 34 files, 0 errors, 0 warnings.

---------------------------------------------------------------------------------------------------------------------
## Item 1 (SD): glyph arrays that start 1–2 descriptors early. **Confirmed** (all five)

### Evidence
Each "real start" is a valid descriptor (`dword 0` at +8, pixel pointer in the bitmap area FFE00258..FFE2F0xx). Each one
is the same size as the glyphs that follow, and the item before it ends exactly there. No code or ROM pointer references
the extra descriptors. I searched the whole flash for the LE dword and the disasm for `ref`, and both return 0 hits for
FFE37488, FFE379C8, FFE3C22C and FFE3C2B0.

| Real start | Descriptor bytes | Glyph | What ends there / starts after | References |
|---|---|---|---|---|
| FFE37488 | 24x28, pix FFE00258 | plain (unslashed) `0` | FFE37468 (unreferenced 8-pointer path table) ends at FFE37488. The `0`..`9` digits follow at FFE37494; .data ptr table FFE3E158 (RAM 0x5A454) points to FFE37494.. | none |
| FFE379C8 | 4x7, pix FFE0E808 | bold `C` | g_font_18x28_glyphs[101] = FFE3750C + 0x4BC = FFE379C8 | none. The other button letters are referenced one by one (`MOV.L #0xffe379d4,R3` at ffe8058a/ffe805b6/ffe80657, plus ffe37ac4, ffe37a34, …); nothing indexes from the base |
| FFE37C5C | 13x11, pix FFE0F019, boxed `.` | key cap | g_glyph_btn_lbl7 ends at FFE37C5C (FFE37C50 = 6x7 blank) | **referenced**: LE dword at FFE39D88/39F68/3AC88/3AE68/3BB88/3BD68 (sd_key_t tables) |
| FFE37C68 | 13x11, pix FFE0F0A8, boxed `$` | key cap | | **referenced**: FFE39D70/39F50/3AC70/3AE50/3BB70/3BD50 |
| FFE3C22C | 12x17, pix FFE1D56E | plain `0` | g_kbd_lay10_p4b_keys FFE3C04C + 0x1E0 = FFE3C22C (descriptors before it are `w=0xFFFF` empty keys) | none. The ptr tables 0x5A404.. point to FFE3C238 |
| FFE3C2B0 | 12x23, pix FFE1DE32 | plain `0` | FFE3C238 + 10*12 | none. The ptr tables 0x5A42C.. point to FFE3C2BC |

All four digit sets in ROM use the same 11-entry pattern `[plain 0, slashed 0..9]`: 24x28 at FFE37488, 12x17 at FFE3C22C,
12x23 at FFE3C2B0, and the unreferenced 12x32 set at FFE3C334..FFE3C3B8, which ends at g_font_6x7_glyphs. The 12x32 set is now a new row.
After the move, the RAM digit-pointer tables point at element **[1]** of each extended digit array (digit d = `[d+1]`). The
comments say so.

No named item lies in any of the gaps (checked against every `annotations/*/*.tsv` and `functions.tsv`). The array ends do not
change, so the next tables (g_font_18x28_glyphs, g_glyph_keycap… → g_glyph_sql_tn FFE3879C, g_font_6x7_glyphs) are not touched.
The bogus function `nonfunc_glyph_desc_ffe3c284` lies inside the new FFE3C22C range. The `unfunc` lines at the top of
`annotations/sub/sub_merge.spec` already remove it, so apply the retypes below after them.

### Names-table edits (`annotations/sub/sub_vSD.tsv`)
| file:line | column | old | new |
|---|---|---|---|
| sub_vSD.tsv:17 | address | `ffe37494` | `ffe37488` |
| sub_vSD.tsv:17 | type | `sd_glyph_t[10]` | `sd_glyph_t[11]` |
| sub_vSD.tsv:17 | comment | `24x28 big digits '0'..'9' (slashed zero); RAM ptr table 0x5A454 (ROM image FFE3E158). The unlisted entry FFE37488 just before is a plain 'O'` | `24x28 big digits: [0] plain '0' (unreferenced), [1..10] slashed '0'..'9'; RAM ptr table 0x5A454 (ROM image FFE3E158) points to [1]..[10] (FFE37494..)` |
| sub_vSD.tsv:19 | address | `ffe379d4` | `ffe379c8` |
| sub_vSD.tsv:19 | type | `sd_glyph_t[54]` | `sd_glyph_t[55]` |
| sub_vSD.tsv:19 | comment | `…; true start is FFE379C8 (one unlisted entry before), ends FFE37C5C` | `…; [0] FFE379C8 bold 'C' is unreferenced, the rest are referenced individually by disp_set_draw_btn_*; ends FFE37C5C` |
| sub_vSD.tsv:20 | address | `ffe37c74` | `ffe37c5c` |
| sub_vSD.tsv:20 | type | `sd_glyph_t[238]` | `sd_glyph_t[240]` |
| sub_vSD.tsv:20 | comment | `…; true start FFE37C5C (2 unlisted entries before), ends FFE3879C` | `…; [0] boxed '.', [1] boxed '$' (both used by the lay10/memtag/scr22 p3 tables), ends FFE3879C` |
| sub_vSD.tsv:78 | address | `ffe3c238` | `ffe3c22c` |
| sub_vSD.tsv:78 | type | `sd_glyph_t[10]` | `sd_glyph_t[11]` |
| sub_vSD.tsv:78 | comment | `12x17 digits '0'..'9' … point here; unlisted 'O' at FFE3C22C; NB overlaps the bogus function nonfunc_glyph_desc_ffe3c284 (FFE3C280)` | `12x17 digits: [0] plain '0' (unreferenced), [1..10] slashed '0'..'9' for the main frequency (afc8 bit1 set); RAM ptr tables 0x5A404/0x5A47C/0x5A4CC/0x5A544/0x5B994/0x5B9E4/0x5BA34 point to [1]..[10]` |
| sub_vSD.tsv:79 | address | `ffe3c2bc` | `ffe3c2b0` |
| sub_vSD.tsv:79 | type | `sd_glyph_t[10]` | `sd_glyph_t[11]` |
| sub_vSD.tsv:79 | comment | `12x23 digits '0'..'9' … ; unlisted 'O' at FFE3C2B0; 11 unreferenced 12x32 glyphs follow at FFE3C334` | `12x23 digits: [0] plain '0' (unreferenced), [1..10] slashed '0'..'9' (afc8 bit1 clear); RAM ptr tables 0x5A42C/0x5A4A4/0x5A4F4/0x5A56C/0x5B9BC/0x5BA0C/0x5BA5C point to [1]..[10]; g_glyph_digit12x32_tbl follows` |

New row (sub_oOB.tsv): `ffe3c334 g_glyph_digit12x32_tbl sd_glyph_t[11]`.

### Spec lines (`annotations/sub/sub_merge.spec`)
The labels are already in the program at the old addresses, so they have to be removed before the table re-labels:
```
delabel ffe37494 g_glyph_digit24x28_tbl
retype  ffe37488 sd_glyph_t[11] 132
delabel ffe379d4 g_glyph_btn_lbl7_tbl
retype  ffe379c8 sd_glyph_t[55] 660
delabel ffe37c74 g_glyph_keycap_tbl
retype  ffe37c5c sd_glyph_t[240] 2880
delabel ffe3c238 g_glyph_digit12x17_tbl
retype  ffe3c22c sd_glyph_t[11] 132
delabel ffe3c2bc g_glyph_digit12x23_tbl
retype  ffe3c2b0 sd_glyph_t[11] 132
retype  ffe3c334 sd_glyph_t[11] 132
```
**Doc edits** to the existing lines in `annotations/sub/sub_merge.spec`. If they stay, they re-apply the old ranges.
| old | new |
|---|---|
| `retype  ffe379d4 sd_glyph_t[54] 648` | `retype  ffe379c8 sd_glyph_t[55] 660` |
| `retype  ffe37c74 sd_glyph_t[238] 2856` | `retype  ffe37c5c sd_glyph_t[240] 2880` |
| `retype  ffe3c238 sd_glyph_t[10] 120` | `retype  ffe3c22c sd_glyph_t[11] 132` |

Doc edit `sub_vSD.md`:
- old: `- Some arrays start at the first work-list row, but the real table starts one or two descriptors earlier at addresses
  not in the list: FFE37488 ('O' before the 24x28 digits), FFE379C8 (button letters), FFE37C5C/68 (key caps),
  FFE3C22C and FFE3C2B0 ('O' before the 12x17/12x23 digits). Extend these if you like.`
- new: `- [OB] The five arrays now start at FFE37488 (24x28 digits [11]), FFE379C8 (button letters [55]), FFE37C5C (key caps
  [240]), FFE3C22C (12x17 [11]) and FFE3C2B0 (12x23 [11]). Every digit set is [plain 0, slashed 0..9], and the RAM
  pointer tables point at [1]. The unreferenced 12x32 set FFE3C334 is g_glyph_digit12x32_tbl[11]. See open_OB.md.`

---------------------------------------------------------------------------------------------------------------------
## Item 2 (SD): banners "M-ART", "A-ART", "FCTRY". **Partly**: FCTRY is confirmed; the other two read **M-ADJ** and **A-ADJ**

### Bitmap reading
I split each inverted banner at its all-ink columns. Rows 1–5 (`#` = lit pixel in the letter):
```
ffe3d330 33x7 |##...##|..|..##..|#####.|.#####|     M - A D J   ("D" is closed: ##..## on 3 rows;
              |###.###|..|.####.|##..##|...##.|                  last letter is J: hook bottom-left)
              |#######|##|.#..#.|##..##|...##.|
              |##.#.##|..|######|##..##|##.##.|
              |##...##|..|##..##|#####.|####..|
ffe3d33c 32x7 |..##..|..|..##..|#####.|.#####|        A - A D J
ffe3d348 34x7 |#####|.####|######|#####.|#....#|       F C T R Y
```
The fourth letter is **D**, not R (compare the R in X-RPT at ffe3d324: its 4th row is `..#.###`, an open leg). The fifth
letter is **J**, not T (T has a full-width top bar `......` and a centre stem).

### Where it is drawn, and what triggers each value
SUB: only `disp_s24_draw_status_banner` (ffe7ce39, screen F1/0x24) and `disp_s2a_draw_status_banner` (ffe8ae75, F1/0x2A)
read `g_disp_p1.banner` (0xB03A = afc2+0x78; disasm `MOVU.B 0x78[R14],R14` at ffe7ce71 / ffe8aead). Both clear a 34x7
box at (0,0) and draw 4→ffe3d324, 2→ffe3d33c, 3→ffe3d348, 1→ffe3d330.

MAIN: `disp_build_status_icons` (fffa9e83) is the only writer of frame-A +0x78 (`MOV.B 0x3[SP],0x6620[R1]` → 0x36B18 and
`0x67c4[R1]` → 0x36CBC at fffa9fab/fffa9fb0). In priority order:
```c
local_1 = 0;
if ((g_sys_state_flags & SSF_SPECIAL_MODE) == 0) {          // 0x397CC bit2  (BTST #0x2 at fffa9f7f)
  if ((g_sys_state_flags & SSF_PC_PROBE) == 0) {            // 0x397CC bit4  (BTST #0x4 at fffa9f89)
    if ((char)g_state_block.bt_dial < 0) local_1 = 3;       // EE 0xF9 bit7 BTD_PC_PROBED
    else if (g_state_block.flags_b.flags1 & BAND_FLAG1_SINGLE_BAND) local_1 = 4;   // 0x39843 bit6 (fffa9fa3)
  } else local_1 = 2;
} else local_1 = 1;
g_link_status_src_a[0x78] = local_1;  g_link_status_src_a2[0x78] = local_1;
```
- **1 M-ADJ (manual adjust)**: `key_check_reset_code` sets SSF_SPECIAL_MODE when the power-on key code matches entry 0
  of `g_poweron_key_code_tbl`. In the same branch it sets `g_adj_item = 0` and calls `adj_item_refresh()`, so this is the
  front-panel alignment mode. **C**
- **2 A-ADJ (automatic adjust, i.e. PC-controlled)**: `pccmd_probe_at_boot` sets SSF_PC_PROBE when SCI1 answers '0' (0x30)
  to the boot probe 0x20. This is the PC command mode used by the factory alignment software. **C** for the trigger,
  **I** for "automatic".
- **3 FCTRY**: `pccmd_probe_at_boot` sets `bt_dial |= BTD_PC_PROBED` (bit7, stored in the EE state block) and forces
  `region = 0x30` whenever the PC probe succeeds or the bit is already set. The flag persists across power cycles. The banner
  therefore marks a radio left in factory state after a PC session that is not running now. **C** for the trigger.
- **4 X-RPT**: `flags_b.flags1` bit6 (0x39843), which `boot_key_toggle_band_mode` toggles with a power-on key combination.
  MAIN calls this bit `BAND_FLAG1_SINGLE_BAND` (I). Because the banner is literally "X-RPT", the mode is very likely
  **cross-band repeat**, which also fits its role of gating 28 audio/TX tasks. This is **I**, and it is a MAIN-side follow-up.

### Names-table edits (`annotations/sub/sub_vSD.tsv`)
| file:line | address | column | old | new |
|---|---|---|---|---|
| sub_vSD.tsv:105 | ffe3d330 | name | `g_glyph_banner_b03a_1` | `g_glyph_banner_m_adj` |
| sub_vSD.tsv:105 | ffe3d330 | confidence | `I` | `C` |
| sub_vSD.tsv:105 | ffe3d330 | comment | `33x7 inverted banner (reads "M-ART"), b03a == 1; disp_s24/s2a_draw_status_banner` | `33x7 inverted banner "M-ADJ" (manual adjust), b03a == 1: MAIN SSF_SPECIAL_MODE (key_check_reset_code -> adj_item_refresh); disp_s24/s2a_draw_status_banner` |
| sub_vSD.tsv:106 | ffe3d33c | name | `g_glyph_banner_b03a_2` | `g_glyph_banner_a_adj` |
| sub_vSD.tsv:106 | ffe3d33c | confidence | `I` | `C` |
| sub_vSD.tsv:106 | ffe3d33c | comment | `32x7 inverted banner (reads "A-ART"), b03a == 2; disp_s24/s2a_draw_status_banner` | `32x7 inverted banner "A-ADJ" (PC-controlled adjust), b03a == 2: MAIN SSF_PC_PROBE (pccmd_probe_at_boot); disp_s24/s2a_draw_status_banner` |
| sub_vSD.tsv:107 | ffe3d348 | name | `g_glyph_banner_b03a_3` | `g_glyph_banner_fctry` |
| sub_vSD.tsv:107 | ffe3d348 | confidence | `I` | `C` |
| sub_vSD.tsv:107 | ffe3d348 | comment | `34x7 inverted banner (reads "FCTRY"), b03a == 3, also the clear size; disp_s24/s2a_draw_status_banner` | `34x7 inverted banner "FCTRY", b03a == 3: MAIN state-block bt_dial bit7 BTD_PC_PROBED (sticky EE flag set by pccmd_probe_at_boot); also the clear size; disp_s24/s2a_draw_status_banner` |
| sub_vSD.tsv:104 | ffe3d324 | comment | `33x7 inverted banner "X-RPT", b03a == 4; disp_s24/s2a_draw_status_banner` | `33x7 inverted banner "X-RPT" (cross-band repeat, I), b03a == 4: MAIN flags_b.flags1 bit6 (0x39843, boot_key_toggle_band_mode); disp_s24/s2a_draw_status_banner` |
| sub_rS4.tsv:56 | ffe7ce39 | comment | `Banner at 0,0 selected by 0xB03A (1..4 -> 33x7 bitmaps ffe3d330/d33c/d348/d324)` | `Status banner at 0,0 by 0xB03A: 1 M-ADJ ffe3d330, 2 A-ADJ ffe3d33c, 3 FCTRY ffe3d348, 4 X-RPT ffe3d324` |
| sub_rS4.tsv:56 | ffe7ce39 | confidence | `I` | `C` |

Spec lines:
```
relabel ffe3d330 g_glyph_banner_b03a_1 g_glyph_banner_m_adj
relabel ffe3d33c g_glyph_banner_b03a_2 g_glyph_banner_a_adj
relabel ffe3d348 g_glyph_banner_b03a_3 g_glyph_banner_fctry
```
Doc edit `annotations/sub/sub_vSB.spec` (struct sb_disp_p1_t):
- old: `  0x78 byte               banner         I  top banner 1..4 (1 special/adjust mode, 2 PC probe, 3 PC-probed, 4 single band)`
- new: `  0x78 byte               banner         C  status banner (MAIN disp_build_status_icons): 1 M-ADJ (SSF_SPECIAL_MODE), 2 A-ADJ (SSF_PC_PROBE), 3 FCTRY (BTD_PC_PROBED), 4 X-RPT (flags_b.flags1 bit6)`

Doc edit `sub_vSD.md`:
- old: `  \`g_glyph_banner_b03a_*\` banners. Their text is read from the bitmaps ("M-ART", "A-ART", "FCTRY") and the meaning is unconfirmed.`
- new: `  banners, now \`g_glyph_banner_m_adj\` / \`_a_adj\` / \`_fctry\`: the bitmaps read "M-ADJ", "A-ADJ", "FCTRY" (see open_OB.md item 2 for the MAIN triggers).`

MAIN follow-up (not applied, **I**): in `annotations/main/main_types.spec`, the comment on `BAND_FLAG1_SINGLE_BAND 0x40` could add
"SUB shows the X-RPT banner for it (frame A +0x78 = 4): probably cross-band repeater mode". Renaming it to `BAND_FLAG1_XBAND_RPT`
should wait until the MAIN audio/TX gating has been checked.

---------------------------------------------------------------------------------------------------------------------
## Item 3 (SB): SD icon = link busy, not card presence. **Refuted (partly)**: the bit follows the SUB card/index state

### MAIN builder (`disp_build_status_icons`, fffa9e83; disasm fffa9ea5..fffa9ec9)
```
fffa9eab CMP #0x4,R14 / BEQ fffa9ec9       ; state 4  -> set only in frame A
fffa9eb3 CMP #0x3,R14 / BEQ fffa9ec9       ; state 3  -> set only in frame A
fffa9ebb CMP #0x5,R14 / BLT fffa9ecc       ; 0..2     -> not set
fffa9ec3 CMP #0x7,R14 / BEQ.S fffa9ec9     ; 7        -> set only in frame A
fffa9ec6 BSET #0x6,0x2[SP]                 ; 5,6,>=8  -> also set in frame A2
fffa9ec9 BSET #0x6,0x3[SP]                 ; frame A +3 bit6
```
`local_1` → `g_link_status_src_a[3]`, `local_2` → `g_link_status_src_a2[3]`. `link_schedule_tx` (fffa693d) alternates
between src_a and src_a2 on `UM2_TICK_10` (only src_a while a popup is shown). So bit6 is **off** in states 0–2, **blinks**
in 3, 4 and 7, and is **steady** in 5, 6 and ≥8. It is not limited to "3..7".

### What g_link_state (0x395C1) means
The state table is FFF85CC8: 0–2 `link_st_reset`, 3 `link_st3_follow_sub`, 4 `link_st4_wait_card`, 5 `link_st5_idle`,
6/7 nop (7 = `link_abort`), 10 `link_st10_after_write`, 11 `link_st11_after_read`. The state follows the SUB SD state
`g_link_rx_frame[0x40]` (SUB `g_sd_state` 0x963F):
- `link_sm_poll`: `if (3 < g_link_state && g_link_rx_frame[0x40] < 4) sched_set_link_state(st)`. When SUB reports no card
  (1), MAIN drops to state 1 and the icon goes off.
- `link_wait_sub_ready`: SUB 4 → state 4. SUB 5 → `link_start_index_read` (`g_link_state = 4`, reads `$Index`) → state 11
  → close → **5 idle**.
- SUB side: `link_build_reply` sends `g_sd_state`, but forces it to 1 when `sd_get_status_byte()` (`g_sd_index_ready` 0x9237)
  is 0. `g_sd_state` is 5 after `sd_index_rebuild` succeeds (on the card-mount edge in `sd_task`) and 1 on failure or
  removal (`sd_job_reset_on_removal`).

In practice the icon is: off with no card or no usable `$index.dat`; blinking while MAIN reads `$Index` right after the card
becomes ready (state 4) or after an aborted job (state 7, e.g. SD full, held until the card is removed); and **steady while
the card is mounted and idle (state 5)**, and during backup/restore sequences (10/11). It is an "SD card ready" indicator
that SUB reports and MAIN relays. It is not raw card-detect, and it is not activity: steady-on in idle is the normal case.

### SUB drawer
`disp_draw_icon_sd` (ffe73d23) draws `g_glyph_icon_sd` (ffe39090) at (0xB1,0) when `g_disp_p1.icons2 & 0x40`, else clears
the box. The twins `disp_mono_draw_icon_sd`, `disp_s24_draw_icon_afc5b6` and `disp_s2a_draw_icon_sd` do the same. SUB never
writes afc5 itself (it comes from `disp_frame_diff`).

### Doc edits
1. `sub_vSB.md`
   - old:
     ```
     - +3 icons2: bits0-1 main band (1 A, 2 B; SUB band-select globals 0xE335/7/8/9 = (x&3)==1), 0x08 VOX, 0x20 BT on, 0x40 link
       busy (g_link_state 3..7, shown as the SD icon). The SD icon therefore marks MAIN↔SUB SD transfer activity, not card presence.
     ```
   - new:
     ```
     - +3 icons2: bits0-1 main band (1 A, 2 B; SUB band-select globals 0xE335/7/8/9 = (x&3)==1), 0x08 VOX, 0x20 BT on, 0x40 SD
       ready (MAIN g_link_state >= 3; blinks in 3/4/7, steady in 5/6/>=8). g_link_state follows the SUB card state (reply +0x40,
       forced to 1 until $index.dat is ready), so the SD icon is off with no usable card, blinks while $Index is read or after an
       aborted job, and is steady while the card is ready (idle) or a backup/restore runs (open_OB.md item 3).
     ```
2. `sub_rS3.md`
   - old: `- The SD icon is afc5 bit6 of the MAIN-supplied display image, so MAIN reports SD presence for display.`
   - new: `- The SD icon is afc5 bit6 of the MAIN-supplied display image. MAIN sets it from g_link_state, which follows the SUB SD state (card mounted and $index.dat ready); it blinks while $Index is read or after an aborted job (open_OB.md item 3).`
3. `annotations/sub/sub_vSB.spec` (enum sb_disp_icons2_t)
   - old: `  SB_ICO2_LINK_BUSY        0x40 C  g_link_state 3..7 (SD / clone transfer); 'SD' icon ffe39090`
   - new: `  SB_ICO2_SD_READY         0x40 C  MAIN g_link_state >= 3 (follows SUB g_sd_state; blinks in 3/4/7 via frame A2); 'SD' icon ffe39090`
   (The member is renamed, so `disp_draw_icon_sd` and its twins will print `SB_ICO2_SD_READY`.)

### Names-table edits
| file:line | address | column | old | new |
|---|---|---|---|---|
| main_rD.tsv:149 | fffa9e83 | comment | `Frame A +2/+3 icon bits: main band (1/2), link/SD busy (g_link_state 3..7 -> 0x40), dual watch …` | `Frame A +2/+3 icon bits: main band (1/2), SD ready (+3 bit6: g_link_state >= 3, blinking via src_a2 in 3/4/7), …` (rest unchanged); also mention `+0x78 banner 1..4 (M-ADJ/A-ADJ/FCTRY/X-RPT)` |
| sub_rS4.tsv:36 | ffe7be1b | name | `disp_s24_draw_icon_afc5b6` | `disp_s24_draw_icon_sd` (optional, matches the twins) |
| sub_rS4.tsv:36 | ffe7be1b | comment | `Top-row status icon at 0xB1,0 (12x7 bitmap ffe39090) shown when 0xAFC5 bit6 set` | `Top-row SD-ready icon at 0xB1,0 (g_glyph_icon_sd ffe39090) when 0xAFC5 bit6 set` |
| sub_rS4.tsv:63 | ffe7d02c | name | `disp_s24_dirty_icon_afc5b6` | `disp_s24_dirty_icon_sd` (optional) |
| sub_vSD.tsv:41 | ffe39090 | comment | `12x7 SD-card icon, afc5 bit6; …` | `12x7 SD-card icon, afc5 bit6 = SD ready (MAIN g_link_state >= 3); …` |

grep `docs/notes/` for "SD icon"/afc5 also finds `sub_rS3.md:28` ("afc5: b6 SD card"), `sub_rS4.md:22/34` and `sub_rS6.md:9/22`. These
only list the bit or the band selector and are not wrong, so they need no change.

---------------------------------------------------------------------------------------------------------------------
## Item 4 (SB): frame B (page 2, 0xB09E) per-screen layouts

### Verdict
Each screen's layout is **stable**: fixed offsets and fixed strides that the drawers index directly. Across screens the
same bytes take different roles. The spec syntax has no `union`, and a per-screen struct retyped at 0xB09E (or at a sub-block
base) would overlap 30+ named page-2 labels and their change-mask twins at 0xB256 (b0a0..b13e and b257..b2f6, e.g.
g_disp_p2_set_sel, _list_cursor, _scope_bars, _kbd_field, _title_*, _entry_digits, _rows, g_scope_width_mode). So no
retype is proposed, and the rows are **named individually** (63 of the 73 work-list rows). The record layouts are below. The
only array retypes are the two 4-byte popup-flag groups, which have no named interior.

### Per-screen layouts (page-2 offsets = address − 0xB09E)
Header (all screens): b09e kind, b09f F1 screen id, b0a0..b0a5 per-screen modes/cursors (existing names).

| Screen | Layout | Fields (address) |
|---|---|---|
| F1/0x25 fkey | 5 level columns | count/mode b0a1 (1..5), selected column b0a2, b0a3, bottom-line mode b0a4; level[5] b0a6..b0aa (0..10); peak[5] b0ab..b0af. The predicate also watches b0b0..b0b4 (b268) |
| F3/0x01 SET grid | 12 buttons | selection b0aa (1..12); flags[12] b0ab..b0b6 (bit4 = label not drawn): 1 DISPLAY, 2 TX, 3 RX, 4 MEMORY, 5 CONFIG, 6 AUDIO, 7 SIGNALING, 8 SCAN, 9 DATA, 10 SD CARD, 11 OPTION, 12 RESET/CLONE |
| F1/0x24 | 5 text lines × 11 chars, stride 0x0B | b0a8, b0b3, b0be, b0c9, b0d4 (change masks b260, b26b, b276, b281, b28c) |
| F1/0x20/21 scope | bars | width mode b0e3; 47 bars b0ad.. (mode 0), 23 bars b0b9.. (1–2), 13 bars b0be.. (3); heights 0..10 |
| F1/0x29 | 4 rows, stride 0x16, `{flags(bit6 hide); label[7]; value[14]}` | rows at b0b7, b0cd, b0e3, b0f9; cursor b0ab |
| F1/0x23 mem list | 4 rows, stride 0x23, `{ch[3] (000 → "HOM"); MHz[3]; kHz[5]; … ; tag[8] @+0x13; mark @+0x1B}` | rows b0ac, b0cf, b0f2, b115; marks b0c7, b0ea, b10d, b130; popup flags[4] b138..b13b (bit6 hide item); cursor b0ab, popup sel b0a3 |
| F3/0x02, 0x07, 0x0B lists | 3 rows, stride 0x23, `{idx[2] ('dd' = text row); flags (bit4 not centred, bit5 '>', bit6 hide); text[18]}` | rows b0da, b0fd, b120 |
| F3/0x08, 0x13 lists | rows, stride 0x16, `{flags (bit3 full-text row, bit5 '>', bit6 hide); text[21] or label/value}` | rows b0da, b0f0, b106 |
| F3/0x0A text / F3/0x11 BT list | lines, stride 0x13, `{flags (bit6 blank); text[18]}` | lines b0da, b0ed, b100 |
| F3/0x0C SD info | lines, stride 0x17, `{flags (bit6 blank); label[11]}` + MB values from SUB RAM 0x5A208/0x5A20C | lines b0da (title), b0f1 (free), b108 (total) |
| F3/0x04 soft keys | 9 keys, stride 0x0A, `{flags (bit4 left-align, bit6 blank); label[7]; pad[2]}` | keys b0da, b0e4, b0ee, b0f8, b102, b10c, b116, b120, b12a; selection b0ab |
| F1/0x22, memtag, F3/0x10 keyboards | (SB, unchanged) | b0b1/b0b2 field, b0cc digits, b118 tag, b13e key flags[40] |

Record types for reference (definitions only, **no retype** because of the overlaps above). The integrator can add them
if a later tool supports unions:
```
struct ob_p2_row35_t 35  F3/2,7,0xB list row (frame B b0da + 0x23*n)
  0x00 char[2]  idx    C  'dd' = text-only row
  0x02 byte     flags  C  bit4 not centred, bit5 '>' marker, bit6 hidden
  0x03 char[18] text   C
struct ob_p2_memrow_t 35  F1/0x23 memory-list row (b0ac + 0x23*n)
  0x00 char[3]  ch     C  000 -> "HOM"
  0x03 char[3]  mhz    C
  0x06 char[5]  khz    C
  0x13 char[8]  tag    C
  0x1B byte     mark   C  1 = ch cell inverted
struct ob_p2_m04_key_t 10  F3/0x04 soft key (b0da + 0x0A*n)
  0x00 byte     flags  C  bit4 left-aligned, bit6 blank
  0x01 char[7]  label  C
```

### Names-table edits
| file:line | address | column | old | new |
|---|---|---|---|---|
| sub_vSB.tsv:75 | b138 | type | `byte` | `byte[4]` |
| sub_vSB.tsv:100 | b2f0 | type | `byte` | `byte[4]` |

Spec lines:
```
retype  0000b138 byte[4] 4
retype  0000b2f0 byte[4] 4
```
(b139..b13b and b2f1..b2f3 carry no names. The next named item is b13e / b2f6.)

### New rows (`annotations/sub/sub_oOB.tsv`)
62 page-2/shadow rows plus `ffe1cafe` (also in the work list) and `ffe3c334` (item 1). Groups: s25 levels/peaks (4) + b268;
SET button flags (4); s24 lines 2–5 + 4 masks; s29 rows (6) + 2 masks; mem list marks/row2 (5) + 3 masks; 0x23 lists (8,
including the shared `g_disp_p2_rows_text` b0db and the flags base `g_disp_p2_row35_flags` b0dc); 0x16 lists (2); 0x13 lines (3);
SD info (3); m04 keys (13).
`ffe1cafe g_lcd_level_cmd_tbl byte[10]` = {00,8C,96,A0,AA,B4,BE,C8,D2,DC}. `disp_update_backlight_level` sends
`[min(g_disp_p1.backlight,9)]` through `disp_lcd_cmd`, and `disp_lcd_reset` sends `[e1ce]` after LCD command 0x81
(`MOVU.B [R15,R14]` at ffe7231f / ffe73400).

### Work-list rows not named (10)
- **b0e1, b0f5, b113, b11d, b127, b131**: label[6] of m04 soft keys 0, 2, 5, 6, 7 and 8. They are folded references: the loop
  starts at index 6, so Ghidra resolves `MOV.B 0x119[R1]` (ffe7e342, ffe7e66a, ffe7eb26, ffe7ecba, ffe7ee4e, ffe7efe2) to
  `label+6`. They are interior bytes of the key labels (base named, e.g. `g_disp_p2_m04_key8_label`), not separate variables.
  The same folding explains the m04 references on b0eb, b0ff and b109, which are named for their other role.
- **b0fe**: second index char, interior of `g_disp_p2_row35_1_idx` (char[2]).
- **b139, b13a, b13b**: items 2–4 of `g_disp_p2_memlist_popup`, interior after the `byte[4]` retype.
- Not a variable, but noted: the `ucs2_upcase` reference on b103 is an immediate operand. The row is still named for its m04 use.

---------------------------------------------------------------------------------------------------------------------
## Counts
- New rows: 64 (`annotations/sub/sub_oOB.tsv`, all C).
- Names-table edits to existing rows: 34 cell edits (item 1: 15; item 2: 12, including 3 renames; item 3: 5, including 2 optional
  renames; item 4: 2). Doc edits: 9 (sub_vSD.md ×2, sub_merge.spec ×3 lines, sub_vSB.spec ×2, sub_vSB.md, sub_rS3.md).
- Spec lines: 11 (item 1) + 3 relabel (item 2) + 2 retype (item 4).
