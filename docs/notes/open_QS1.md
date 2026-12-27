# Open items, job QS1: `I` rows of SUB range S1

*Scope: the 45 rows tagged `I` in `annotations/sub/sub_rS1.tsv` (SUB `ffe00000`–`ffe66fff`). Inputs: `work/bundle/sub` (disassembly first, decompiler second) and the little-endian ROM image. All addresses are SUB.*

## Counts

| Table | `I` rows at start | Promoted to C | Left at I | Renamed (included in the first two) |
|---|---|---|---|---|
| `annotations/sub/sub_rS1.tsv` | 45 | 44 | 1 | 14 |

One `C` row was also wrong and is renamed (`ffe611d8`), and three `C` comments were updated (`ffe501e8`, `ffe507b1`, `5a2c0`). `C` covers what the code does and who calls it. For the stub lock functions, whose bodies are empty, it rests on the call sites and the error codes (§2).

## 1. Renames

| Address | Old | New | Evidence |
|---|---|---|---|
| ffe402f8 | `link_unk_ffe402f8` | `link_store_disp_frames` | when [0xF060]==2 passes frame 0x103 to `disp_frame_store2` and 0x1DF to `disp_frame_store` |
| ffe43e3c | `sys_reg_87a00_set` | `sys_slipr_lock` | 0x87A00 is ICU_SLIPRCR; last step of `sub_main` (ffe71b2f), after all interrupt source selections |
| ffe441e1 | `fs_vol_lock` | `fs_dev_lock_create` | §2 |
| ffe441ec | `fs_vol_unlock` | `fs_dev_lock_delete` (I) | §2 |
| ffe467e1 | `fs_fread_sectors` | `fs_fread_buffered` | all data goes through the buffer at fp+4; whole clusters are read by `fs_fread_core` itself |
| ffe47ff3 | `fs_fcheck` | `fs_ftell` | §3 |
| ffe48002 | `fs_fcheck_inner` | `fs_ftell_inner` | §3 |
| ffe4804b | `fs_fcheck_core` | `fs_ftell_core` | §3 |
| ffe4e6c3 | `fs_path_depth_len` | `fs_path_parent_len` | returns 3 + sum(length+1) of all components but the last (ffe4e713); the caller adds the new name length and compares with 0x103 |
| ffe4fa34 | `ucs2_char_ieq` | `ucs2_is_case_pair` | returns 0 for equal characters; both callers compare directly first (ffe50837) |
| ffe4b5a7 | `fs_chk_scan_dir` | `fs_chk_mark_entries` | stores its byte argument in byte 0 of n directory entries (ffe4b623); never runs, §5 |
| ffe61caa | `sd_cid_decode` | `sd_cid_check_valid` | only tests bytes 0-2 and 3-14 for all zero, returns -5 or 0; stores nothing |
| ffe644f5 | `sdhi_op_get_type_18` | `sdhi_op_check_driver_type_18` | §4 |
| ffe64500 | `sdhi_op_get_type_1c` | `sdhi_op_check_uhs_mode_1c` | §4 |
| ffe611d8 (was C) | `sd_tmr_tpu1_init` | `sd_tmr_tpu4_init` | registers 0x88150.. and TSTR bit4 are TPU4; agrees with `isr_tpu4_tgia4_tick` and `conflicts.md` C1-3 |

Prototypes were added where the missing return type hid the result, with the argument count read from the register saves at each entry: the `fs_ftell` group, `fs_path_parent_len`, `ucs2_is_case_pair`, `sd_cid_check_valid`, `fs_fread_buffered`, `fs_sfn_tail_number`, `fs_path_iprefix`, the two SDHI host ops and the six FILE/DIR table lock stubs.

## 2. The file-system lock stubs

**Verdict:** resolved, C for all but one. The bodies only return 0, so the roles come from the callers. Each lock has consecutive error codes for create, take and (where checked) release:

| Lock | Create | Take | Release |
|---|---|---|---|
| global | -0x1E `fs_init` | -0x1F `fs_attach_drive` | not checked |
| FAT | -0x21 `fs_init` | -0x22 `fs_fat_find_prev_locked` | not checked |
| cache | -0x24 `fs_init` | -0x25 `fs_opendir_locked` | not checked |
| FILE table | -0x27 `fs_init` | -0x28 `fs_fopen_lookup` | not checked |
| DIR table | -0x2A `fs_init` | -0x2B `fs_opendir_core` | not checked |
| device, per volume | -0x2D `fs_attach_drive` | -0x2E `fs_dev_read` | -0x2F `fs_dev_read` |
| journal | -0x3E `fs_init` | -0x3F `fs_rename_inner` | not checked |

This shows that ffe441e1 and ffe441ec are not a "volume list" lock pair: ffe441e1 returns the -0x2D step of the device lock, and the success exit of `fs_attach_drive` (ffe53955) never calls ffe441ec.

## 3. `fs_ftell`

**Verdict:** resolved, C. `fs_ftell_core` ends with `MOV.L 0x28[R1],R1` (ffe48059), the file position. The decompiler dropped the result, so the old comment said "only clears errno". `play_seek` subtracts the result from its target and seeks by the difference from the current position (ffe6d14e–ffe6d16a).

## 4. SD UHS modes are never used

**Verdict:** resolved, C. The host operations at table FFE37008 +0x18 and +0x1C always return 4 and 5, and every caller treats a non-zero result as "not supported". `sd_init_v2` sets card+0x2C0 bit2 only if +0x1C returns 0 (ffe617bd), and that is the only place that sets the bit. `sd_set_high_speed` therefore never reaches `sd_switch_driver_strength` or `sd_switch_uhs_mode`; the card runs at 3.3 V in default or high-speed mode. The initial ACMD41 argument still has bit 24 set (0x41000000).

Corrected comments: `sd_switch_uhs_mode` maps card+0x276 bit3 to SDR104 and bit4 to DDR50 (the old comment had them in the other order), and `sd_switch_driver_strength` only knows function 0.

## 5. Other findings and corrected comments

- `fs_chk_mark_entries` never runs: `fs_chk_fix_dirent` calls it only if its 7th argument is non-zero, and its only live caller `fs_journal_replay` passes 0 (ffe546c9).
- `fs_fset_cluster_map` gives a file a 0x400-entry ring of cluster numbers that `fs_fseek_core` fills and uses. Only WAV playback sets it.
- `fs_fwrite_sectors` cuts a request at position 0xFFFFFFFF and reports -0x3B only when the position is already there.
- `fs_fat32_find_prev` compares all 32 bits of the FAT entry, without masking the reserved top 4 bits.
- `io_set_outputs_from_link` drives P34, P83, P54, P82, P80, PC1 and P64; it does not touch port 2.
- `ffe3c284` is the pointer field of glyph 7 in the table at FFE3C22C, and `ffe3c760` is the start of a 6x7 glyph descriptor. Neither is code.

## 6. Rows left I

- `fs_dev_lock_delete` (ffe441ec): only its three error-path calls suggest a delete. The body is empty and its code -0x35 is not next to the other device lock codes. The original library source, or a build with an RTOS, would settle it.

Known limits of C rows: what is wired to the pins of `io_set_outputs_from_link` needs a board or a schematic (already open in `open_OI.md`).

## Proposed edits elsewhere

`annotations/sub/functions.tsv` holds the old names; it is generated.

| File | Old text | New text |
|---|---|---|
| `annotations/sub/sub_vSA.tsv` (rows 2e, 103, 1df) | `link_unk_ffe402f8` | `link_store_disp_frames` |
| `annotations/sub/sub_vSB.tsv` (rows ad2d, b332) | `link_unk_ffe402f8` | `link_store_disp_frames` |
| `annotations/sub/sub_vSC.tsv` (row f060) | `link_unk_ffe402f8` | `link_store_disp_frames` |
| `docs/notes/sub_vSA.md` line 28, `docs/notes/sub_vSB.md` line 38 | `link_unk_ffe402f8` | `link_store_disp_frames` |
| `docs/notes/sub_rS1.md` line 20 | `` `fs_fread_sectors` `` | `` `fs_fread_buffered` `` |
| `docs/notes/sub_rS1.md` line 22 | `` `fs_chk_scan_dir` `` | `` `fs_chk_mark_entries` `` |
| `docs/notes/sub_rS1.md` line 29 | `` `sd_tmr_tpu1_init` + `isr_tpu1_tgia` `` | `` `sd_tmr_tpu4_init` + `isr_tpu4_tgia4_tick` `` |
| `docs/notes/sub_rS1.md` line 29 | `CSD/CID decode` | `CSD decode, CID check` |

Wrong names in `annotations/sub/sub_sd.tsv` that came up on the way:

| Address | Column | Old | New | Evidence |
|---|---|---|---|---|
| ffe5d1b4 | name, type | `fs_strlen2`, `uint fs_strlen2(char *s)` | `fs_atoi`, `int fs_atoi(char *s)` | the loop does R = R*10 + c - 0x30 (ffe5d1be–ffe5d1c4). The row is C and wrong. New comment: "decimal string to integer (value*10 + c - 0x30, no sign); used for the ~N short-name tail" |
| ffe5c357 | name, type | `sjis_str_to_ucs2be`, `void sjis_str_to_ucs2be(uchar *src, uchar *dst, uchar *has_dbcs)` | `sjis_str_to_ucs2le`, `int sjis_str_to_ucs2le(uchar *src, uchar *dst, uchar *has_dbcs)` | `sjis_to_ucs2` returns byte-swapped values (ASCII << 8) and the high byte is stored first (ffe5c395), so the output is little-endian; returns the length or -0x63 |
| ffe4d637 | name, type | `fs_dir_create_entry` | `fs_dir_find_root` | it is the FAT12/16 fixed-root twin of `fs_dir_find`: it scans vol+0x0A root entries with `fs_read_root_sector`, and its mode byte selects 0 find, 1 create, 2 delete, 3 check for room, as in `fs_dir_find` |

If the last rename is accepted, `fs_dir_create_entry_locked` (ffe4d5df) should become `fs_dir_find_root_locked`, and these rows mention the old name: `sub_rS1.tsv` ffe48435, ffe4d5df, ffe4f4ac, ffe503ca; `sub_vSE.tsv` line 35; `sub_rS1.md` lines 23 and 35. I left them unchanged so that the tables stay consistent until then.

## New open questions

- `disp_rx_p2_f3_1b` (0xB332): what the F3 1B frame pair is for was not traced here.
