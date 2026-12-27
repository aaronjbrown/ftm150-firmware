# G2: uncalled file-system code in SUB, `ffe48ca9`–`ffe4d2bc`

Scope: the 26 uncalled SUB functions in this range (question 27). Sources: SUB V01.02 disassembly and decompilation, the live twins of these functions, `sub_rS1.md`, `open_QSD.md`, `open_QS1.md`. No Ghidra run. Names: `annotations/sub/sub_gG2.tsv`.

## What the code is

- **Two unused parts of the file-system library.** The first is a UCS-2 (Unicode path) version of fopen, rename and remove. The second is a disk check and repair, with two helpers for the second FAT. The rest is two small wrappers. **C**
- **What it says about the product.** The library can take Unicode path names, but the radio opens, renames and removes files only through the Shift-JIS functions (**C**). Of the disk check it uses only the parts that the LMREPAIR replay needs, `fs_chk_fix_dirent` and `fs_chk_count_chain` (**C**). This looks like a general library, bought or reused, with only part of it in use (**I**).
- **No live path.** The bundle shows no call from live code and no reference to the entry points `ffe48ca9`, `ffe49a38`, `ffe4a18a`, `ffe4a672`, `ffe4cc34`, `ffe4d02f`, `ffe4d06e` and `ffe4d226`. `ffe4b065` is called by `ffe613d7`, which is itself uncalled. **C**

## Counts

26 functions named, all C. Two RAM globals named, both C. None left unnamed.

## 1. UCS-2 file functions

| Dead function | Live Shift-JIS twin |
|---|---|
| `fs_fopen_ucs2` ffe48ca9, `_inner` ffe48ce3, `_core` ffe48fc4, `_open_entry` ffe4903f | `fs_fopen` ffe443d2, ffe4440c, ffe446dc, ffe44757 |
| `fs_rename_ucs2` ffe49a38, `_inner` ffe49a72, `_core` ffe49c81, `_do` ffe49d77 | `fs_rename` ffe480db, ffe48115, ffe4833f, ffe48435 |
| `fs_remove_ucs2` ffe4a18a, `_inner` ffe4a1c0, `_core` ffe4a329 | `fs_remove` ffe4880c, ffe48842, ffe489a7 |

- The layers and the journal use follow the twins. The UCS-2 forms use their own path checks and the directory functions `ffe50bd5` and `ffe51061` (another job's range). The fopen mode stays an 8-bit string. **C**
- **FILE+0x44D is the "path is UCS-2" flag.** `fs_fopen_ucs2_inner` sets it to 1 (ffe48e6d), the only write with that offset in the disassembly. `fs_file_sync_readers` tests it (ffe45162) to choose between `ucs2_stricmp` and `fs_path_iequal`. As `fs_fopen_ucs2` is never called, the flag stays 0 and the UCS-2 branch never runs. **C**

## 2. Disk check and repair

| Step | Check only | Repair |
|---|---|---|
| whole volume | `fs_chk_scan_volume` ffe4d02f | none in the image |
| FAT12/16 root | `fs_chk_scan_root` ffe4ba7f | `fs_chk_repair_root` ffe4cc34 |
| directory tree | `fs_chk_scan_dir_tree` ffe4bd9f | `fs_chk_repair_dir_tree` ffe4c806 |
| subdirectory entry | `fs_chk_scan_subdir_dirent` ffe4c15b | `fs_chk_fix_subdir_dirent` ffe4b7cc |
| file entry | `fs_chk_scan_file_dirent` ffe4c292 | `fs_chk_fix_dirent` ffe4c535 (live) |
| cluster chain | `fs_chk_follow_chain` ffe4c3ff | `fs_chk_count_chain` ffe4b3c3 (live) |

- The check is weak. `fs_chk_follow_chain` returns 0 for a good chain, a free or bad entry and a loop alike (ffe4c52c), and the check never compares a normal file's size with its chain. **C**
- Results go to counters that nothing reads: `g_fs_chk_subdir_errors` (0x20968) for subdirectories and `g_fs_repair_count` (0x2096C) for files. **C**
- A subdirectory without `.` and `..` gives -0x9C, which ends the whole run at the first such directory, in the repair as well. **C**
- `fs_chk_fix_subdir_dirent` writes 0 to FAT entry 0 when it deletes an entry whose first cluster is 0 (ffe4b99c–ffe4b9ae). That entry is reserved, so this is a bug, without effect because the code is dead. **C**
- `fs_chk_fix_dirent` and `fs_chk_scan_file_dirent` test for a result of -0x98 (ffe4c313, ffe4c5db, ffe4c6c5). I found no instruction that loads that value as a result, so these branches look unreachable. **I**

## 3. Second FAT

- `fs_fat_copy` (ffe4d226) copies FAT1 to FAT2 or back, and `fs_fat2_init_empty` (ffe4d06e) writes an empty FAT2. `fs_set_fat_cache_1sect` (ffe4a672) sets up the FAT cache with one sector per line, the only setting with which the write-back also updates FAT2 (ffe4b133–ffe4b141). None of them is called. **C**
- So the library has two ways to keep FAT2 current, and the radio uses neither. This supports `open_QSD.md` §4: after normal writes FAT2 is out of date. **C** from code, not tested on a card.

## 4. New RAM names

| Address | Name | Use |
|---|---|---|
| 20768 | `g_fs_fat_copy_buf` (512 bytes) | sector buffer of `fs_fat_copy` only |
| 20968 | `g_fs_chk_subdir_errors` | counted in dead code only, never read |

## Proposed edits elsewhere

| File | Row or line | Old text | New text |
|---|---|---|---|
| `annotations/sub/sub_sd.tsv` | ffe52269 | `only caller fs_file_sync_readers (ffe4517e)` | `only live caller fs_file_sync_readers (ffe4517e), in a branch that never runs because FILE+0x44D is set only by uncalled fs_fopen_ucs2_inner (ffe48e6d); the other callers are uncalled UCS-2 file functions` |
| `annotations/sub/sub_vSC.tsv` | 20970 | `three places in undisassembled code (ffe4b887, ffe4b914, ffe4b9d2)` | `three places in uncalled fs_chk_fix_subdir_dirent (ffe4b887, ffe4b914, ffe4b9d2)` |
| `annotations/sub/sub_rS1.tsv` | ffe4b5a7 | `Only call: fs_chk_fix_dirent ffe4c59a` | `Only call from live code: fs_chk_fix_dirent ffe4c59a` |
| `annotations/sub/sub_rS1.tsv` | ffe4b5a7 | `so this never runs` | `so this never runs. The other calls are in uncalled code: fs_chk_fix_subdir_dirent, fs_chk_repair_dir_tree (ffe4c9c6), fs_chk_repair_root (ffe4cebe), mostly with byte 0xE5` |
| `annotations/sub/sub_rS1.tsv` | ffe4b3c3 | `from fs_chk_fix_dirent` | `from fs_chk_fix_dirent and uncalled fs_chk_scan_file_dirent` |
| `annotations/sub/sub_rS1.tsv` | 2096c | `number of directory-entry fixes made by fs_chk_fix_dirent during LMREPAIR replay` | `number of file-entry faults found by fs_chk_fix_dirent and fs_chk_count_chain (ffe4b544) during LMREPAIR replay; never read` |
| `annotations/sub/sub_rS1.tsv` | ffe4ed39 | `called by fs_fopen_open_entry and fs_mkdir_core` | `called by fs_fopen_open_entry and fs_mkdir_core, and by uncalled fs_fopen_ucs2_open_entry and ffe5aed1` |
| `docs/notes/open_QSD.md` | line 53 | `Only the format writes FAT2.` | `In live code only the format writes FAT2; the FAT copy functions ffe4d06e and ffe4d226 are never called (open_G2.md).` |
| `docs/notes/open_QSD.md` | line 62 | `I found no writer of that byte.` | `its only writer is fs_fopen_ucs2_inner (ffe48e6d), which is never called (open_G2.md).` |
| `docs/notes/open_QS1.md` | line 63 | `and the only caller` | `and its only live caller` |
| `docs/writeup/07-sd-and-backup.md` | line 72 | `Only a format writes both.` | `Only a format writes both; the library's own FAT copy function (SUB ffe4d226) is never called.` |

`docs/open-questions.md` question 27 can drop this range from its unknown part.

## New open questions

None that matter for the running firmware.
