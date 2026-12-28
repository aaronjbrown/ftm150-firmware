# G4: the UCS-2 half of the SUB file system library, `ffe580ac`–`ffe5d29c`

Scope: the 46 uncalled SUB functions listed for job G4 between ffe580ac and ffe5d29c (about 12 KB). Sources: SUB V01.02 decompilation, disassembly and ROM data, `open_QSD.md`, `open_G2.md`, `open_G5.md`, `sub_gG2.tsv`, `sub_gG3.tsv`. No Ghidra run. Names: `annotations/sub/sub_gG4.tsv`.

## 1. What the block is

**Verdict:** C for the code, I for the reason. The library has every path call twice: once for Shift-JIS paths, which the radio uses, and once for UCS-2 paths. This block is the UCS-2 set for 11 operations, plus 11 string helpers. The other UCS-2 calls are in the ranges of G2 (open, rename, remove), G3 (path and directory helpers, attach drive, journal set-up) and G5 (split, insert, concatenate).

| UCS-2 call | Entry | Shift-JIS twin | Twin live? |
|---|---|---|---|
| `fs_move_ucs2` | ffe580ac | `fs_move` ffe55258 | no |
| `fs_stat_ucs2` | ffe58a23 | `fs_stat` ffe55b6d | yes |
| `fs_chmod_ucs2` | ffe58cd4 | `fs_chmod` ffe55df2 | yes |
| `fs_get_attr_ucs2` | ffe591b4 | `fs_get_attr` ffe565fe | no |
| `fs_set_mtime_ucs2` | ffe591dd | `fs_set_mtime` ffe5679a | no |
| `fs_get_mtime_ucs2` | ffe593b7 | `fs_get_mtime` ffe56ac6 | no |
| `fs_get_total_space_ucs2`, `fs_get_free_space_ucs2` | ffe593ff, ffe594c9 | ffe5725d, ffe5741a | yes |
| `fs_format_ucs2`, `fs_journal_finish_ucs2` | ffe595bd, ffe5967a | `fs_format` ffe57aaa, `fs_journal_finish_locked` ffe57f48 | yes, no |
| `fs_mkdir_ucs2`, `fs_rmdir_ucs2` | ffe5ad32, ffe5b2a6 | ffe59690, ffe59d14 | yes |
| `fs_opendir_ucs2`, `fs_readdir_ucs2` | ffe5b75e, ffe5bcf7 | ffe5a195, ffe5a780 | yes |

- **C** Many entry pairs (move, stat, chmod, mkdir, rmdir, opendir) are the same instruction for instruction, apart from branch targets. The workers differ in the path walk, the name compare and the directory access calls.
- **C** Three helpers are not UCS-2 code: `fs_atoi_copy2` (ffe5d028) and `fs_itoa_copy2` (ffe5d0a1) repeat the live `fs_atoi` and `fs_itoa` exactly, and `fs_stricmp_sjis` (ffe5d107) is a simpler `fs_path_iequal`.
- **I** This is most likely a stock library linked in whole. No string, table or register in the block points to a removed radio feature.

## 2. The UCS-2 calls look unfinished on this little-endian CPU

These points are **C** from the code, not run. They have no effect on the radio, because nothing calls the functions.

- **Byte order:** path arguments are native units and are stored low byte first (`ucs2_strcpy_le`, ffe5d261). `fs_readdir_ucs2` returns names high byte first (`ucs2_copy_unit_swapped`, ffe5c1c9–ffe5c1d7). A name it returns cannot be used in a path without swapping its bytes.
- **Case:** `ucs2_stricmp` folds byte-swapped units (`ucs2_upcase` tests 0x6100–0x7A00 for a–z), but the open-file checks of chmod and move give it, or `ucs2_strnicmp`, low-byte-first paths. ASCII letters are then compared with case, so an open file named in another case is not noticed. `ucs2_stricmp_ascii` (ffe5ce82) folds the native order but has no caller.
- **Drive list:** opened on `/`, `fs_readdir_ucs2_core` writes the drive as plain chars, `X:` and NUL (ffe5be2d–ffe5be4c), into the UCS-2 name field.
- **Lost error:** `fs_readdir_ucs2_inner` sets errno 0 after the read (ffe5bd83), so an unconvertible name (-0x46) looks like the end of the directory. `fs_rmdir_ucs2_inner` takes the same 0 as "empty" and goes on to delete.
- **Journal record left behind:** `fs_move_ucs2_do` logs the operation (ffe587a0) before it tests whether the target exists (-2, ffe587f9, ffe58830), and `fs_move_ucs2_inner` clears the record only on success. `fs_move_do` tests first (ffe5589f, ffe558d6) and logs after (ffe5594e).

## 3. Corrections to live names

| Address | Row now | Finding |
|---|---|---|
| ffe4ed39 | `fs_stub_ffe4ed39`, C, "empty function" | **Wrong.** It takes an attribute byte and a mask, and returns 0 if (attr & mask) == mask, else -0x63 (ffe4ed43–ffe4ed4c). `fs_fopen_open_entry` (ffe449fd, ffe44a7e, ffe44b3b, ffe44bbb) and `fs_mkdir_core` (ffe59916, ffe599af) call it with mask 0x10 to test for a directory |
| ffe59f1f | `fs_rmdir_core`, C, "checks the directory is empty" | **Wrong.** It calls no directory-read function. `fs_rmdir_inner` (ffe59d4a) makes that test with `fs_readdir_locked` and returns -0x14 |

## 4. RAM and ROM

The block uses only RAM cells that have names and live users: `g_fs_volume_list`, `g_fs_file_table`, `g_fs_dir_table`, `g_fs_nfiles`, `g_fs_ndirs` and errno. No "no reader" or "no writer" statement about them changes. References from `fs_readdir_ucs2_core` to 0x1418–0x142E (`g_link_tx_ring`) are offsets in the work area, not RAM addresses. One ROM string is new: `g_fs_drive_colon_ucs2_str` (ffe8fbe8).

FILE+0x44D marks a file opened by a UCS-2 path; its only writer is ffe48e6d in the uncalled `fs_fopen_ucs2_inner`. This confirms G2 and G5.

## Counts

46 functions in the list, 46 named, all C. 1 ROM string named (C). No RAM globals added.

## Proposed edits elsewhere

| File | Row or line | Old text | New text |
|---|---|---|---|
| `annotations/sub/sub_rS1.tsv` | ffe4ed39, name | `fs_stub_ffe4ed39` | `fs_attr_check_bits` |
| `annotations/sub/sub_rS1.tsv` | ffe4ed39, type | (empty) | `int fs_attr_check_bits(uchar attr, uchar mask)` |
| `annotations/sub/sub_rS1.tsv` | ffe4ed39, comment | `empty function; called by fs_fopen_open_entry and fs_mkdir_core` | `returns 0 if every bit of mask is set in attr, else -0x63 (ffe4ed43-ffe4ed4c); fs_fopen_open_entry and fs_mkdir_core call it with mask 0x10 to test for a directory, as do the uncalled fs_fopen_ucs2_open_entry and fs_mkdir_ucs2_core. Not an empty stub, as an older row said` |
| `annotations/sub/sub_rS1.tsv` | ffe59f1f, comment | `walks path, checks the directory is empty, journals` | `walks path (the empty test is in fs_rmdir_inner), journals` |

`open_G2.md` proposes a smaller edit of the same ffe4ed39 comment; the one here replaces it. `docs/notes/open_QSD.md` (its table row for ffe4ed39) needs no change. For the ffe52269 and FILE+0x44D statements, use the edits in `open_G2.md`.

For question 27 in `docs/open-questions.md`: the gaps from ffe580ac to ffe5d29c hold the unused UCS-2 calls and string helpers above.

## Rows left I

None. The reason why the block is present (section 1) is I, and no name depends on it.

## New open questions

None that matter for the running firmware.
