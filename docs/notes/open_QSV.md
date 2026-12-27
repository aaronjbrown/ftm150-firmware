# Open items, job QSV: `I` rows of the SUB global and table names

*Source: `docs/open-questions.md` §19. Scope: the `I` rows of `sub_vSA`, `sub_vSB`, `sub_vSC`, `sub_vSD`, `sub_vSE` and `sub_oOC`. Inputs: `work/bundle/sub` (disassembly first) and the SUB ROM image, including the code that the disassembly leaves out. All addresses are SUB unless marked MAIN.*

## Counts

| Table | `I` at start | Promoted to C | Left at I | Renamed (included in Promoted) |
|---|---|---|---|---|
| `sub_vSA.tsv` | 1 | 1 | 0 | 0 |
| `sub_vSB.tsv` | 31 | 31 | 0 | 4 |
| `sub_vSC.tsv` | 56 | 45 | 11 | 17 |
| `sub_vSD.tsv` | 3 | 3 | 0 | 0 |
| `sub_vSE.tsv` | 5 | 5 | 0 | 1 |
| `sub_oOC.tsv` | 1 | 1 | 0 | 0 |
| **Total** | **97** | **86** | **11** | **22** |

Two `C` rows outside the list were also corrected and renamed: e6d4 and b270.

`C` covers what the code does with the variable: every reader and writer, and the values. For variables that nothing reads, the name is neutral (it carries the address) and the comment says "purpose unknown": 9234, e1f2, e1f5, e1f6, e42c, e6c0, e6c2, f05a, f05e. Their `C` is not a claim to know what they were for.

## 1. Method: 63 KB of code is missing from the disassembly

**Verdict:** C. This matters for every "no reader found" statement about SUB.

The disassembly has 70 gaps of more than 9 bytes between ffe3f9d4 and ffe8f810, 65,196 bytes in total. The ones read here hold ordinary compiler output that no call or pointer reaches, so Ghidra never made functions of it. The largest are ffe5d389 (15 KB), ffe48ca7, ffe580aa, ffe50b7a, ffe5ad30 and ffe6310e. A gap can also hold data; not all 70 were read.

For each variable the search covered: every resolved reference in `disasm.asm`; base plus displacement accesses; every raw 32-bit occurrence of the address in the ROM; and every `MOV.L #imm32` in the gaps, whose surrounding code was then decoded. Several variables had been recorded as having no reader and do have one there:

| Uncalled routine | Uses | What it shows |
|---|---|---|
| ffe3f9d5 | 5ba84, 5bacc, 5bb14, e6d4 | opens stdin, stdout and stderr |
| ffe654d1, ffe654e0 | 9234, 9235 | getters |
| ffe6ca4f | 55f5c | opens the next part of a split recording |
| ffe6e85f | e434 | getter |
| ffe6f25c | e1f1, 5a3f0, e1f4, e1fd, e6c0 | tick routine of a delay sequence |
| ffe6f855 | e436, e438, e43a | tick routine of three countdowns |
| ffe71856 | e444 | getter |
| ffe8eb7e, ffe8f3a5 | 5bb74, 5bc0c | getters of the two state tables |

"Uncalled" means that a scan of the whole code area for `BSR`/`BRA` to the entry, and of the ROM for a pointer to it, found nothing.

## 2. Renames

| Address | Old | New | Evidence |
|---|---|---|---|
| 5baa8, 5baf0, 5bb38 | `g_rt_loc_tab_<addr>` | `g_rt_stdin_f24`, `g_rt_stdout_f24`, `g_rt_stderr_f24` | field +0x24 of the three FILE structs, see section 3 |
| 5bac8, 5bb10, 5bb58 | `g_rt_loc_tab_<addr>` | `g_rt_stdin_cbuf`, `g_rt_stdout_cbuf`, `g_rt_stderr_cbuf` | field +0x44, the one-byte buffer |
| e33b | `g_rt_locale_e33b` | `g_rt_stderr_buf` (now `byte[80]`) | buffer start and end pointers e33b and e38b in the stderr FILE |
| 5bb74 | `g_rt_wcrtomb_state` | `g_rt_mbstate_tbl` (now `pointer[16]`) | 4th argument of `rt_wctomb`, which loads a pointer from [0] and takes the UTF-8 path when it is NULL (ffe8ea14) |
| 5bc0c | `g_rt_wcrtomb_buf` | `g_rt_wcstate_tbl` (now `pointer[16]`) | 5th argument, indexed by a state number 0..15 (ffe8ea95, ffe8ea99) |
| 5bbb4, 5bc4c | `g_rt_wcrtomb_lock_hook`, `g_rt_wcrtomb_hook2` | `g_rt_mbstate_hook`, `g_rt_wcstate_hook` | each is called before its own table is used; nothing shows a lock |
| 55f5c | `g_rec_unk_55f5c` | `g_rec_part_no` | formatted as `0%d` or `%d` between the file name and `.wav` (ffe6cb4e onwards) |
| e1f1 | `g_bt_hfp_evt_e1f1` | `g_bt_hfp_seq_state` | states 1, 2, 3 in ffe6f25c |
| 5a3f0 | `g_bt_hfp_unk_5a3f0` | `g_bt_hfp_seq_ticks` | counted by ffe6f25c, compared with 3 and 6 |
| e436 | `g_bt_scan_active` | `g_bt_countdown_tbl` (now `word[3]`) | ffe6f855 subtracts 5 from each of three words; a timer slot, not a flag |
| e42c | `g_bt_connect_kind` | `g_bt_connect_e42c` (now `word`) | one value (2), no reader: "kind" was a guess |
| e448 | `g_bt_hfpconn_delay` | `g_bt_hfpconn_hold` | tested for 0 at ffe70c29, never counted |
| aa0f | `g_bt_hfp_audio_on` | `g_bt_hfpstat6_flag` | holds 6 after `+HFPSTAT=6`; the code does not show that status 6 means audio |
| b0b8 | `g_disp_p2_title_flags` | `g_disp_p2_msgbar_attr` | the title flags are b0b9; b0b8 holds the message bar attributes (ffe7f0d0, ffe82bbf) |
| b0b9 | `g_disp_p2_title_text` | `g_disp_p2_msgbar_len` | length, or title flags; the text starts at b0ba |
| b0ba | `g_disp_p2_msgbar_icon` | `g_disp_p2_msgbar_text` | text start; 0xC0..0xC2 select a graphic |
| ffe00144 | `g_sd_func_support_mask` | `g_sd_func_bit_tbl` (now `byte[5]`) | bytes 01 02 04 08 10, one bit per CMD6 function |
| b270 (was C) | `g_disp_chg_p2_title_flags` | `g_disp_chg_p2_msgbar_attr` | follows b0b8 |
| e6d4 (was C) | `g_rt_bss_hi_start` | `g_rt_files` (now `pointer[20]`) | see section 3 |

Type change without a rename: e434 `g_bt_hfp_up` byte to word (both writes and the getter are word accesses). No type change overlaps another named item.

## 3. The "locale tables" are the FILE structs of stdin, stdout and stderr

**Verdict:** C.

The three blocks at 5ba84, 5bacc and 5bb14 are 0x48 bytes each. The uncalled routine ffe3f9d5 stores their addresses in e6d4[0..2] and calls ffe8d1af with ("C:\stdin", "r", 5ba84), ("C:\stdout", "w", 5bacc) and ("C:\stderr", "w", 5bb14); the strings are at ffe8fb55 onwards. The initial data agree: open mode 1, 2 and 0x802 in the first word and handle 0, 1, 2 in the next byte. The pointers at +4 and +8 are the buffer start and end: one byte at +0x44 for stdin and stdout, and e33b to e38b (80 bytes) for stderr.

e6d4 is therefore the table of open files. Its size, 20, is the dword at ffe3d870, and 20 pointers end exactly at the heap start e724. The old comment said "no direct data use".

## 4. Other findings

- **`disp_lcd_pack_pages` writes past its buffer.** C. The copy loop steps the column to 0xC0 (ffe733ab) although a row is 0x18 bytes. The last rows run up to 685c7, over the first 0xA8 bytes of `g_lcd_row_buf`. It does no harm, because nothing reads either buffer afterwards.
- **`g_sd_stream_tmr_state` (963e) was described the wrong way round.** C. `tmr_expired` returns 0 when the timer has expired, so 963e becomes 1 on expiry, not while the timer runs.
- **`bt_send_hfpaudio` was described the wrong way round.** C. With aa0f = 0 in HFPSTAT '3' it arms the 0x1E-tick wait; with aa0f not 0 it sends `AT+HFPAUDIO=1` at once (ffe70641 onwards).
- **CMD6 group 3 is confirmed from the status layout.** C for the offsets, with the SD specification supplying the meaning. The 64-byte status starts at card+0x269. The function reads bytes 0-1 (current, limit 800), byte 9 (group-3 support), byte 15 low nibble (group-3 selection), byte 17 (structure version) and byte 25 (group-3 busy).
- **Values that never change with this firmware:** 9234, 25f34, e302, e3d2, e448, e530 and e6c2 stay 0, and e1fa stays 0x61. `bt_scan_start_req` tests e1fa for 0x60, which can never be true.

## 5. Rows left I

| Rows | Reason |
|---|---|
| 8907a, 8917a (`ADDISCR`), 89090, 89190 (`ADCMPCR`), 89094, 89196 (`ADCMPANSR0/1`), 89098, 8919a (`ADCMPLR0/1`), 8909c, 8919e (`ADCMPDR0/1`) | `adc_init` is the only user and writes 0 (0x80 to 89090). The register names come from the address alone. What is missing is the S12AD register table of the RX64M/RX71M hardware manual, which is not in the repo. |
| 89161 (`S12AD1_ADSSTRL`) | Same. It gets 0xB0 like the sampling registers of unit 0, which fits, but the name still needs the manual. |

The rows `S12AD_ADSSTR1` to `ADSSTR7` are tagged C on the same address basis; the manual would settle those too.

## 6. Proposed edits elsewhere

**`annotations/sub/sub_vSC.spec`** (or `sub_merge.spec`): type the three FILE structs. The six rows 5baa8, 5bac8, 5baf0, 5bb10, 5bb38 and 5bb58 of `sub_vSC.tsv` lie inside the new structs, so delete them in the same change. No other named item lies in 5ba84..5bb5b. Field names follow the Dinkumware library from memory and are I where marked.

```
struct qsv_rt_file_t 72  C-library FILE (stdin 0x5BA84, stdout 0x5BACC, stderr 0x5BB14)
  0x00 word     mode     C  1 read, 2 write; stderr 0x802
  0x02 byte     handle   C  0, 1, 2
  0x03 byte     f03      I
  0x04 pointer  buf      C  buffer start
  0x08 pointer  bend     C  buffer end
  0x0C pointer  next     I
  0x10 pointer  rend     I
  0x14 pointer  wend     I
  0x18 pointer  rback    I  initially &cbuf
  0x1C pointer  wrback   I  initially &f24
  0x20 dword    f20      I
  0x24 byte[32] f24      I
  0x44 byte     cbuf     C  one-byte buffer
  0x45 byte[3]  pad      I
retype  0005ba84 qsv_rt_file_t 72
retype  0005bacc qsv_rt_file_t 72
retype  0005bb14 qsv_rt_file_t 72
```

New rows to go with it, in `annotations/sub/sub_vSC.tsv`: 5ba84 `g_rt_stdin`, 5bacc `g_rt_stdout`, 5bb14 `g_rt_stderr`, all type `qsv_rt_file_t`, C.

| File | Exact old text | New text |
|---|---|---|
| `annotations/sub/sub_rS2.tsv`, ffe70389 comment | `'3' connected, '6' audio` | `'3' connected, '6' sets g_bt_hfpstat6_flag (meaning not shown)` |
| `docs/notes/sub_vSC.md` | `C-library (Dinkumware) locale/ctype data, lconv 0x5BBB8` | `C library: FILE structs of stdin/stdout/stderr (0x5BA84, 0x5BACC, 0x5BB14), conversion state tables, lconv 0x5BBB8` |
| `docs/notes/sub_vSC.md` | `Section-boundary words from the rt_initsct tables: 0xE6D4, 0x5A23C.` | `Section-boundary word from the rt_initsct tables: 0x5A23C. 0xE6D4 is the table of open files, g_rt_files.` |
| `docs/notes/sub_vSE.md` | `g_sd_func_support_mask` | `g_sd_func_bit_tbl` |
| `docs/notes/open_OC.md` | `g_rt_bss_hi_start` | `g_rt_files` |
| `docs/notes/open_OC.md` | `g_rt_loc_tab_5bac8` / `g_rt_loc_tab_5bb10`, "D-init locale block" | `g_rt_stdin_cbuf` / `g_rt_stdout_cbuf`, "D-init FILE struct" |
| `docs/notes/open_OK.md` | `g_rt_loc_tab_5bac8` and `g_rt_loc_tab_5bb10`, "C-library locale block" | `g_rt_stdin_cbuf` and `g_rt_stdout_cbuf`, "FILE struct" |

## 7. New open questions

- The code in the 70 gaps is unnamed. "Every function is named" in `AGENTS.md` holds only for the functions Ghidra created. Seeding the gap entries would show what else the "no reader" and "no writer" notes have missed, on SUB and possibly on MAIN, which was not checked.
- What does `+HFPSTAT=6` mean? The Bluetooth module's command manual would tell.
- MAIN sends 1 in frame byte 0xC2 for a connect request, and 2f keeps only bit0. Other MAIN values (2, 4, 8, 0x10) do not set bit0, so this makes no difference today.
