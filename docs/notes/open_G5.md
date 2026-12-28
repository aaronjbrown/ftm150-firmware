# G5: the largest uncalled block in SUB, `ffe5d38b`–`ffe60ffe`

Scope: the 18 uncalled functions between SUB ffe5d38b and ffe60ffe (15.5 KB). Sources: SUB V01.02 decompilation, disassembly and ROM data, `sub_rS1.md`, `open_QSD.md`. No Ghidra run. Names: `annotations/sub/sub_gG5.tsv`.

## 1. What the block is

**Verdict:** C. The block is an unused part of the SUB file system library: three file operations that work on whole clusters by relinking the FAT, each in a Shift-JIS and a UCS-2 path form. Each form has the three layers of the live calls (`fs_rename`, `fs_rename_core`, `fs_rename_do`): API entry with the library lock, argument checks, worker.

| Operation | Shift-JIS | UCS-2 | Effect |
|---|---|---|---|
| `fs_split_file` | ffe5d38b, ffe5d3d3, ffe5d578 | ffe5f146, ffe5f18e, ffe5f349 | cuts a file at a byte offset; the tail becomes a new file. At most one cluster is copied (ffe5dd41–ffe5dda7) |
| `fs_insert_clusters` | ffe5de16, ffe5de55, ffe5df61 | ffe5fc3b, ffe5fc7a, ffe5fd8a | makes room of N clusters inside or in front of a file |
| `fs_concat_file` | ffe5e7fb, ffe5e843, ffe5ea10 | ffe6064e, ffe60696, ffe60875 | appends one file to another and removes the second name; no data is copied |

- **C** The two forms are the same code. A line-by-line comparison of the decompiled workers differs only in the path walk, the name compare and the directory access calls, and each pair returns the same set of error constants.
- **C** Nothing reaches the block: the addresses of the six API entries do not occur as a data word anywhere in the flash image, and `functions.tsv` lists no caller.
- **I** Such calls suit a recorder or camera that edits large files on the card (cut, join, reserve header space). The FTM-150 records voice, but no code of the radio uses them, so this is most likely the stock library linked in whole, not a removed radio feature. No string or table in the block names a feature.

## 2. How the results are reported

The operations work on cluster boundaries, so the caller must handle some bytes itself (**C**):

- **Split:** if the offset is inside a cluster, the new file starts with a copy of that whole cluster. The function returns offset % cluster size through its fourth argument (ffe5dc63–ffe5dc7a): the leading bytes of the new file that still belong to the first one.
- **Concat:** the first file is rounded up to a full cluster. The third argument receives its old size (ffe5f104–ffe5f10b), the fourth the number of unused bytes up to the start of the appended data (ffe5f10d–ffe5f133).
- **Insert:** returns the number of clusters inserted. If the card fills up, the clusters found so far stay in the file, errno is -0xB and the smaller number is returned (ffe5e4e2–ffe5e520, ffe5e6ed–ffe5e747). The new clusters keep their old content.

## 3. No journal

**C** None of the 18 functions calls a journal function or tests vol+0x6C, unlike the live rename, remove, mkdir, rmdir and chmod. The split shortens the old file (ffe5dc3b) before it creates the entry for the tail (ffe5ddd1, ffe5ddf3), so a failure between the two loses the tail. This has no effect on the radio, because the code never runs.

## 4. RAM

The block uses only cells that already have names: `g_fs_volume_list` 0x2097C, `g_fs_file_table` 0x20974, `g_fs_nfiles` 0xE398, and errno 0x20980 through `fs_set_errno`. All have live readers and writers, so no RAM statement changes and there is no `global` row.

## Counts

18 functions in the list, 18 named, all C. No globals added.

## Proposed edits elsewhere

| File | Old text | New text |
|---|---|---|
| `annotations/sub/sub_sd.tsv` ffe52269 | `only caller fs_file_sync_readers (ffe4517e)` | `only live caller fs_file_sync_readers (ffe4517e); the uncalled UCS-2 path functions (e.g. ffe5f349) use it to compare open-file paths` |
| `docs/notes/open_QSD.md` line 62 | ``I found no writer of that byte.`` | ``its only writer is ffe48e6d in ffe48ce3, part of an uncalled UCS-2 open call (ffe48ca9), so it stays 0 when the firmware runs.`` |
| `annotations/sub/sub_rS1.tsv` ffe45515 | `called by fs_fwrite_core, fs_file_flush, fs_file_flush_close` | `live callers include fs_fwrite_core, fs_file_flush, fs_file_flush_close; also the uncalled fs_split_file and fs_insert_clusters workers` |
| `annotations/sub/sub_rS1.tsv` ffe4d5df | `used by mkdir/remove/stat/chmod/rmdir` | `used by mkdir/remove/stat/chmod/rmdir and by the uncalled fs_split_file and fs_insert_clusters workers` |
| `docs/writeup/07-sd-and-backup.md` section 7.5, table | (new row after `locks`) | ``\| unused calls \| the library also contains split, insert-clusters and concatenate calls, each in a Shift-JIS and a UCS-2 path form (SUB ffe5d38b–ffe60ffe); nothing calls them ([open_G5](../notes/open_G5.md)) \| **C** \|`` |

For question 27 in `docs/open-questions.md`: the 15 KB gap it names is this block.

## Naming note

UCS-2 forms take the suffix `_ucs2` on the operation (`fs_split_file_ucs2`, `fs_split_file_ucs2_core`, `fs_split_file_ucs2_do`). If the jobs for ffe48ca9–ffe5b993 chose another suffix, make them the same.

## New open questions

None.
