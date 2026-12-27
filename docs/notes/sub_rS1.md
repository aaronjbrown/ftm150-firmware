# SUB range S1 (`ffe00000`–`ffe66fff`): subsystem map

*Source: SUB range S1, `ffe00000`–`ffe66fff`. Dated 2026-11-14. Cleaned copy of the workspace findings file.*

Names: `annotations/sub/sub_rS1.tsv` (program `sub`): 257 functions (209 C, 48 I) and 30 RAM globals.
Out of 258 `FUN_` entries in the range, one is left unnamed on purpose: `ffe661a1`, a bare `RTE` stub on vector 129,
which belongs to range S7. Tags: **C** = seen in code/data, **I** = inferred.

## Subsystem map

| Sub-range | Subsystem | Key functions | Globals / ROM tables |
|---|---|---|---|
| `ffe3c284`, `ffe3c760`, `ffe3f9d4` | **not code** (mis-detected functions) | `nonfunc_*` | glyph descriptors `FFE3C238..` (12 B: w, h, bitmap ptr) referenced from `FFE3E108..`; C-runtime section table `FFE3D930` {`FFE3DF40`,`FFE3F9D4`,`0x5A23C`} (I) |
| `ffe3fcbd` | C runtime | `rt_sbrk` (heap `0xE724`+0x400) | `g_heap_brk` 0x5A250 |
| `ffe3ff36`–`ffe4173e` | link (MAIN↔SUB) helpers | `link_init`, `link_byte_to_hex`, op-0x13 callbacks `link_cb_usb_upload_end/clear` | `0x2C3`, `0xF064`, `0xF068` |
| `ffe4203f`–`ffe4363b` | serial drivers | ports: 0 = SCI2 (already named), **1 = SCIFA10** (0xD0040, FIFO SCI), **2 = SCI6**, **3 = SCI1**. Each has set_format / tx_enable / tx_disable / rx_enable / rx_disable / tx_start / rxi / txi / tei / eri | config words `FFE2F33C..4E`; callbacks 0xF0DC..0xF0F8; vectors 104/105 (SCIFA10), 86/87 (SCI6), 60/61 (SCI1), 112 = `isr_groupal0` (GRPAL0 bit 8 TEI / bit 9 ERI of SCIFA10) |
| `ffe4366d`–`ffe43e3c` | CPU/board init | `sys_clock_init` (called from reset), `sys_module_stop_release`, `sys_port_init_regs`, `sys_extbus_init` (SYSCR0 + BSC CS1, so the external buffer `0x070E1000` is on CS1), `sys_pin_init_misc` | |
| `ffe43ed0`–`ffe440f2` | timebase and soft timers | `tmr_tpu0_init` (TGRA 59999), `isr_tpu0_tgia` (vec 135, then the scheduler `ffe71bbd`), `tmr_soft_register/reload/tick_task` | `g_tick_pending` 0xE396, `g_soft_timer_groups` 0xF100 |
| `ffe4417b`–`ffe4434d` | FS OS hooks | all lock, unlock and lock-create functions are stubs that return 0. `fs_get_time` copies a `struct tm` from `*[0x20764]` | `g_sys_time_ptr` 0x20764 |
| `ffe45515`–`ffe4804b` | FS file I/O internals | `fs_file_update_dirent`, `fs_fread_buffered`, `fs_fwrite_sectors`, `fs_fwrite_chunked` (32-cluster pieces), `fs_fset_cluster_map` (fast-seek map, used by SD helpers `ffe6c779`/`ffe6d0e0`) | FILE 0x468 B: +0x2C size, +0x23C path, +0x442 open mode (0 free, 0x01 read, 0x10 write, 0x20 append, + modes 0x11/0x21), +0x448.. cluster map |
| `ffe4833f`–`ffe489a7` | rename / remove cores | `fs_rename_core`/`fs_rename_do`, `fs_remove_core` (refuse open files via `fs_path_iequal`) | `g_fs_nfiles` 0xE398 |
| `ffe4b36d`–`ffe4c535` | **check/repair (chkdsk)** | `fs_chk_fix_dirent` (size vs. chain length, truncate/fix), `fs_chk_count_chain`, `fs_chk_mark_entries` | `g_fs_repair_count` 0x2096C |
| `ffe4d5df`–`ffe50a9e` | **directory search/create, 8.3 + LFN** | `fs_dir_access_locked`/`fs_dir_access_root_locked` wrap the existing `fs_dir_access` (ffe4dc08) and `fs_dir_access_root` (ffe4d637). Their callees confirm those roles: SFN compare (`fs_sfn_equal[_sjis]`), LFN match (`fs_lfn_match[_root]`), LFN slot build/write (`fs_lfn_build_slot`, `fs_dir_write_entries[_root]`, `fs_lfn_checksum`), `~N` tails (`fs_sfn_make_numeric_tail`), entry delete (`fs_dir_delete_entry[_root]`), directory growth (`fs_dir_add_cluster`), timestamps (`fs_dirent_set_time`, `fs_fattime_to_tm`), SJIS full-width upcase | |
| `ffe5334c`–`ffe53e45` | FAT chain helpers | `fs_fat_find_prev[_locked]`, `fs_fat32_find_prev`, `fs_fat_find_free_run2` (contiguous space for LMREPAIR), `fs_file_flush_sector_buf` | |
| `ffe544c9`–`ffe551bb` | **LMREPAIR journal** | `fs_journal_log_op`, `fs_journal_clear_slot`, `fs_journal_find_free_slot`, `fs_journal_read_sector`, `fs_journal_replay`, `fs_journal_fix_entry`, `fs_journal_fix_lfn`, `fs_journal_locate`, `fs_journal_finish`/`fs_journal_update_fsinfo` | vol+0x64 journal start sector, vol+0x68 sector count, vol+0x6C bit4 = on; work +0x100C path, +0x1630..32 phase/sector/slot |
| `ffe55c4c`–`ffe5645c` | stat / chmod cores | `fs_stat_core`, `fs_chmod_core`, `fs_dirent_set_attr`, `fs_dirent_set_mtime` | |
| `ffe56da1`–`ffe59f1f` | truncate, size, space, format, mkdir/rmdir cores | `fs_ftruncate_core`, `fs_fat12/16/32_count_free`, `fs_clusters_to_bytes64`, `fs_format_core` (quick format), `fs_mkdir_init_cluster`, `fs_rmdir_core` | |
| `ffe5a317`–`ffe5ace8` | opendir / readdir cores | `fs_opendir_core` (DIR 0x24C B, table [0x20978]), `fs_readdir_locked`, `fs_readdir_next_raw` | `g_fs_ndirs` 0xE39A |
| `ffe611d8`–`ffe64faa` | SD driver extras | `sd_tmr_tpu4_init` + `isr_tpu4_tgia4_tick` (vec 128, SD timeout tick 0x5A2C0), `sd_wait_ticks`, CSD decode, CID check, CMD6 high-speed / UHS switching, SDHI register setters, host-ops table `FFE37008` stubs (+0x10..+0x40) | `g_sd_ms_ticks` 0x5A2C0 |
| `ffe65171`–`ffe66312` | **front-panel inputs** (new subsystem) | `in_scan_task` (polled): reads S12AD0/1, debounces 11 keys (resistor ladders and port pins), 5-sample median filters on 2 ADC channels. 4 quadrature **encoders** on IRQ4/8/14/15 (vectors 68/72/78/79). `in_get_key0..10`, `enc0..3_read_delta`, `in_get_adc_filt0/1` are read by `link_build_reply`, so they go to MAIN | 0x921A..0x9233, 0xE39C..0xE3D0, 0x9236, 0x22E84 |
| `ffe6631a`–`ffe66470` | DAC / outputs from MAIN | DA1 (DADR1 0x88042) level set by MAIN through `link_handle_frame` (`dac_set_level_from_link`, 0..0x40 → 12-bit; probably backlight/dimmer, I). `io_set_outputs_from_link` drives port bits from a frame byte (I) | 0x22E88, 0xE3D4/6 |

## File system: what this pass adds (corrections and completions to sub_sd_writer.md)

- **`fs_dir_access` (ffe4dc08) and `fs_dir_access_root` (ffe4d637) are confirmed** from their callees. find = path walk with SFN/LFN
  compare and `~N` generation. create = writes LFN slots and the SFN, extends the directory by a zeroed cluster when full. **C**
- **No exFAT-specific code exists in this range.** Every cluster-count, free-count, find-prev and format routine
  branches only on FS type 0x0C / 0x10 / `' '` (FAT12/16/32). Other type bytes fall through to `return`. exFAT (`'@'`) is
  detected at mount (sub_sd_writer) but has no allocation, bitmap or up-case-table code here. **C** for this range. Whether
  an exFAT card is usable at all is **I** (probably not, and `fs_format` cannot convert it: it needs a mounted FAT volume. Only the uncalled `sd_fmt_card` ffe64188 writes a new file system, and only below 32 GiB).
- **LMREPAIR journal format** (`X:\LMREPAIR`, 4 × 512 B, contiguous): each sector starts with LE16 `0xAA55`, LE32 `0x01004006`,
  the FS type byte, and ends with `0xAA55`. Records are 0x20 bytes from +0x10: {dir sector u32, entry index u32, FAT time u16,
  date u16, op u8 (1/2), saved first name byte}, plus a 2nd half (+0x10 sector, +0x14 index, +0x18 op) for two-directory operations
  (rename/move, phase from `fs_path_level`). Every directory-changing API logs a record before it writes and clears it afterwards
  (`fs_journal_clear_slot` is called from fclose/fflush/mkdir/rmdir/rename/remove/chmod). At mount, replay re-checks each logged entry:
  it undeletes the entry when time/date match, then checks size against the chain and repairs LFN slots. **C**
- FAT timestamps come from `*[0x20764]`, a pointer to the SUB software clock that `ffe71990` sets (struct tm, years
  since 1900). The 2000+ year filter in `$index.dat` therefore depends directly on that clock (open question 1 in sub_sd_writer.md). **C**

## Relevance to settings storage / SD backup

- Nothing in this range touches backup content: the backup path (`sd_*` at ffe66518+) is outside S1.
- Robustness: a backup write in progress during power loss is covered by LMREPAIR only for **directory metadata** (entry, size,
  chain), not for data. After replay the file size is cut to the allocated chain (`fs_chk_fix_dirent`). A truncated
  `CLNFTM150nn.dat` is then shorter than 0x18000 and SUB drops it from `$index.dat` (size check in `sd_index_rebuild`). **I** (C for the mechanics)
- The panel keys and encoders are sampled on SUB and sent to MAIN in every reply frame (`link_build_reply`). SUB has no local
  setting state for them. **C**
