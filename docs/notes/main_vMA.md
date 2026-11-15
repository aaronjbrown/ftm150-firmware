# MAIN variables, work list MA (RAM 0x30000-0x3FFFF, low RAM, peripherals)

*Source: MAIN variables, work list MA (RAM `0x30000`–`0x3FFFF`, low RAM, peripherals). Dated 2026-11-14. Cleaned copy of the workspace findings file.*

Output: `annotations/main/main_vMA.tsv` (80 rows: 61 C, 19 I), `annotations/main/main_vMA.spec` (one suggested struct). `tools/names_check.py`: 0 errors.

## Subsystem map

| Range | Content |
|---|---|
| 0x404 / 0x408 | Band-0 / band-1 task sub-state (dword). These are genuine: `sched_set_band*_substate` writes them and `band*_task_rx_poll` / `band*_task_tx` switch on them. |
| 0x40C | C heap break pointer (`crt_sbrk`; heap is 0x4-0x403). |
| 0x30090-0x30098 | Band B DCS codeword + 2 rotations (A at 0x30080, stride 0x10). |
| 0x300B0 | Band B DCS RX shift registers `dword[4]` (A at 0x300A0). |
| 0x300C0-0x300D4 | CTCSS TX DDS: band A inc/phase/alt-inc at C0/C4/C8, band B at CC/D0/D4. When sql_mode bit7 is set, two tones (settings 0x54 / 0x55) alternate every 10 ticks of `timers_countdown_40hz` (pager-style two-tone, I). |
| 0x30128-0x30134 | DTMF dual-tone DDS: high-group inc/phase, low-group inc/phase. ROM `fff855b8` = 16 x {high Hz, low Hz}: 0={1336,941}, 1={1209,697}, 2={1336,697}, 3={1477,697}, 4-6 row 770, 7-9 row 852, A-D=1633 x rows, *={1209,941}, #={1477,941}. |
| 0x302F8 / 0x30308 / 0x30318 | `char[16]` names: edit record, band A memory, band B memory (EE device 1, 16 bytes per channel). |
| 0x30388 / 0x30398 | DTMF memory digit buffers, band A / B (EE 0x300 + slot*16, 0xFF-terminated). They follow `g_ee_block2` (0x30328, 96 bytes) directly. |
| 0x3807A-0x38089 | Write caches for the e-volume chips (chip0 reg1/reg2, chip1 reg1/reg2) and the 8-ch serial DAC: ch1 TX power (want/cur 7E/7F), ch2 mic gain cur (81), ch7 TX mod level (86/87), ch4 RF bias (88/89). |
| 0x38164-0x38169 | `g_bk_req` + 5 bytes that are only ever cleared (link_st_reset / link_abort). |
| 0x38186 | `bt_dev_t` selected device; 0x381A2 `byte[8]` "already paired" marks for g_bt_dev_list. |
| 0x3881B-0x3889A | Memory-list page buffer: 4 rows x 32 bytes {vfo_record_t, char[16] name}. Also used by menu_scr_dtmf_memory. |
| 0x3889B / 0x388AB / 0x388B3 | EE read buffer `byte[16]`, row layout words `word[4]`, row channel indices `word[4]`. |
| 0x386ED-0x38742 | `g_entry_buf` is used up to +0x55 (ui_entry_buf_clear fills 0x54 bytes, ui_entry_buf_zero clears 0x56), not 32. 0x38741 (+0x54) is a separate word: the layout of the name being edited. |
| 0x3875D / 0x38761 | PMG frequency read temp (dword) and per-PMG `dword[5]` cache. |
| 0x389E9 / 0x38A63 | Scope level buffers `byte[121]` A / B (122-byte stride, as with g_scope_peak_a/b). |
| 0x38BD1 / 0x38BD6 | PMG save copies of levels / peaks, `byte[5]` each. |
| 0x38BDD | `vfo_record_t` copy made by scope_setup (band A); B at 0x38BED. |
| 0x39619 | SET-menu row attributes `byte[3]`. |
| 0x39A92-0x39B00 | Words: mem_step loop guard, mem/PMG read index, scope pick X, supply ADC accumulator, TOT timer, beep 0x32 timer, power-hold timer, scope saved channel. |

Peripherals (RX65N-group names, matching the existing tables): SYSTEM_MDMONR (0x80000), S12AD_ADSHCR (0x89066), S12AD1_ADSAMPR/ADSAM (0x89163/0x8916E: the documented unlock-3 / SAM=1 / lock-2 sequence with MSTPA16 released), MTU_TSTRA (0xC1280) and MTU8 TCR/TMDR1/TIORH/TIORL/TCR2/TCNT/TGRB (0xC1600-0xC1610). `periph_c1xxx_init` is really **MTU8 init**: TGRB=0x0B, clear on TGRB, toggle MTIOC8B (PD4 via PORTD.PMR bit4). `rf_commit_tune_sched_rx` starts it (CST8 = TSTRA bit3) on TX and stops it on RX, so MAIN outputs a PCLK/24 square wave during TX. Suggest renaming `periph_c1xxx_init` to `mtu8_init`.

## Not named (and why)

- **Interior of arrays named here:** 300b4/b8/bc, 302fc/30300/30304, 3030c/10/14, 3031c/20/24, 30389, 381a3/a7/a8/a9, 3889f/a3/a7, 388ad/af/b1, 388b5/b7/b9, 389ea-389ed, 38a07, 38a21-38a29 (g_scope_rssi_a+0x38..0x40), 38a64-38a67, 38a81/82, 38a9b-38aa3, 38ada/adb, 38bd2/d5/d7/da, 3961a/3961b.
- **Interior of the memory-list page at 0x3881B** (not in my list, labelled `g_vfo_cur_band`): 3881c-3881f, 38823, 38827, 3882b, 3882d, 3882f, 38833, 38837, 3883b-38897 (rows 1-3). Suggest relabel 0x3881B `g_memlist_page` with type `ma_memlist_row_t[4]`. The `g_vfo_cur_band` name is wrong for it.
- **Interior of g_scope_save_rec_a/b:** 38bde-38be2, 38bef (= rec B +2, base 0x38BED not in list).
- **Interior of g_entry_buf:** 386eb (decompiler alias of g_entry_buf-2 in medit_backspace / medit_name_trim / dtmf_edit_backspace), 3873f, 38740. Suggest retyping g_entry_buf to `byte[84]` (0x386ED-0x38740).
- **Spurious refs:** 0x400 (immediate 0x400 in clk_init / ee_access_block2); 0x30193 (register-relative guess in vfo_load_defaults); 0x3FFFC (loop end bound in ram_clear_globals); 0x89160 (base pointer for 0x89163/6E only); 0x38004, 0x40005, 0x48004, 0x58005, 0x60007, 0x68006, 0x68007, 0x78007, 0x80009, 0x88008, 0x98010, 0x9A000 (all from ROM fff80258-fff802f8, the BCD step-multiple table, read as pointers); 0xD0017 (data at fff80e46).

## Notes for settings / SD backup / link

- No new settings-block or backup fields. DTMF codes (EE 0x300+16n) and channel names (EE device 1, 16n) are confirmed RAM mirrors only.
- 0x38165-0x38169 follow `g_bk_req` but nothing in MAIN reads them; bits 4/5 of 0x38169 are cleared on link reset or abort. They may be left over from an older link-job layout.
- Write-only or read-only bytes that look dead: 0x386E1/E2, 0x38BDB/DC (decremented, never loaded), 0x39668, 0x39A9A (never written).
