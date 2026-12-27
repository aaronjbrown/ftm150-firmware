# QSD: SD card and file system names (SUB)

Scope: the 71 rows tagged I in `annotations/sub/sub_sd.tsv` (47) and `annotations/sub/sub_rS7.tsv` (24). Sources: SUB V01.02 decompilation, disassembly and ROM data, `sub_sd_writer.md`, `sub_core.md`, `open_OB.md`, `open_OC.md`, `open_OK.md`, `open_QS1.md`, `open_QS2.md` and writeup 07. No Ghidra run. Whether the backup reports a full card, and whether the recorder and append paths can start, is left to job OM.

## Counts

| Table | I at start | Promoted to C | Left I |
|---|---|---|---|
| `sub_sd.tsv` | 47 | 47 | 0 |
| `sub_rS7.tsv` | 24 | 22 | 2 |
| Total | 71 | 69 | 2 |

Of the 71 rows, 17 were renamed (9 functions, 8 SCIFA registers). Two more functions that were already C had wrong names and are renamed too.

## 1. Renames

| Address | Old | New | Evidence |
|---|---|---|---|
| ffe4d383 | `fs_is_cluster_last_sector` | `fs_is_cluster_first_sector` | tests (sector + 1 - data start) % sectors per cluster == 1 (`CMP #1` at ffe4d3ba): the first sector, the opposite of the old name |
| ffe45137 | `fs_dirent_update` | `fs_file_sync_readers` | writes nothing to the card; copies first cluster, size and a stale flag to other FILE slots open "r" on the same path. The directory entry is written by `fs_file_update_dirent` (ffe4554a) |
| ffe4dc08 | `fs_dir_find` | `fs_dir_access` | op byte on the stack: 0 find, 1 create, 2 delete, 3 find room |
| ffe4d637 | `fs_dir_create_entry` | `fs_dir_access_root` | the same four ops, in R4, on the fixed FAT12/16 root directory; op 0 at ffe449d6, ffe484a8, ffe4873b, ffe5a5dd |
| ffe44757 | `fs_fopen_lookup` | `fs_fopen_open_entry` | also creates and truncates: ops 3, 2 and 1 at ffe44f64, ffe44fc8, ffe45089 |
| ffe44271 | `fs_journal_begin` | `fs_journal_lock` | the body only returns 0; the log is written by `fs_journal_log_op` (ffe5490a) |
| ffe4427c | `fs_journal_end` | `fs_journal_unlock` | the body only returns 0; the log is cleared by `fs_journal_clear_slot` (ffe54a23) |
| ffe5750c | `fs_count_free_clusters` | `fs_free_space_core` | returns free bytes as hi (4 GiB units) and lo, like `fs_total_space_core` |
| ffe69ad9 | `sd_job_queue_compact` | `sd_compact_jobs_start` | does not compact the job queue; it queues op 0x5A slots and starts `sd_compact_start` (ffe69b10, ffe69c52) |
| ffe5d1b4 (was C) | `fs_strlen2` | `fs_atoi` | R = R*10 + c - 0x30 (ffe5d1be-ffe5d1c7); proposed by `open_QS1.md`, checked here |
| ffe5c357 (was C) | `sjis_str_to_ucs2be` | `sjis_str_to_ucs2le` | stores the high byte of a byte-swapped unit first (ffe5c395); proposed by `open_QS1.md`, checked here |
| d0040, d0042, d0044, d0046, d0048, d004a, d0052 | `SCIFA10_SCSMR`, `_SCBRR`, `_SCSCR`, `_SCFTDR`, `_SCFSR`, `_SCFRDR`, `_SCLSR` | `SCIFA10_SMR`, `_BRR`, `_SCR`, `_FTDR`, `_FSR`, `_FRDR`, `_LSR` | bit use in the SCIFA10 driver fits each register; the extra SC prefix is the SuperH spelling |
| d0054 (stays I) | `SCIFA10_DL` | `SCIFA10_SEMR` | byte write of 0 at ffe42225 |

`open_QS1.md` is right that ffe4d637 is the fixed-root twin of ffe4dc08, and proposes `fs_dir_find_root`. I used `fs_dir_access_root` because the function also creates and deletes entries, and renamed its twin the same way. `open_QS2.md` proposes nothing for the two tables of this job.

## 2. Corrections to rows that were already C

| Address | Correction |
|---|---|
| ffe4d2cb, ffe4d300 | return -1/0 and -2/0 |
| ffe4d326 | takes a second argument and returns it; this is how fopen, opendir and readdir return a pointer |
| ffe4440c | returns the FILE pointer |
| ffe699ee | formats first and unmounts after; the comment had the reverse order |
| ffe61654 | ACMD41 argument is (OCR & 0xFF8000) + 0x41000000, so S18R is requested |

Prototypes were also fixed on several promoted rows, e.g. `fs_mkdir_core(path, work)` and `fs_make_short_name`, which returns the "LFN needed" flag.

## 3. Format does not write a boot sector

**Verdict:** C. **Evidence.** `fs_format_core` (ffe57b5e) reads and rewrites sector vol+6, which is the first FAT sector, keeping its first 3, 4 or 12 bytes for FAT12, FAT16 or FAT32. It then clears both FATs and the root directory and writes FSInfo. It checks that the volume is mounted (ffe57b7b) and returns -0xD for any other type (ffe57c10). So op 0x50 is a quick format of a card that already has a supported file system; it cannot turn an exFAT card into FAT32.

## 4. The second FAT is not updated in normal use

**Verdict:** C from code, not tested on a card. **Evidence.** The cache write-back copies a FAT sector to FAT2 only if there are two FATs and the cache line is one sector long (ffe4b133-ffe4b141, ffe4a8fc). Drive I: is set up with five sectors per line (ffe6139f). In live code only the format writes FAT2; the FAT copy functions ffe4d06e and ffe4d226 are never called (open_G2.md). After normal writes FAT1 and FAT2 can therefore differ, and a PC check of the card may report that.

## 5. The LMREPAIR journal runs

**Verdict:** C. **Evidence.** `sd_index_rebuild` calls `fs_repair_journal_setup` (ffe66c97), which sets vol+0x6C bit 4 (ffe54277, ffe54397). The modifying calls test that bit and then log and clear records. What never runs is `sd_repair_journal_reset`.

## 6. Dormant code

- `sd_cmd11_voltage_switch` and the UHS branch of `sd_set_high_speed` need card+0x2C0 bit 2, which is never set (see `open_QS1.md` section 4).
- `ucs2_stricmp` is reached only when FILE+0x44D is 1; its only writer is fs_fopen_ucs2_inner (ffe48e6d), which is never called (open_G2.md).
- `sd_compact_jobs_start` looks for op 0x5A in the table at 0x22F1C. The only writer found is `sd_job_tables_init`, which copies a ROM template with op 0 in every slot (FFE37384). **I**: a write through a computed pointer is not excluded.

## 7. `sd_rec_job_start` sets an undefined attribute

**Verdict:** C from code. **Evidence.** The attribute passed to `fs_chmod` for `I:\RECBACKUP` is a stack word that is read at ffe6a92b and never written, OR 3. The result is ignored, so the effect is limited to the attributes of that temporary file.

## Rows left I

| Row | Reason |
|---|---|
| 80000 `SYSTEM_MDMONR` | SUB never accesses the register. The only reference is the initial stack pointer, 0x80000 = end of RAM (ffe00000). The row could be dropped |
| d0054 `SCIFA10_SEMR` | the only access writes 0, so the use does not identify the register. Missing: the SCIFA register table of the hardware manual |

## Proposed edits elsewhere

Replace the old name with the new one everywhere in the given column. `functions.tsv` follows on rebuild. No old name occurs in `ghidra_scripts`, `tools` or `firmware.lock`.

| Table | Address | Column | Old text | New text |
|---|---|---|---|---|
| `sub_rS1.tsv` | ffe441f7 | comment | `fs_fopen_lookup` | `fs_fopen_open_entry` |
| `sub_rS1.tsv` | ffe44202 | comment | `fs_fopen_lookup` | `fs_fopen_open_entry` |
| `sub_rS1.tsv` | ffe44287 | comment | `fs_journal_begin` | `fs_journal_lock` |
| `sub_rS1.tsv` | ffe44287 | comment | `fs_journal_end` | `fs_journal_unlock` |
| `sub_rS1.tsv` | ffe48435 | comment | `fs_dir_create_entry` | `fs_dir_access_root` |
| `sub_rS1.tsv` | ffe48435 | comment | `fs_dir_find` | `fs_dir_access` |
| `sub_rS1.tsv` | ffe4d5df | name | `fs_dir_create_entry_locked` | `fs_dir_access_root_locked` |
| `sub_rS1.tsv` | ffe4d5df | comment | `fs_dir_create_entry` | `fs_dir_access_root` |
| `sub_rS1.tsv` | ffe4db9a | name | `fs_dir_find_locked` | `fs_dir_access_locked` |
| `sub_rS1.tsv` | ffe4db9a | comment | `fs_dir_find` | `fs_dir_access` |
| `sub_rS1.tsv` | ffe4ed39 | comment | `fs_fopen_lookup` | `fs_fopen_open_entry` |
| `sub_rS1.tsv` | ffe4f4ac | comment | `fs_dir_create_entry` | `fs_dir_access_root` |
| `sub_rS1.tsv` | ffe4f692 | comment | `fs_dir_find` | `fs_dir_access` |
| `sub_rS1.tsv` | ffe503ca | comment | `fs_dir_create_entry` | `fs_dir_access_root` |
| `sub_rS1.tsv` | ffe55c4c | comment | `fs_dir_find_locked` | `fs_dir_access_locked` |
| `sub_rS1.tsv` | ffe57458 | comment | `fs_count_free_clusters` | `fs_free_space_core` |
| `sub_rS1.tsv` | ffe5a3ca | comment | `fs_dir_find` | `fs_dir_access` |
| `sub_rS2.tsv` | ffe69ce0 | comment | `sd_job_queue_compact` | `sd_compact_jobs_start` |
| `sub_vSC.tsv` | 22f1c | comment | `sd_job_queue_compact` | `sd_compact_jobs_start` |
| `sub_vSC.tsv` | 22fac | comment | `sd_job_queue_compact` | `sd_compact_jobs_start` |
| `sub_vSC.tsv` | 22fae | comment | `sd_job_queue_compact` | `sd_compact_jobs_start` |
| `sub_vSC.tsv` | e3ea | comment | `sd_job_queue_compact` | `sd_compact_jobs_start` |
| `sub_vSE.tsv` | ffe8fb82 | comment | `fs_dir_create_entry` | `fs_dir_access_root` |
| `sub_vSE.tsv` | ffe8fb8a | comment | `fs_dir_find` | `fs_dir_access` |

Other text:

| File | Old text | New text |
|---|---|---|
| `annotations/sub/sub_rS1.tsv` ffe57b5e | `rewrites boot-sector tail by FAT type` | `clears the first FAT sector after its reserved entries by FAT type (no boot sector is written)` |
| `annotations/sub/sub_rS1.tsv` ffe57f7e | `journal_begin, fs_journal_update_fsinfo, journal_end` | `fs_journal_lock, fs_journal_update_fsinfo, fs_journal_unlock` |
| `docs/notes/sub_rS1.md` lines 23 and 35 | `fs_dir_find_locked`, `fs_dir_create_entry_locked`, `fs_dir_find`, `fs_dir_create_entry` | `fs_dir_access_locked`, `fs_dir_access_root_locked`, `fs_dir_access`, `fs_dir_access_root`; line 35 should say that both take an op (find, create, delete, find room) and differ only in the kind of directory |
| `docs/notes/open_QS1.md` line 44 | `fs_fopen_lookup` | `fs_fopen_open_entry` |
| `AGENTS.md` line 25 | ``an `LMREPAIR` metadata journal that never runs`` | ``an `LMREPAIR` metadata journal, set up on every index rebuild`` |
| `docs/notes/sub_sd_writer.md` line 319 | `CMD55+ACMD41 arg 0x40FF8000` | `CMD55+ACMD41 arg 0x41000000 + OCR bits` |

## New open questions

- Does a card written by the radio show different FAT1 and FAT2? Compare the two FATs in an image of a used card.
- Does anything write op 0x5A into the table at 0x22F1C?
