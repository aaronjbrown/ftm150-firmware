# Open items, work list OC (program `sub`)

*Source: SUB open items after the variable pass (work list OC). Dated 2026-11-15. Cleaned copy of the workspace findings file.*

New rows: `annotations/sub/sub_oOC.tsv` (18 rows: 5 func, 13 global; 17 C, 1 I). `python3 -I tools/names_check.py`: 33 files, 0 errors, 0 warnings.

---

## 1. (SE) The five new functions at ffe3fd38–ffe3ff35: binary/BCD helpers. **Confirmed, and all five are dead code**

**Evidence**
- **ffe3fd38 (the real entry is ffe3fd3a).** The bytes at ffe3fd30 are `13 fb 22 2c 00 00 00 58 | 21 02 60 80 ...`. Here `58 21` = `MOVU.B [R2],R1`
  and `02` = `RTS` close an undisassembled stub at ffe3fd17. ffe3fd38 therefore starts in the middle of that instruction, which is why
  Ghidra shows `BNE.B 0xffe3fd3a` (`21 02`). The routine itself begins at ffe3fd3a with `60 80` = `SUB #0x8,SP`. It does the following:
  `MOV.W R1,6[SP]`; `CMP #0x2710,R1; BLT` → else returns `-1` (0xFFFF);
  `CMP #0x3e8` → `EMULU #0x10624dd3; SHLR #6` (/1000) → `MOV.W [R1,R14]` with R14=`#0xffe2f2e6`; then the same steps for
  /100 (`0x51eb851f>>5`, table `ffe2f2d2`) and /10 (`0xcccccccd>>3`, table `ffe2f2be`); then `OR 6[SP].W` (the units);
  return `MOVU.W`. Result: **ushort → 4-digit packed BCD**.
- **ffe3fe0c** does the same for a byte (`MOV.B R1,7[SP]`): /100 → `ffe2f2d2`, /10 → `ffe2f2be`, then `OR 7[SP].UB`. Result: byte → 3-digit BCD (0..0x255).
- **ffe3fe91**: `AND #0xf` (units) + `MOVU.W [R1,R14]` from `ffe2f2fa` (nibble 1), `ffe2f30e` (nibble 2) and `ffe2f322` (nibble 3). Result: **4-digit BCD → binary**.
- **ffe3feee**: low nibble + `SHLL #1; MOVU.B [R14,R1]` with R14=`#0xffe2f2fa` (the low byte of the word x10 table). Result: 2-digit BCD → binary byte.
- **ffe3ff1b**: `AND #0xf; MOVU.B [R14,R1]` with R14=`#0xffe00100` ("0123456789ABCDEF"). Result: nibble → hex character.
- Table contents (LE words): F2BE {0,0x10..0x90}, F2D2 {0,0x100..0x900}, F2E6 {0,0x1000..0x9000}, F2FA {0,10..90},
  F30E {0,100..900}, F322 {0,1000..9000}.
- **Callers: none.** I scanned the whole SUB ROM, undisassembled bytes included:
  - BSR.W (39), BSR.A (05), BRA.W (38) and BRA.A (04) displacements that resolve to ffe3fd38, ffe3fd3a, fe0c, fe91, feee or ff1b: 0 hits.
  - LE32 and BE32 copies of these addresses (pointer tables, `MOV.L #imm` before a JSR): 0 hits. The only LE24 hit, ffe5b776 for ff1b, is not the start of a pointer.

  The tables have other users, which do not call these functions:
  - `MOV.L #0xffe2f2fa` at ffe40100 is inside an undisassembled routine at ffe400d3.
  - ffe36fa8 is a const pointer to F2BE, next to `g_hex_digits_uc_ptr` (ffe36fa4).
- The gaps ffe3ff66–ffe4004a and ffe400d3–ffe401e1 hold five more undisassembled routines, at **ffe3ff66, ffe3ffbd, ffe400d3,
  ffe40137 and ffe40196**. Each starts after an `RTSD` with `60 80` = SUB #8,SP. They use `/10` (0xcccccccd), the table FFE00100 and the table FFE2F2FA, so they look like more hex/BCD helpers. No BSR, BRA or pointer reaches them either.
  The stubs at ffe3fcfa and ffe3fd17 (`MOV.L #0x2c,R2 … MOV.L #0xeb24,R3 … JSR R3`) are also undisassembled. I have not named any of these (they are not FUN_ entries).

**Names (new rows in sub_oOC.tsv):** `bcd_from_word` (ffe3fd38), `bcd_from_byte_div` (ffe3fe0c; named this way to stay apart from the
table-based `bcd_from_byte` at ffe6b610), `bcd_to_word` (ffe3fe91), `bcd_to_byte` (ffe3feee), `hex_digit_char` (ffe3ff1b). All five have
prototypes: each one reads its argument in R1 before writing it and returns in R1. I also added the five unnamed weight tables:
`g_bcd_hundreds_weight_tbl`, `g_bcd_thousands_weight_tbl`, `g_dec_tens_weight_tbl`, `g_dec_hundreds_weight_tbl` and `g_dec_thousands_weight_tbl` (word[10]).

**Integration note (done by `FTM150SubFixups.java`):** re-create the first function at **ffe3fd3a** instead of ffe3fd38. Then change the row address in
sub_oOC.tsv to `ffe3fd3a`. It is ffe3fd38 now only because names_check needs a bundle entry.

**Names-table edits to existing rows**
| file:line | address | column | old | new |
|---|---|---|---|---|
| `annotations/sub/sub_vSE.tsv:25` | ffe2f2be | comment | `{0,0x10,..,0x90}: first of six word[10] digit-weight tables (FFE2F2BE BCD tens, F2D2 x0x100, F2E6 x0x1000, F2FA 0..90, F30E 0..900, F322 0..9000) used by an un-disassembled bin<->BCD routine at FFE3FD38..FFE3FF35 (/10000,/1000,/100,/10); also referenced from FFE36FA8` | `{0,0x10,..,0x90}: BCD tens digit weights, first of six word[10] tables (F2D2/F2E6 BCD x0x100/x0x1000, F2FA/F30E/F322 decimal x10/x100/x1000); used by bcd_from_word and bcd_from_byte_div; also referenced by the const pointer at FFE36FA8` |

**Doc edit:** `sub_vSE.md`
- old: `| FFE2F2BE-FFE2F335 | six word[10] digit-weight tables (BCD 0x10/0x100/0x1000 steps and decimal 10/100/1000 steps) for an un-disassembled bin<->BCD routine at FFE3FD38-FFE3FF35 (no function defined there; worth a function in Ghidra) |`
- new: `| FFE2F2BE-FFE2F335 | six word[10] digit-weight tables (BCD 0x10/0x100/0x1000 steps and decimal 10/100/1000 steps) used by the unreferenced helpers bcd_from_word (ffe3fd3a), bcd_from_byte_div (ffe3fe0c), bcd_to_word (ffe3fe91) and bcd_to_byte (ffe3feee); see open_OC.md |`

---

## 2. (SC) bt_lvl_* is the Bluetooth headset VOX. **Confirmed**

**Evidence**
- **MAIN builds the bytes** in `link_send_frame` (fffa6a53), which writes the status-frame trailer. The pointer at 0x3707D is frame byte 0xBD, so the frame base is 0x36FC0:
  - **+0xC1** flags. fffa6b9c `MOVU.B 0x968a[R6]` = `g_vox_level` (0x39808, EE 0xB6). If it is non-zero and `[0x3951f]==0` and
    `[0x39400]==0`, then `BSET #1` (fffa6bcb), so **bit1 = VOX on**. Bit3 is set when 0x397A4.4 is clear, and bit0 comes from 0x3956D / 0x3984B.1.
  - **+0xC3** threshold (fffa6beb..6c3b): 200 (`#-0x38`) when VOX is OFF, MAIN is in a TX not started by VOX (0x397A6.7) or `g_vox_blank_timer` runs; otherwise
    `g_vox_level==1` (LOW) → **0x34 (52)** and HIGH → **0x18 (24)**. A lower value means a more sensitive VOX.
  - **+0xC4** = 0 in TX, otherwise `MOV.B 0x968b[R6]` = **`g_vox_delay`** (0x39809, EE 0xB7, 0–5).
  - `g_vox_mic` (EE 0xB3 bit7) is **not** sent. It only drives MAIN's mic-select port (audio_vox_mic_apply).
- **SUB** `bt_apply_main_settings` (ffe6e9be), with frame base 0xEF50:
  - `MOVU.B 0xc1[R1]; AND #2` → byte g_bt_vox_cfg+1 (e42f) on/off.
  - `MOVU.B 0xc4[R1]; AND #7` is matched against the ROM table **FFE36D88**, which is 6 × {index, ms} = {0,500},{1,1000},{2,1500},{3,2000},{4,2500},{5,3000}. The ms value goes to e430.
  - `0xc3[R1]` → `g_bt_vox_gain` (e432); a value of 0 clears the enable.

  It then calls `bt_lvl_set_params` and `bt_lvl_detect_on_req`/`_off_req`. `bt_lvl_monitor` compares ADC ch0 with level `SHLL #4` (×16) and holds for g_bt_vox_hang_cnt = delay/10.
- **Return path:** link_build_reply ffe411b1 `BSR bt_lvl_is_active; CMP #1; BSET #3` → reply byte +8 (`MOV.B R1,8[0x31]`, ffe411d7).
  MAIN `vox_update_from_link` tests `g_link_rx_frame[8] & 8` only when `g_state_block.vox_level != 0` and MAIN is not in TX.
- The D-init values at 0xE6BA.. (ROM FFE3DF28) are e6bc=2, e6c4=2, e6c8=2 and e6ca=2, i.e. "quiet/off" at power-up.

So the delay, the on/off flag and the threshold are MAIN's VOX menu (item 8), forwarded to the BT headset path. The rename is justified.

**Names-table edits to existing rows (function renames)**
| file:line | address | column | old | new |
|---|---|---|---|---|
| `annotations/sub/sub_rS2.tsv:75` | ffe6e934 | name / type / conf | `bt_lvl_is_active` / `uchar bt_lvl_is_active(void)` / I | `bt_vox_is_active` / `uchar bt_vox_is_active(void)` / C |
| `annotations/sub/sub_rS2.tsv:75` | ffe6e934 | comment | `Latches [0xE6BC] into [0xE6C8]; returns true unless level detector reported 2 (quiet); for link_build_reply` | `BT headset VOX: latches g_bt_vox_event into g_bt_vox_event_latched; returns true unless the detector reported 2 (quiet); link_build_reply sets reply byte +8 bit3 from it (MAIN vox_update_from_link)` |
| `annotations/sub/sub_rS2.tsv:77` | ffe6e9be | comment | `From link_handle_frame: parses BT bytes of MAIN frame (+0xC1 flags: bit3 -> [0xAA01] mic/PTT, bit1; +0xC4 low 3 bits -> level from table; +0xC3 delay) into [0xE42E..0xE432]; starts/stops level detector` | `From link_handle_frame: parses BT bytes of MAIN frame (+0xC1 bit3 -> g_bt_mic_req, bit1 = VOX on; +0xC4 &7 = MAIN g_vox_delay -> ms from g_bt_vox_delay_tbl FFE36D88; +0xC3 = VOX threshold 52 LOW / 24 HIGH / 200 off) into g_bt_vox_cfg/g_bt_vox_gain; starts/stops the VOX detector` |
| `annotations/sub/sub_rS2.tsv:88` | ffe6ee38 | name / conf | `bt_lvl_detect_on_req` / I | `bt_vox_on_req` / C |
| `annotations/sub/sub_rS2.tsv:88` | ffe6ee38 | comment | `If not active: sets mode 1 and calls bt_lvl_detect_ctl(1, bt_lvl_detect_cb, ...); [0xE6C4]=1` | `Start BT VOX if not running: bt_vox_detect_ctl(1, bt_vox_detect_cb, ...); g_bt_vox_on=1` |
| `annotations/sub/sub_rS2.tsv:89` | ffe6ee96 | name / conf | `bt_lvl_detect_off_req` / I | `bt_vox_off_req` / C |
| `annotations/sub/sub_rS2.tsv:89` | ffe6ee96 | comment | `If active: bt_lvl_detect_ctl(2, ...); [0xE6C4]=2` | `Stop BT VOX if running: bt_vox_detect_ctl(2, ...); g_bt_vox_on=2` |
| `annotations/sub/sub_rS2.tsv:97` | ffe6f239 | name / type | `bt_lvl_detect_cb` / `void bt_lvl_detect_cb(short ev)` | `bt_vox_detect_cb` / `void bt_vox_detect_cb(short ev)` |
| `annotations/sub/sub_rS2.tsv:97` | ffe6f239 | comment | `Level detector callback: [0xE6BC]=ev (1 active, 2 quiet)` | `BT VOX detector callback: g_bt_vox_event=ev (1 voice, 2 quiet)` |
| `annotations/sub/sub_rS2.tsv:110` | ffe6fdc4 | name / type / conf | `bt_lvl_monitor` / `void bt_lvl_monitor(void)` / I | `bt_vox_monitor` / `void bt_vox_monitor(void)` / C |
| `annotations/sub/sub_rS2.tsv:110` | ffe6fdc4 | comment | `ADC ch0 compared with threshold [0xE440]*16, with hold [0xE43E]/10 ticks; reports 2 (quiet) / 1 (active) via callback [0x5A1CC]` | `BT headset VOX: ADC ch0 compared with g_bt_vox_act_level*16 (SHLL #4), hang g_bt_vox_act_delay/10 ticks; reports 2 (quiet) / 1 (voice) via g_bt_vox_cb` |
| `annotations/sub/sub_rS2.tsv:111` | ffe6fe92 | name / conf | `bt_lvl_detect_ctl` / I | `bt_vox_detect_ctl` / C |
| `annotations/sub/sub_rS2.tsv:111` | ffe6fe92 | comment | `mode 1: store params, [0xE201]=6, callback, adc_ch0_enable; mode 2: stop, adc_ch0_disable` | `BT VOX detector control: mode 1 store params, g_bt_vox_run=6, set g_bt_vox_cb, adc_ch0_enable; mode 2 stop, adc_ch0_disable` |
| `annotations/sub/sub_rS2.tsv:112` | ffe6ff18 | name / conf | `bt_lvl_set_params` / I | `bt_vox_set_params` / C |
| `annotations/sub/sub_rS2.tsv:112` | ffe6ff18 | comment | `Stores level detector parameters into 0xE43C..0xE440 (stack args)` | `Stores BT VOX parameters (cmd, enable, delay ms, threshold) into g_bt_vox_act_* 0xE43C..0xE440 (stack args)` |

**Spec lines** (only if the function names are already applied in the program):
```
relabel ffe6e934 bt_lvl_is_active bt_vox_is_active
relabel ffe6ee38 bt_lvl_detect_on_req bt_vox_on_req
relabel ffe6ee96 bt_lvl_detect_off_req bt_vox_off_req
relabel ffe6f239 bt_lvl_detect_cb bt_vox_detect_cb
relabel ffe6fdc4 bt_lvl_monitor bt_vox_monitor
relabel ffe6fe92 bt_lvl_detect_ctl bt_vox_detect_ctl
relabel ffe6ff18 bt_lvl_set_params bt_vox_set_params
```

**Related globals.** They are already `g_bt_vox_*` (sub_vSC.tsv); none is called `*_lvl_*`. Only their comments name the old functions.
In each comment below, replace the old function names with the new ones:
| file:line | address | column | old | new |
|---|---|---|---|---|
| `annotations/sub/sub_vSC.tsv:109` | e201 | comment | 6 while the VOX level detector runs (bt_lvl_detect_ctl mode 1), 0 when stopped; bt_task then calls bt_lvl_monitor every 2nd tick | 6 while the VOX level detector runs (bt_vox_detect_ctl mode 1), 0 when stopped; bt_task then calls bt_vox_monitor every 2nd tick |
| `annotations/sub/sub_vSC.tsv:135` | e42e | comment | BT headset VOX config from MAIN (bt_apply_main_settings): byte0 detector cmd (1 on, 2 off), byte1 enable (frame 0xC1 bit1, or 0xC3 != 0), word2 delay ms = table FFE36D8A[frame 0xC4 &7] (500,1000,1500,2000,2500,3000); passed to bt_lvl_detect_ctl | BT headset VOX config from MAIN (bt_apply_main_settings): byte0 detector cmd (1 on, 2 off), byte1 enable (frame 0xC1 bit1, or 0xC3 != 0), word2 delay ms = table FFE36D8A[frame 0xC4 &7] (500,1000,1500,2000,2500,3000); passed to bt_vox_detect_ctl |
| `annotations/sub/sub_vSC.tsv:136` | e432 | comment | VOX level/gain from frame byte 0xC3 (bt_apply_main_settings); threshold argument of bt_lvl_detect_ctl | VOX level/gain from frame byte 0xC3 (bt_apply_main_settings); threshold argument of bt_vox_detect_ctl |
| `annotations/sub/sub_vSC.tsv:137` | e43c | comment | active detector command (copy of g_bt_vox_cfg byte0, bt_lvl_detect_ctl / bt_lvl_set_params) | active detector command (copy of g_bt_vox_cfg byte0, bt_vox_detect_ctl / bt_vox_set_params) |
| `annotations/sub/sub_vSC.tsv:139` | e43e | comment | active VOX delay in ms; bt_lvl_monitor loads g_bt_vox_hang_cnt = delay/10 | active VOX delay in ms; bt_vox_monitor loads g_bt_vox_hang_cnt = delay/10 |
| `annotations/sub/sub_vSC.tsv:140` | e440 | comment | active VOX threshold; bt_lvl_monitor compares ADC ch0 with level*16 | active VOX threshold; bt_vox_monitor compares ADC ch0 with level*16 |
| `annotations/sub/sub_vSC.tsv:141` | e6c4 | comment | VOX detector requested state: 1 on (bt_lvl_detect_on_req), 2 off (bt_lvl_detect_off_req); bt_hung_event checks it | VOX detector requested state: 1 on (bt_vox_on_req), 2 off (bt_vox_off_req); bt_hung_event checks it |
| `annotations/sub/sub_vSC.tsv:142` | e6ca | comment | detector state of bt_lvl_monitor: 1 voice, 4 hang (below threshold, counting down), 2 quiet; callback(2) on hang expiry, callback(1) when the level returns | detector state of bt_vox_monitor: 1 voice, 4 hang (below threshold, counting down), 2 quiet; callback(2) on hang expiry, callback(1) when the level returns |
| `annotations/sub/sub_vSC.tsv:143` | e6bc | comment | last detector event from bt_lvl_detect_cb: 1 voice, 2 quiet | last detector event from bt_vox_detect_cb: 1 voice, 2 quiet |
| `annotations/sub/sub_vSC.tsv:144` | e6c8 | comment | g_bt_vox_event latched by bt_lvl_is_active (TX-request bit for link_build_reply: active unless 2) | g_bt_vox_event latched by bt_vox_is_active (TX-request bit for link_build_reply: active unless 2) |
| `annotations/sub/sub_vSC.tsv:145` | 5a3f8 | comment | VOX hang countdown in bt_lvl_monitor (delay/10, -1 per call, quiet at 0) | VOX hang countdown in bt_vox_monitor (delay/10, -1 per call, quiet at 0) |
| `annotations/sub/sub_vSC.tsv:146` | 5a1cc | comment | detector callback set by bt_lvl_detect_ctl (bt_lvl_detect_cb) | detector callback set by bt_vox_detect_ctl (bt_vox_detect_cb) |
| `annotations/sub/sub_vSC.tsv:147` | 5a1c8 | comment | bt_task prescaler: bt_lvl_monitor runs when it exceeds 1 (every 2nd tick); cleared by bt_init/bt_reset/bt_lvl_detect_ctl | bt_task prescaler: bt_vox_monitor runs when it exceeds 1 (every 2nd tick); cleared by bt_init/bt_reset/bt_vox_detect_ctl |

**ROM table overlap found along the way.** The VOX delay table FFE36D88 and two size constants (FFE36D84 = 0x14, read by rec_queue_get
ffe6ccbb; FFE36D86 = 0x84, read by sd_append_queue_get ffe6e76b) lie inside `g_sdhi_acmd_table` (ffe36d1c, `word[64]` = up to ffe36d9b).
The highest ACMD index the table holds is 51 (ffe36d82 = 0x1C73), so the table is really `word[52]` (ffe36d1c–ffe36d83). I added new rows
`g_rec_msg_size`, `g_sd_append_rec_size` and `g_bt_vox_delay_tbl` (word[12]).
| file:line | address | column | old | new |
|---|---|---|---|---|
| `annotations/sub/sub_sd.tsv:377` | ffe36d1c | type | `word[64]` | `word[52]` |
| `annotations/sub/sub_sd.tsv:377` | ffe36d1c | comment | `SDCMD values per ACMD index (ACMD6/13/22/41/51)` | `SDCMD values per ACMD index 0..51 (ACMD6/13/22/41/51); ffe36d84.. are separate consts (g_rec_msg_size, g_sd_append_rec_size, g_bt_vox_delay_tbl)` |

Spec: `retype ffe36d1c word[52] 104`. Its range ffe36d1c–ffe36d83 holds no other named item.

**Doc edit:** `sub_rS2.md`
- old: `| ffe6fdc4–ffe6ff18, ffe6ee38/ee96 | BT "level detector" (ADC ch0 threshold + hold time, parameters from the MAIN frame) | `bt_lvl_monitor`, `bt_lvl_detect_ctl`, `bt_lvl_detect_cb` | 0xE43C..0xE440, [0xE6BC]/[0xE6C4]/[0xE6CA]. Purpose (headset VOX?) is **I** |`
- new: `| ffe6fdc4–ffe6ff18, ffe6ee38/ee96 | BT headset VOX (ADC ch0 threshold + hang time; MAIN frame +0xC1 bit1 on, +0xC3 threshold, +0xC4 = MAIN VOX DELAY index) | `bt_vox_monitor`, `bt_vox_detect_ctl`, `bt_vox_detect_cb` | 0xE43C..0xE440, [0xE6BC]/[0xE6C4]/[0xE6CA]; delay table FFE36D88. **C** (open_OC.md §2) |`

---

## 3. (SC) The SD repair-journal reset never runs from sd_task. **Confirmed**

**Evidence**
- sd_task (ffe6b412) at ffe6b5cb–ffe6b5fa: `[0xE1E4]==0` && `[0xE1E5]==1` && `[0xE1E2]==1` → `BSR.W sd_repair_journal_reset` (ffe683f6).
  This is the only caller (functions.tsv callers of ffe683f6 = ffe6b412 only).
- **Direct accesses to 0xE1E5:** one, the read `MOVU.B [R14]` at ffe6b5dd. No other `ref 0000e1e5` exists in the disasm.
- **Base + displacement or indexed accesses:** I checked every load of a nearby base (`#0xe1ce`, `#0xe1cf`, `#0xe1e1`..`#0xe1e4`). Each is followed by a plain `[R14]` access.
  The only indexed access is the read `MOV.B [R14,R1]` from 0xE1E1 at ffe442b7. No `#0xe1d0`..`#0xe1e0` immediate is loaded at all.
- **Block operations:** no SSTR, SMOVF or memcpy has a destination immediate in 0xE1D0..0xE1E5. rt_initsct's B table zero-fills
  [0xE6D4,0x5A23C), [0xE38C,0xE6BA) and [0x4,0xE1D0), none of which covers E1E5.
- **Initialised data:** g_rt_dtbl entry 2 copies FFE3DD6C..FFE3DF28 → 0xE1D0, so E1E5 ← ROM **FFE3DD81 = 0x00**
  (E1E0..E1F0 init = `00 00 00 00 00 00 00 00 00 00 00 00 00 00 02 02 00`).
- **Pointers:** no LE32 value in 0xE1D0..0xE1E5 appears anywhere in the ROM except the two section-table entries (0xE1D0 at ffe3d950 and ffe3d968).
  The 0xE1E1, 0xE1E2 and 0xE1E4 hits are all `MOV.L #imm` instructions.
- The guard `[0xE1E4]` is written only by sd_repair_journal_reset itself (`MOV.B #1` at ffe68425).
- The LMREPAIR journal is still set up through other paths: `fs_repair_journal_setup` (ffe5408a) is also called from ffe6b64c and from
  `sd_index_rebuild` (ffe6667b). Only the *remove-and-recreate* reset is unreachable.

**Doc edit:** `sub_sd_writer.md`
- old: `- `I:\LMREPAIR` (`FUN_ffe683f6`, `FUN_ffe540cf`): file-system repair/temp folder. **Unrelated.** I`
- new: `- `I:\LMREPAIR` (`sd_repair_journal_reset` ffe683f6, `fs_repair_journal_setup_inner` ffe540cf): file-system fail-safe journal. **Unrelated** to the ALL backup. `sd_repair_journal_reset` (remove `I:\LMREPAIR`, then `fs_repair_journal_setup('I',4,..)`, `[0xE1E4]=1`) is called only from sd_task (ffe6b5fa), and only when `[0xE1E4]==0 && g_sd_journal_reset_en [0xE1E5]==1 && [0xE1E2]==1`. 0xE1E5 is D-initialised 0 (ROM FFE3DD81) and has no writer (direct, base+disp, indexed, block op or pointer), so **the reset never runs**. The journal is still opened/replayed by fs_repair_journal_setup from ffe6b64c and sd_index_rebuild. **C** (open_OC.md §3)`

**Names-table edit**
| file:line | address | column | old | new |
|---|---|---|---|---|
| `annotations/sub/sub_vSC.tsv:34` | e1e5 | confidence | I | C |

---

## 4. (SB) g_sd_reply_43 (0x9642) is never written; MAIN stores it but never uses it. **Confirmed**

**Evidence (SUB)**
- The only `ref 00009642` is the read `MOVU.B 0x3[R1],R1` at ffe413bc (link_build_reply, base `#0x963f`).
- Apart from that +3 read, every use of the base `#0x963f` (47 sites) accesses only +0, +1 or +2, all with byte operations. The writes are MOV.B, BSET and BCLR on 963F, 9640 and 9641.
  No .W or .L access to 963F, 9640 or 9641 could reach 9642. Other base immediates nearby (#0x963b..#0x963e) are used only with `[R14]`.
- **Block operations:** the nearest one is `SSTR.B` at ffe6843b (sd_job_reset_on_removal), which clears from **0x9643**, 0x40 bytes. It starts one byte above 9642.
  No R1 immediate in 0x8000..0x9642 precedes any SSTR, SMOVF, SMOVB or memcpy.
- **Section init:** 0x9642 lies in the B section [0x4,0xE1D0), so it is zero at reset. No LE32 value 0x9642 appears in the ROM.
- So SUB always sends **reply byte +0x43 = 0**.

**MAIN**
- link_parse_sub_frame (fffb0706) at fffb0730: `MOV.B 0x43[R6]` (0x3719B), `CMP #0`, `BEQ`, then `MOV.B …,0x246c[R6]` → **0x395C4**.
  The copy happens only when the byte is non-zero, so it never happens.
- 0x395C4 is never read as a value. The only other uses are `MOV.L #0x395c4,R1` at fffac2d6 (link_wait_read_data), fffac793 (bk_index_rx_part1) and fffac8ff
  (bk_index_rx_part2). Each one uses it purely as a base for +1 (0x395C5), +2, +3, +4, +9, +0xA, +0xC, … and never reads `[R1]` itself.
- So the byte is a reserved or vestigial reply field.

**Names-table edits**
| file:line | address | column | old | new |
|---|---|---|---|---|
| `annotations/sub/sub_vSB.tsv:9` | 9642 | confidence | I | C |
| `annotations/sub/sub_vSB.tsv:9` | 9642 | comment | `Copied by link_build_reply into reply byte +0x43 (after g_sd_state/flags/job_result at +0x40..+0x42); no writer found in SUB code` | `Copied by link_build_reply into reply byte +0x43 (after g_sd_state/flags/job_result at +0x40..+0x42); never written (B-section zero; no direct, base+disp, block or pointer writer), so SUB always sends 0; MAIN copies it to g_sub_frame_43 only when non-zero and never reads it` |
| `annotations/main/main_timers_popup.tsv:71` | 395c4 | comment | `copy of SUB frame byte 0x43 when non-zero (link_parse_sub_frame)` | `copy of SUB reply byte 0x43 when non-zero (link_parse_sub_frame fffb0730); never read (0x395C4 is only a base register in link_wait_read_data/bk_index_rx_part1/2); SUB always sends 0 (g_sd_reply_43 has no writer)` |

---

## 5. (review) The LCD controller at 0x02000000

**Evidence**
- 17 accesses, all `MOV.B` **writes** to exactly **0x02000000**: no reads, no other offset, and no pointer variable holds the address.
  - disp_lcd_reset ffe722b9: 10 sites, the init command bytes E2 A0 E9 C2 81 … B0 10 02 89.
  - disp_lcd_flush ffe7267f: 4 sites, page/column commands B0 10 02, then the 0x540-byte page buffer.
  - disp_lcd_on ffe726ec: 1 site (0xAF).
  - disp_lcd_cmd ffe72700: 2 sites (0x81, then the value).
- Command and data are told apart by the A0 line on GPIO **P65** (PODR6 bit5), not by an address bit. That is why only one address is used.
- Bus set-up in ffe43be1..ffe43c48: `BSC_CS6MOD`=0x0001, `BSC_CS6WCR1`=0x0C0C0505, `BSC_CS6WCR2`=0x52550132 and **`BSC_CS6CR`=0x0001**
  (EXENB=1, BSIZE=00 → 16-bit bus). The bus is 16 bits wide but the code only ever does byte writes at the even address (D7–D0).
- The RX64M CS6 area is 0x02000000–0x02FFFFFF.

**Recommendation:** add an uninitialised, volatile, read/write memory block named `LCD_CS6`, at 0x02000000 with length 0x2 (one 16-bit bus
word; 0x1 would also do). Then apply the new row `g_lcd_bus_port` (byte, in sub_oOC.tsv). Mapping the whole CS6 area is not needed.

---

## 6. The work list the OC work list (17 rows)

**Named (5 rows, in sub_oOC.tsv)**
- **02000000** `g_lcd_bus_port`: see §5.
- **e468** `g_link_sd_blk_e468` (I): used only as a base. link_build_reply reads `0xc8[R14]` = e530 and sd_job_read_whole_file writes `0xc6[R14]` = e52e.
  I gave it no type, because the fields are already named.
- **e6d4** `g_rt_bss_hi_start` and **5a23c** `g_rt_data_ram_start`: section starts from g_rt_btbl / g_rt_dtbl (SSTR at ffe8d2eb, SMOVF at ffe8d30e).
- **68000** `g_rt_istack_top`: `MVTC #0x68000,ISP` at ffe00007.

**Left out (12 rows, all false references)**
| address | reason |
|---|---|
| 20002 (10 refs) | ROM words `02 00 02 00` in the glyph {w,h} table FFE36E30..E57, not an address |
| 20000 (3) | FFE391A0 is pixel data inside `g_glyph_logo`; FFE3DF28/DF30 are D-init words for 0xE6BA.. (values 0 and 2) |
| 20003 (2) | FFE3DF2C/DF34 are D-init words (3, 2) for 0xE6BE / 0xE6C6 |
| 1e00 (8) | `AND #0x1e00` = SD R1 CURRENT_STATE mask (sd_cmd3_get_rca, sd_check_card_state), plus the framebuffer displacement `0x1e00[R15]` |
| 1b00, 1bc0, 1c80, 1d40 | displacements in disp_pack_framebuffer (`MOVU.B 0x1b00[R2]` → 0xCF0E etc.: framebuffer rows) |
| 1d4b | `MOV.W #0x1d4b,0x8[R14]` = timer constant 7499 written to 0x88148 (sys_tick_timer_start) |
| f423f | 999999 limit in fs_utoa_dec / disp_fmt_mb |
| 5bac9, 5bb11 | base+1 pointers in the D-init locale block, inside the already-named `g_rt_loc_tab_5bac8` / `g_rt_loc_tab_5bb10` |
