# G3: unused file-system code, SUB ffe50b7d–ffe57f7d

Scope: the 42 uncalled SUB functions of job G3 (about 10.6 KB). Sources: SUB V01.02 disassembly, decompiled code and ROM data, and the names of the live twins in `sub_sd.tsv` and `sub_rS1.tsv`. No Ghidra run. All addresses are SUB.

## What this code is

It is the part of the FAT library that this product does not use. The library was linked as whole object files, so unused calls stand between the live functions and use the same helpers, FILE structure and error codes. Nothing in it is specific to the radio, and it points to no removed radio feature. **C** for the content, **I** for the way it was linked.

| Part | Functions | Live counterpart |
|---|---|---|
| Directory and path core of the UCS-2 interface | `fs_dir_access_ucs2`, `fs_dir_access_root_ucs2`, their `_locked` wrappers, `fs_path_*_ucs2`, `fs_name_check_illegal_ucs2`, `ucs2_strnicmp`, and the helpers `fs_utoa_dec_pad`, `fs_str_to_sfn_strict`, `fs_sfn_equal_strict`, `fs_sfn_equal_sjis_strict` | the Shift-JIS functions of the same name; the upper layers of the UCS-2 interface are in `open_G2.md` and `open_G5.md` |
| Move between directories | `fs_move` ffe55258 with `_inner`, `_core`, `_do` | `fs_rename` ffe480db, which takes a bare new name and stays in one directory |
| Attributes and modify time, by path or by open file | `fs_get_attr`, `fs_fset_attr`, `fs_fget_attr`, `fs_set_mtime`, `fs_get_mtime`, `fs_fset_mtime`, `fs_fget_mtime`, `fs_tm_validate` | `fs_chmod` ffe55df2, `fs_stat` ffe55b6d |
| Setup and teardown | `fs_exit` ffe53966, `fs_detach_drive` ffe53c77, `fs_attach_drive_512`, `fs_attach_drive_ucs2`, `fs_repair_journal_setup_ucs2`, `fs_journal_finish_locked` | `fs_init` ffe535ca, `fs_attach_drive` ffe536ff |

## Counts

42 of 42 functions named, all C. 3 globals: 1 C, 2 I. No path from live code to any of the 42 was found.

## Findings

- **The UCS-2 interface makes different short names.** A new entry gets its index in the directory as 8 digits plus the extension `CEN`, for example `00000012.CEN` (ffe50d81–ffe50d92, ffe5129d–ffe512c0). The live Shift-JIS code makes `NAME~1.EXT` aliases. The radio cannot write a `.CEN` name through this code, because it is dead. **C**
- **`CEN` is a lead to the vendor.** It may stand for the Japanese "Cente" FileSystem middleware, which would fit a library with Shift-JIS, drive letters and a journal. This rests on the three letters and general knowledge only; no string in the image names the vendor. **I**
- **The radio never sets a file time from a given value.** `fs_chmod_core` ffe55fa2 has two callers. The live `fs_chmod_inner` passes no time (R3 = 0 at ffe55f20 and ffe55f38); only the uncalled `fs_set_mtime_inner` does (ffe568f3, ffe5690a). The other call of `fs_dirent_set_mtime_locked` ffe56402, at ffe59199, is in the uncalled UCS-2 form ffe58e82. So that function and `fs_dirent_set_mtime` ffe5645c never run, although live code contains a call to them. File times on the card come only from the clock, through `fs_dirent_set_time` ffe4eaa5. **C**
- **There is no orderly shutdown of the library.** `fs_exit` and `fs_detach_drive` have no caller, and neither flushes the caches or unmounts. **C**
- **The per-volume device lock is switched off as well as empty.** `fs_exit`, `fs_dev_read` and `fs_dev_write` use the lock only if vol+0x60 is above 0 (ffe539ef, ffe4d4d0, ffe4d503, ffe4d561, ffe4d594). `fs_attach_drive` clears the structure, and no direct store to +0x60 was found in the file-system code. A write through a computed pointer is not excluded. **I**

## Faults in the dead code

These have no effect on the radio. They matter only to someone who reuses the code.

- `fs_move_do` does not refuse to move a directory into its own subtree, which would cut it off from the directory tree. **C** (no such check), **I** (effect)
- `fs_path_next_component_ucs2` accepts any ASCII character where a `\` is required (ffe51963–ffe5196e): the two byte tests are joined with AND, not OR. **C**
- `fs_path_validate_ucs2` tests only the low byte of the first three characters. **C**
- `fs_tm_validate` accepts years before 1980, which `fs_fset_mtime_core` then stores as 1980 (ffe56c4a). **C**

## Rows left I

| Row | Reason |
|---|---|
| ffe8fb94 `g_fs_sfn_template_root_ucs2`, ffe8fba1 `g_fs_sfn_template_ucs2` | the bytes (8 spaces + `CEN`) are certain, but nothing refers to either copy; which belongs to which function is reasoned from their order |

## Proposed edits elsewhere

| File | Row or line | Old text | New text |
|---|---|---|---|
| `annotations/sub/sub_rS1.tsv` | ffe55fa2 comment | `changes attributes via fs_dirent_set_attr_locked / fs_dirent_set_mtime_locked` | `changes attributes via fs_dirent_set_attr_locked (R2 not 0) and the modify time via fs_dirent_set_mtime_locked (R3 not 0). The live caller fs_chmod_inner passes R3 = 0; only the uncalled fs_set_mtime_inner passes a time` |
| `annotations/sub/sub_rS1.tsv` | ffe56402 comment | `cache-lock wrapper of fs_dirent_set_mtime` | `cache-lock wrapper of fs_dirent_set_mtime. Never runs: fs_chmod_core calls it only with a time, which only the uncalled fs_set_mtime_inner passes; the call at ffe59199 is in the uncalled ffe58e82` |
| `annotations/sub/sub_rS1.tsv` | ffe5645c comment | `and first cluster into an entry` | `and first cluster into an entry. Never runs, see fs_dirent_set_mtime_locked` |
| `annotations/sub/sub_vSC.tsv` | 5a25c comment | `scanned by fs_name_check_illegal` | `scanned by fs_name_check_illegal and its uncalled UCS-2 twin (ffe51aa8)` |
| `docs/writeup/07-sd-and-backup.md` | §7.5, first paragraph | `The vendor is unknown.` | `The vendor is unknown; unused code in the library gives new files the short-name extension CEN, which may be a hint (**I**, [open_G3](../notes/open_G3.md)).` |

No "no reader", "no writer" or "unused" statement about the RAM cells used here (0xE398, 0xE39A, 0x20974, 0x20978, 0x2097C, 0x5A25C) was found in the tables.

## New open question

- Which vendor made the FAT library? Compare the `.CEN` short names, the `LMREPAIR` file name and the error codes with the manual of the Cente FileSystem.
