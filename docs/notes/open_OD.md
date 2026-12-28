# Open items, job OD: decompiler artefacts (open questions 1, 2 and 3)

Everything here was read from the committed tables, the current bundle (extension 0.5.0) and public or local source code. Ghidra was not run, so every proposed fix is untested. Address ranges give the first and last instruction.

## 1. Unreachable-block warnings (question 1)

**Verdict: resolved.** The cause is not SLEIGH and not a constant or read-only type (**C**). In seven of the nine MAIN functions the decompiler folds a wait on a timer byte that an interrupt changes, and drops everything after the wait: real code is missing from `decomp.c`. In the other two MAIN functions the folding is right. In SUB, one function of four (`clk_set_bcd`) loses real code. The fix is to mark the variables volatile; it is untested.

### Evidence: MAIN, seven functions, one variable

The variable is `g_wait_timer` `MAIN 0x39513` (byte, RAM). Each function stores a non-zero constant in it and then spins on `MOVU.B` / `CMP #0` / `BNE` with no call and no store in the loop. The decompiler carries the constant into the test, so the loop becomes `do {} while (true)` and the rest is removed. The writer that ends the loop is `tick_soft_timers` `MAIN fff918d7`, which decrements the byte at `MAIN fff91a1c`; it is called at `MAIN fff916e2` from `isr_tpu1_tgi1a` `MAIN fff916c6` (**C**). All 135 removed block addresses of these functions lie in the hidden ranges below (checked by script).

| Function | Blocks | Store → spin | Hidden range |
|---|---|---|---|
| `dest_code_confirm` `fff9e5d4` | 10 | `fff9e5f8` → `fff9e5fd`–`fff9e603` | `fff9e605`–`fff9e682` |
| `bk_menu_backup` `fffb3dae`, write path | 31 (both paths) | `fffb3e8d` → `fffb3e92`–`fffb3e98` | `fffb3e9a`–`fffb3f43` |
| `bk_menu_backup`, read path | – | `fffb4008` → `fffb400d`–`fffb4013` | `fffb4015`–`fffb4092` |
| `sd_menu_format` `fffb40ca` | 19 | `fffb410e` → `fffb4113`–`fffb4119` | `fffb411b`–`fffb41c0` |
| `clone_menu_tx` `fffb4790` | 20 | `fffb47ea` → `fffb47ef`–`fffb47f5`; again `fffb4805` → `fffb480a`–`fffb4810` | `fffb47f7`–`fffb48af` |
| `clone_menu_rx` `fffb48b3` | 20 | `fffb48f5` → `fffb48fa`–`fffb4900`; again `fffb4924` → `fffb4929`–`fffb492f` | `fffb4902`–`fffb49cc` |
| `menu_memory_reset` `fffb4a0b` | 7 | `fffb4a46` → `fffb4a4b`–`fffb4a51` | `fffb4a53`–`fffb4a98` |
| `menu_factory_reset` `fffb4b60` | 28 | `fffb4ba3` → `fffb4ba6`–`fffb4baa` | `fffb4bac`–`fffb4c7a` |

What the hidden code does, read from the disassembly (**C** for the operations):

- **`dest_code_confirm`:** updates the audio, sets `0x397AD` bit 3 and redraws; loops on `fffa68ca` (link tick) and `fff91a59` until `g_beep_state` `0x39436` bit 7 (0x80) clears; then `pwr_quiesce_ports` `fff90807`, two delays with PORTA bit 4 cleared between them, `DPSBKR0` = 2, `PRCR` = 0xA502 and `SWRR` = 0xA501. That is a software reset, written inline.
- **`bk_menu_backup`, write:** waits for the beep; copies the backup type from `0x39418` to `0x395D4`; calls `fffac3bb` and `fffadc4d`; runs `main_loop_poll_once` `fff9030e` until `0x397AE` bit 7 (0x80) clears. Link state 7 in `0x395C1` leaves through `bk_show_link_error` `fffb41c4`. Then a result popup: 0x5C for 0x50 ticks, or 0x1B for 0x28 ticks if `0x397A5` bit 2 (0x04) is set.
- **`bk_menu_backup`, read:** type from `0x39423`; calls `fffac50c`, `ee_write_resume_block` `fff981e3` and `bk_restore_start` `fffae7a3`; polls until `0x397AE` bit 6 (0x40) clears, with the same link-error exit. Then `ui_show_reboot` `fffb4a9c`, or popup 0x1B for 0x3C ticks on error.
- **`sd_menu_format`:** requests 0x10 and then 0x08 through `0x38164`, each time polling until it is 0 (link state 7 aborts); `sched_set_link_state(0)` `fffabf9b`; polls until the link state is 5; popup 4 for 0x3C ticks.
- **`clone_menu_tx`:** `clone_tx_start` `fffaec33`, second spin, then `clone_poll` `fffae7c5` until the word `0x39AC2` is 0x100 or `0x397CC` bit 1 (0x02) clears; message 0x29 while that bit stays set; result popup 0x1B or 4.
- **`clone_menu_rx`:** sets SCI1 `SMR` = 0, `SEMR` = 0, `BRR` = 0x26; second spin; `clone_rx_start` `fffaea57`; polls until `0x39AC2` is non-zero or `0x397CC` bit 0 (0x01) clears; message 0x2A while that bit stays set; result popup; `sys_software_reset` `fffb4ad8`.
- **`menu_memory_reset`:** popup 0x23, a 4-tick wait, clear all memories `fff98757`, `ui_show_reboot`.
- **`menu_factory_reset`:** a display wait loop when `0x397BB` bit 7 (0x80) is set; popup 0x23; settings reset `fff99340`; a further loop when `0x39572` is non-zero; `ui_show_reboot`.

The state loops in this hidden code all contain calls, so they decompile normally once the first wait is right.

### Evidence: against the other explanations

- **Flags:** the same `CMP`/`BNE` on the same byte decompiles correctly where the loop contains a call (`sys_software_reset`, `fffb4af9`–`fffb4aff`). `CMP` sets Z from the result and `NE` tests `Z == 0` in the extension's SLEIGH, so folding "1 is not 0" is right for a non-volatile byte (**C**).
- **Typing:** `0x39513` is an ordinary `byte` in a writable RAM block, not `const` and not read-only (**C**).
- **Completeness:** a scan of all disassembly for backward polling loops with no call, store or arithmetic found 52 in MAIN and 22 in SUB. The only ones on RAM that follow a constant store are the 10 spins above. The others read peripherals, which sit in a volatile block, or RAM flags with no constant in front.

### Evidence: MAIN, two functions where nothing is lost

- **`key_long_dispatch` `fff9b9d5` (6 blocks: `fff9bdb2`, `fff9bde1`, `fff9be0f`, `fff9be48`, `fff9be71`, `fff9be7d`):** `g_memlist_state` `0x393F2` is tested at `fff9bd2b`–`fff9bd31`, and non-zero returns through `memlist_key_long`. It is tested again at `fff9bdac`, `fff9bddb`, `fff9be42` and `fff9be77` with no store or call in between that could change it. The checks are redundant in the source (**C**).
- **`dent_cursor_advance` `fff9c658` (1 block: `fff9c68d`):** bit 3 (0x08) of `g_dial_flags` `0x3979F` is cleared at `fff9c662` and tested at `fff9c689`. The removed branch is a beep call at `fff9c693` that can never run (**C**).

No direct writer of either variable is reachable from an interrupt (call graph from the vector handlers over `BSR`, `BRA` and code references). Writes through computed pointers cannot be excluded by that search (**I**).

### Evidence: SUB (36 warnings, 4 functions)

- **`link_handle_frame` `ffe40678` (27): dead code (C).** A local byte is set to 0 at `ffe40d38` and never changed. The branches at `ffe40d44`–`ffe40da2` (pause and resume recording, `rec_pause_req` `ffe6ac20` and `rec_resume_req` `ffe6ac74`) and the switch at `ffe40da5`–`ffe40e05` (`g_sd_tmr6_period` `0xE412` = 100, 200, 500, 1000, 3000 or 6000) can therefore never run. The period is always set to 0 at `ffe40e0c`. These are the only calls to the two request functions, so recording pause is a disabled feature in SUB V01.02.
- **`rec_open_append` `ffe6d8dd` (1, `ffe6d972`): dead code (C).** A local set to 0 at `ffe6d8ea` is compared with -1 at `ffe6d96d`; the `fseek` result is never stored in it. The error check in the source does nothing.
- **`bt_scan_start_req` `ffe6ece8` (1, `ffe6ed34`): nothing lost.** `g_bt_scan_seq` `0xAA09` is set to 0 at `ffe6ed27` and tested at `ffe6ed32`. Its other writers run in the same timer-tick chain as this function (**C** for the direct writers).
- **`clk_set_bcd` `ffe8cd99` (7, `ffe8ce62`–`ffe8cee6`): real code hidden (C).** It writes six clock words `0x5A214`–`0x5A228`, reads each back, and if one differs writes all six again (`ffe8cee6`–`ffe8cf20`). This guards against the clock tick: `isr_tpu0_tgia` → `sub_timer_tick` → `clk_tick` `ffe8cd3c` → `clk_advance_second` `ffe8d0e6`. The decompiler shows only the first write.

### What is still unknown

- The fix has not been run. Ghidra 12.1.3 source shows the path: a data item's `mutability` setting reaches the decompiler as a volatile symbol, and `Varnode::volatil` stops the propagation. The volatile `PERIPH` block shows the block-level version of it working in our bundle.

### Proposed edits

**Volatile data.** Do not make the whole RAM block volatile: every RAM access would become a separate volatile read or write. Set it per variable, in a new script that `tools/rebuild.py` runs after `FTM150ApplyNames` (retyping an item clears the setting, so it must come last). For each address the core is:

```java
Data d = getDataAt(toAddr(addr));
MutabilitySettingsDefinition.DEF.setChoice(d, MutabilitySettingsDefinition.VOLATILE);
```

| Program | Addresses | Expected result |
|---|---|---|
| MAIN | `39513` | warnings 142 → 7 (6 in `key_long_dispatch`, 1 in `dent_cursor_advance`); "infinite loop" comments 10 → 2 (`isr_nmi` `fffba4a5` and `crt_dtbl_init_data` `fff86718`) |
| SUB | `5a214`, `5a218`, `5a21c`, `5a220`, `5a224`, `5a228` | warnings 36 → 29 |

In the GUI the same test is: select the data item, *Data → Settings → Mutability → volatile*, and re-decompile. No change to the extension is needed.

**`annotations/main/main_timers_popup.tsv`:**

| file | address | column | old | new |
|---|---|---|---|---|
| `main_timers_popup.tsv` | `39513` | conf | `I` | `C` |
| `main_timers_popup.tsv` | `39513` | comment | `generic wait/message-hold timer for blocking loops with main_loop_poll_once (10-60)` | `wait/message-hold timer for blocking loops; decremented in the TPU1 interrupt by tick_soft_timers (fff91a1c). Must be volatile: ten loops spin on it without a call` |

## 2. SUB functions that show `in_stack_*` (question 2)

**Verdict: resolved as to cause (C); the prototypes below are untested.** The current bundle has 34 such functions with 190 hits, and none with `in_R15`. None of the 34 is data decoded as code, and none has a wrong stack depth. All of them have missing or wrong stack arguments. The note in `regression.md` that they include decoded tables no longer holds.

| Class | Count | Functions | Cause |
|---|---|---|---|
| A: 36-byte job slot passed by value | 15 | `sd_job_write` `ffe68d8d`, `sd_job_write_extbuf` `ffe68f0b`, `sd_job_read_whole_file` `ffe69056`, `sd_job_read` `ffe69250`, `sd_job_file_size` `ffe69493`, `sd_job_rename` `ffe695d9`, `sd_job_remove` `ffe696f1`, `sd_job_mkdir` `ffe697da`, `sd_job_dir_exists` `ffe6988d`, `sd_job_rmdir` `ffe6993e`, `sd_job_card_info` `ffe6a513`, `sd_rec_job_start` `ffe6a825`, `sd_append_stream_open` `ffe6a1bf`, `rec_start_new` `ffe6aa62`, `rec_start_append` `ffe6aafb` | prototype lacks the struct |
| B: 20-byte queue message passed by value | 2 | `play_read_chunk` `ffe6bf06`, `rec_write_chunk` `ffe6c045` | prototype lacks the struct |
| C: fifth argument missing | 3 | `fs_fread_core` `ffe46471`, `fs_fwrite_core` `ffe46ca4`, `fs_fwrite_inner` `ffe469e8` | prototype too short; the two `_core` ones also have the wrong register order |
| D: variable arguments | 2 | `bt_send_at` `ffe6fd5e`, `sprintf` `ffe8d23d` | last named argument and the variable ones are on the stack |
| E: 6-byte struct passed by value | 1 | `bt_vox_set_params` `ffe6ff18` | prototype lacks the struct |
| F: half-filled stack slot at a call | 11 | `ui_popup_draw_msg1` `ffe75f13`, `ui_popup_draw_msg2` `ffe75fde`, `disp_draw_level_column` `ffe7aefc`, `disp_sdinfo_draw_usage_bar` `ffe808a4`, `disp_memlist_draw_row` `ffe81694`, `disp_lay08_row_full` `ffe83715`, `disp_lay08_row_item_label` `ffe83803`, `disp_lay08_row_item_value` `ffe838d5`, `disp_lay13_row_full` `ffe85296`, `disp_lay13_row_item_label` `ffe85384`, `disp_lay13_row_item_value` `ffe85456` | the callee `disp_draw_frame` is declared with an argument that is too wide |

### Evidence

- **A.** `sd_job_dispatch` `ffe688b4` lowers SP by 0x24, copies nine dwords from `g_sd_job_slots` + n × 0x24, calls, and raises SP by 0x24 (for example `ffe68920`–`ffe68953`). `sd_job_write` also gets the slot number in R1 (`ffe68bc6`–`ffe68bca`). `sd_append_stream_open` is called the same way at `ffe6a177`, `rec_start_new` at `ffe6a969` and `rec_start_append` at `ffe6a9d5`.
- **B.** `sd_background_poll` `ffe6be8e` copies five dwords and calls (`ffe6bec8`–`ffe6bee1`, `ffe6bee6`–`ffe6beff`). `rec_queue_post` `ffe6ccf9` receives the same message by value (caller `ffe6d873`–`ffe6d88d`); it shows as `&stack0x00000004` and so is not in the count. The layout, from the producer `ffe6d814`–`ffe6d835` and the two consumers: +0 kind (0 play, 1 record), +4 argument or path, +8 length (record), +0xC buffer, +0x10 file offset (play). That is **not** `sc_sd_io_msg_t`, which has the file offset at +8 and the length at +0x10: `play_read_chunk` copies +0x10 to +8 at `ffe6bf31`–`ffe6bf39`, and `rec_write_chunk` copies +8 to +0x10 at `ffe6c0da`–`ffe6c0e2`.
- **C.** `fs_fread_core` multiplies R2 by R3 and reads the fifth argument from the stack (`ffe46471`–`ffe46482`), so the order is buffer, size, count, file. The callers agree (`ffe46452`–`ffe46460`, `ffe46b35`–`ffe46b43`, `ffe46bd7`–`ffe46be5`, `ffe46c09`–`ffe46c17`, `ffe46c61`–`ffe46c6f`). `fs_fwrite_inner` reads its fifth argument at `ffe469f3` and `fs_fread_inner` `ffe46384` at `ffe4638f`; the latter has no `in_stack_*` only because the value is unused in the output. The value is the return of `fs_lock` `ffe44320`, the constant 0x1F130, although `fs_lock` is declared `void`.
- **D.** `bt_send_at` takes its format from Stack[4] and its arguments from Stack[8] (`ffe6fd60`–`ffe6fd67`); its callers push the format (for example `ffe6ed4c`–`ffe6ed5a`). `sprintf` takes the buffer in R1, the format from Stack[4] and the arguments from Stack[8] (`ffe8d243`–`ffe8d24a`); its caller `bt_fmt_fallback` pushes format and value (`ffe6fd4a`–`ffe6fd5a`).
- **E.** `bt_apply_main_settings` `ffe6e9be` copies six bytes from `0xE42E` to the stack (`ffe6ead0`–`ffe6eadc`). The callee stores a byte, a byte, a word and a word at `0xE43C`–`0xE440`.
- **F.** The callers write one byte to `[SP]` and one to `1[SP]` (for example `ffe75fa6`–`ffe75fae`). `disp_draw_frame` `ffe72dab` reads only those two bytes (`ffe72db5`, `ffe72db9`): thickness, then colour. It is declared with a 4-byte `uint thick_color`, so the decompiler also shows the two unwritten bytes.

### What is still unknown

- Whether the by-value struct prototypes parse and give clean output. From Ghidra's source, a struct larger than 4 bytes skips R1–R4 and goes to Stack[4], and a following `char slot` still gets R1 (**I** until run).
- Meaning of the slot's +4 field (a folder code, **I**) and the message's +4 field for playback.
- Other SUB or MAIN prototypes may have several small stack arguments. The extension's stack rule uses `align="4"`, while CC-RX packs small arguments at their natural alignment, so separate `uchar` arguments get the wrong slots. Changing it to `align="1"` with type alignment might model this, but could disturb functions without locked prototypes. It needs a full regression in the fork; the per-function fixes below do not depend on it.

### Proposed edits

**`annotations/sub/sub_vSD.spec`, `struct sd_job_slot_t`.** The code reads and writes 16-bit fields where the spec has dwords: +0 at `ffe688e0` and `ffe68e31`, +2 at `ffe688cf` and `ffe6a939`, +4 at `ffe6934f`, +0x18 at `ffe68eb6`, `ffe6940b` and `ffe69447`.

| old | new |
|---|---|
| `  0x00 dword op I` | `  0x00 ushort op C` and `  0x02 ushort type C` |
| `  0x04 dword type I` | `  0x04 ushort folder I` and `  0x06 ushort pad06 I` |
| `  0x18 dword len2 I` | `  0x18 ushort result I  result or count` and `  0x1A ushort pad1A I` |

**New structs** (append to `annotations/sub/sub_vSD.spec`; one line per member):

```
struct sc_rec_queue_msg_t 20  message passed by value to rec_queue_post, play_read_chunk, rec_write_chunk
  0x00 ushort kind C  0 = play, 1 = record
  0x02 ushort pad I
  0x04 uint arg I  record: path pointer 0x25E2A
  0x08 uint len C  record: byte count
  0x0C pointer buf C
  0x10 uint file_off C  play: file offset
struct sb_bt_vox_t 6  BT VOX parameters passed by value to bt_vox_set_params
  0x00 byte cmd C
  0x01 byte enable C
  0x02 ushort delay C  ms
  0x04 ushort level C  threshold
```

**Prototypes and types** (`file | address | column | old | new`):

| file | address | column | old | new |
|---|---|---|---|---|
| `sub_sd.tsv` | `ffe68d8d` | type | `short sd_job_write(char slot)` | `short sd_job_write(sd_job_slot_t job, char slot)` |
| `sub_sd.tsv` | `ffe68f0b` | type | `short sd_job_write_extbuf(void)` | `short sd_job_write_extbuf(sd_job_slot_t job)` |
| `sub_sd.tsv` | `ffe69056` | type | `short sd_job_read_whole_file(void)` | `short sd_job_read_whole_file(sd_job_slot_t job)` |
| `sub_sd.tsv` | `ffe69250` | type | `short sd_job_read(void)` | `short sd_job_read(sd_job_slot_t job)` |
| `sub_sd.tsv` | `ffe69493` | type | `short sd_job_file_size(void)` | `short sd_job_file_size(sd_job_slot_t job)` |
| `sub_sd.tsv` | `ffe695d9` | type | `short sd_job_rename(void)` | `short sd_job_rename(sd_job_slot_t job)` |
| `sub_sd.tsv` | `ffe696f1` | type | `short sd_job_remove(void)` | `short sd_job_remove(sd_job_slot_t job)` |
| `sub_sd.tsv` | `ffe697da` | type | `short sd_job_mkdir(void)` | `short sd_job_mkdir(sd_job_slot_t job)` |
| `sub_sd.tsv` | `ffe6988d` | type | `short sd_job_dir_exists(void)` | `short sd_job_dir_exists(sd_job_slot_t job)` |
| `sub_sd.tsv` | `ffe6993e` | type | `short sd_job_rmdir(void)` | `short sd_job_rmdir(sd_job_slot_t job)` |
| `sub_sd.tsv` | `ffe6a513` | type | `short sd_job_card_info(void)` | `short sd_job_card_info(sd_job_slot_t job)` |
| `sub_sd.tsv` | `ffe6a825` | type | `short sd_rec_job_start(void)` | `short sd_rec_job_start(sd_job_slot_t job)` |
| `sub_rS2.tsv` | `ffe6a1bf` | type | (empty) | `short sd_append_stream_open(sd_job_slot_t job)` |
| `sub_rS2.tsv` | `ffe6aa62` | type | (empty) | `short rec_start_new(sd_job_slot_t job)` |
| `sub_rS2.tsv` | `ffe6aafb` | type | (empty) | `short rec_start_append(sd_job_slot_t job)` |
| `sub_rS2.tsv` | `ffe6bf06` | type | (empty) | `void play_read_chunk(sc_rec_queue_msg_t msg)` |
| `sub_rS2.tsv` | `ffe6c045` | type | (empty) | `void rec_write_chunk(sc_rec_queue_msg_t msg)` |
| `sub_rS2.tsv` | `ffe6ccf9` | type | `void rec_queue_post(void)` | `void rec_queue_post(sc_rec_queue_msg_t msg)` |
| `sub_rS2.tsv` | `ffe6cc98` | type | `void rec_queue_get(uchar *msg)` | `void rec_queue_get(sc_rec_queue_msg_t *msg)` |
| `sub_sd.tsv` | `ffe44320` | type | `void fs_lock(void)` | `int fs_lock(void)` |
| `sub_sd.tsv` | `ffe46384` | type | `uint fs_fread_inner(uchar *buf, uint size, uint n, int *fp)` | `uint fs_fread_inner(uchar *buf, uint size, uint n, int *fp, int work)` |
| `sub_sd.tsv` | `ffe46471` | type | `uint fs_fread_core(int *fp, uchar *buf, uint len)` | `uint fs_fread_core(uchar *buf, uint size, uint n, int *fp, int work)` |
| `sub_sd.tsv` | `ffe469e8` | type | `uint fs_fwrite_inner(uchar *buf, uint size, uint n, int *fp)` | `uint fs_fwrite_inner(uchar *buf, uint size, uint n, int *fp, int work)` |
| `sub_sd.tsv` | `ffe46ca4` | type | `uint fs_fwrite_core(int *fp, uchar *buf, uint len)` | `uint fs_fwrite_core(uchar *buf, uint size, uint n, int *fp, int work)` |
| `sub_rS1.tsv` | `ffe46b77` | type | (empty) | `uint fs_fwrite_chunked(uchar *buf, uint size, uint n, int *fp, int work)` |
| `sub_rS2.tsv` | `ffe6ff18` | type | (empty) | `void bt_vox_set_params(sb_bt_vox_t vox)` |
| `sub_rS2.tsv` | `ffe6fd42` | type | `void bt_fmt_fallback(int p)` | `void bt_fmt_fallback(char *buf, int val)` |
| `sub_rS2.tsv` | `ffe72dab` | type | `void disp_draw_frame(uchar x, uchar y, uchar w, uchar h, uint thick_color)` | `void disp_draw_frame(uchar x, uchar y, uchar w, uchar h, ushort thick_color)` |
| `sub_sd.tsv` | `22e8c` | type | `byte[144]` | `sd_job_slot_t[4]` |
| `sub_vSC.tsv` | `22f1c` | type | `byte[144]` | `sd_job_slot_t[4]` |
| `sub_vSC.tsv` | `23fb8` | type | `byte[2560]` | `sc_rec_queue_msg_t[128]` |
| `sub_vSC.tsv` | `23fb8` | comment | `(sc_sd_io_msg_t layout)` | `(sc_rec_queue_msg_t layout)` |

No table names another item inside `0x22E8C`–`0x22FAB` or `0x23FB8`–`0x249B7`, so the three retypes are safe.

**Class D needs a script, not a table row**, because `FTM150ApplyNames` keeps the function's calling convention. `bt_send_at` needs `int bt_send_at(char *fmt, ...)` with the convention `cdecl`, which the extension already defines with all arguments on the stack. `sprintf` needs custom storage: `buf` in R1, `fmt` at Stack[4], variable arguments on. A plain `sprintf(char *buf, char *fmt, ...)` would put `fmt` in R2.

**`annotations/SPEC.md`**, `type` row of the column table: after "`undefined1/2/4` and pointers" add ", or a struct from the program's type specs (by pointer, or by value for a struct on the stack)". `FTM150ApplyNames` parses prototypes against the program's types, and MAIN already uses `bcd_freq_t *`.

**`docs/notes/rx-extension/regression.md`:**

- Old: "The 33 SUB functions still showing `in_stack_*`, and the 5 remaining `in_R15`, include tables decoded as code (for example `FUN_ffe3c760`). That is a seeding issue." (wrapped over two lines). New: "The 33 SUB functions still showing `in_stack_*` were later traced to missing stack arguments in their prototypes, not to tables decoded as code. The current bundle has 34, and no `in_R15` ([open_OD.md](../open_OD.md))."
- Old: "**Remaining MAIN warnings — not investigated.**" New: "**Remaining MAIN warnings — explained in [open_OD.md](../open_OD.md).** 135 of the 142 come from waits on `g_wait_timer`, which an interrupt changes."

**`docs/writeup/08-tooling-history.md`:**

- Old: "Still open: 142 unreachable-block warnings in 9 MAIN dispatcher functions (the MAIN fffb3dae family), and SUB's remaining `in_stack_*` / `in_R15`, which are mostly tables decoded as code (a seeding issue)."
- New: "Explained later ([`../notes/open_OD.md`](../notes/open_OD.md)): 135 of the 142 unreachable-block warnings come from seven MAIN functions that wait on a timer byte changed by an interrupt, so `decomp.c` stops at the wait. **C** SUB's remaining `in_stack_*` come from prototypes without their stack arguments. **C** The fixes are proposed there but not yet applied."

## 3. Decompiler Parameter ID is off by default (question 3)

**Verdict: resolved (C).** It is a general Ghidra rule, not an RX setting. The fork should not change anything.

### Evidence

- In Ghidra 12.1.3, `DecompilerFunctionAnalyzer.getDefaultEnablement` returns true only for a program whose executable format is Portable Executable (PE) and whose size is under 2 MiB. Its comment gives the reason: Windows programs have good type information. It does not look at the processor, `.pspec` or `.cspec`, so the analyser is off for every other format on every processor. The system property `DecompilerParameterAnalyzer.enabled` can only switch it off. Source: [DecompilerFunctionAnalyzer.java, tag Ghidra_12.1.3_build](https://github.com/NationalSecurityAgency/ghidra/blob/Ghidra_12.1.3_build/Ghidra/Features/Decompiler/src/main/java/ghidra/app/plugin/core/analysis/DecompilerFunctionAnalyzer.java).
- The extension's loader `RX62TLoader` already sets the analyser option to true for a fresh import, in the GUI as well as headless. `tools/rebuild.py` imports with that loader, and the rebuild logs show the analyser running for both programs.
- Imports by another loader (ELF, Raw Binary) and *Add To Program* do not get the setting. There it must be ticked by hand.

### What is still unknown

Nothing for this project.

### Proposed edits

None to the fork or to `annotations/`. A processor module has no hook to change the default for other loaders, and the loader covers the way both images are imported.

## Proposed edits to `docs/open-questions.md`

- **Contents table:** drop row 3. Row 1: "Unreachable-block warnings in nine MAIN dispatchers" → "Apply the volatile fix for the unreachable-block warnings". Row 2: "SUB functions that still show `in_stack_*` or `in_R15`" → "Apply the stack-argument prototypes in SUB". Keep the other numbers, since the writeup cites them, and change both anchors to match.
- **Section 1**, replace the three bullets with:
  - **Known:** 135 of MAIN's 142 warnings come from seven functions that spin on `g_wait_timer` `MAIN 0x39513`, which the TPU1 interrupt decrements. `decomp.c` stops at the wait, so read the disassembly for the rest of `dest_code_confirm`, `bk_menu_backup`, `sd_menu_format`, `clone_menu_tx`, `clone_menu_rx`, `menu_memory_reset` and `menu_factory_reset`. In SUB, `clk_set_bcd` hides its verify-and-rewrite step. The other warnings hide nothing that can run (**C**, `notes/open_OD.md`).
  - **Approach:** set the variables volatile after the names step, rebuild, and check for 7 warnings in MAIN and 29 in SUB.
- **Section 2**, replace the three bullets with:
  - **Known:** 34 SUB functions show `in_stack_*`, all from missing or wrong stack arguments; none is data (**C**, `notes/open_OD.md`).
  - **Approach:** apply the struct and prototype edits listed there, script `bt_send_at` and `sprintf`, rebuild, and count again with `tools/regress/bundle_metrics.py`.
- **Section 3:** replace the bullets with "Closed: Ghidra enables this analyser by default only for small PE programs, on any processor. The RX Raw Binary loader turns it on, so GUI imports through it match the rebuild (**C**, `notes/open_OD.md`)."
- `docs/writeup/02-main-platform.md`, the "Open questions" line cites #1 as "decompiler warnings in the MAIN fffb3dae family"; it stays valid until the fix is applied.

## New open items

- **Unknown calling convention:** `bcd_from_word`, `bcd_from_byte_div`, `bcd_to_word`, `bcd_to_byte` and `hex_digit_char` in SUB carry the decompiler warning "Unknown calling convention -- yet parameter storage is locked". Not investigated.
- **Disabled recording features in SUB V01.02:** the pause/resume and `g_sd_tmr6_period` code in `link_handle_frame` tests a local fixed at 0. The `sub_vSC.tsv` comment on `0xE412` ("chosen … from frame byte &7") should say that the value is always 0 in this version. Another firmware version may take the byte from the frame.
- **`fs_fread_sectors` `ffe467e1`** returns a count in R1 (used at `ffe467ba`) but is shown as `void`. It has no prototype row value yet.

## Counts

New rows: 0 (every address is already named, so there are no `oOD` tables). Proposed edits: 34 table cells, 3 struct field lines, 2 new structs, 7 volatile settings, 2 scripted prototypes, and text edits in 4 documents.
