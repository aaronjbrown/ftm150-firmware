# Open items, work list OK (questions 14–18), 2026-12-27

*Source: open questions 14, 15, 16, 17 and 18. Static reading of `work/bundle/{main,sub}` (disassembly first) and of the two flash images. Nothing was tested on a radio.*

How "all accesses" was searched, unless an item says otherwise: every disassembly line whose resolved reference is the address (this includes base register + offset); the raw flash for the 32-bit address as an immediate or pointer; and the callers of each function involved. Pointers computed at run time cannot be excluded completely by static reading.

## Q14. The last unlabelled MAIN variables

**Verdict: resolved, C.** The regenerated list has six rows classed `real`. One is a real table and is now named. The other five are false references, the same five that `open_OA.md` §7 left out.

**Evidence**

| Address | Result |
|---|---|
| `fff85aa0` | **Real: a table of 10 handlers**, named `g_rf_path_handler_tbl`. `rf_path_select` loads the base at MAIN fff8b62c, indexes it with a byte at fff8b634 and calls the entry at fff8b63b. The index is the byte at `0x30500` + band offset, plus 5 when `0x304F8` + band offset has bit 7 set (fff8b614–fff8b62a). Ten pointers fill `fff85aa0`–`fff85ac7`; `g_key_mode_handler_tbl` starts at `fff85ac8`. No named item lies in the range. It was known in prose (`main_rA.md`) but had no row; it shows up now because it has a default pointer label. |
| `00000400` | False. The immediate `#0x400` at MAIN fff96428 (value written to SCKCR3 `0x80026`), read back at fff96432, and at MAIN fff97f09 (EEPROM address written to `0x39AA4`). |
| `000386eb` | False. `g_entry_buf` − 2. `medit_backspace` copies word [i] to word [i−1] starting at i = `g_entry_len` ≥ 1 (MAIN fffa14ca, fffa14f3), so the lowest address written is `0x386ED`. `medit_name_trim` does the same only when the length is over 0x10 (MAIN fffa1581). `000386ec` is only a base register (MAIN fff9c9f5). |
| `00089160` | False. A base register in `clk_init_module_a16` (MAIN fff96526). The bytes accessed are `+3` = S12AD1_ADSAMPR and `+0xE` = S12AD1_ADSAM, both named. |
| `00030193` | False. MAIN fff98afa stores through (record pointer − 7) in `vfo_load_defaults`, that is byte +9 of the VFO record just written. The records start at `0x30198`, so the lowest address is `0x301A1`. |
| `0003fffc` | False. The end bound of the clear loop in `ram_clear_globals` (MAIN fff90e65, `CMP` at fff90e6b). |

**What is still unknown:** nothing. After the new row, a regenerated report still lists the five false references as `real`, because `unlabelled_classify.py` cannot tell them apart.

**Proposed edits**

- `annotations/main/main_merge.spec`, before the line `retype  fff85ac8 pointer[28] 112`, add: `retype  fff85aa0 pointer[10] 40` (the platform analyzer lays one `pointer` per slot, which the names table does not replace).
- The replacement text for `docs/open-questions.md`, `docs/workflow.md` and chapter 8 is given together with Q18.

## Q15. SUB→MAIN reply byte 0x41, bit 1

**Verdict: resolved, C.** Bit 1 means **"card full"**: a write came up short and the file system reported errno −11 (no free cluster). MAIN uses it only to show the popup "SD Card Full". However, the writer that SD backups use never sets it.

**Evidence: writers of `SUB 0x9640` bit 1.** All 47 `#0x963f` base immediates in the disassembly match the 47 raw occurrences in flash, so there is no use in undisassembled code.

| Effect on bit 1 | Where |
|---|---|
| set | `sd_write_file` SUB ffe6b8e8, `rec_fwrite_msg` SUB ffe6c893, `sd_append_fwrite` SUB ffe6cc72. Each is reached only when `fs_fwrite` returned fewer bytes than asked **and** `fs_get_errno()` = −11 (`CMP #-0xb` at ffe6b8de, ffe6c888, ffe6cc67) |
| cleared | `sd_job_reset_on_removal` SUB ffe684be (whole byte = 0); `sd_index_rebuild` SUB ffe68344 (whole byte = `0x40`, on every exit); RAM clear at boot |
| kept | every `AND #0xc3` (clears bits 2–5 only) and every `BSET`/`BCLR` of bits 2–6 in `link_handle_frame`, `sd_job_dispatch`, `sd_job_read`, `play_open`, `play_stop`, `link_build_reply` |

Errno −11 is "no space": `fs_fwrite_core` sets it when the cluster allocator succeeds but returns cluster 0 (SUB ffe46d49), and `fs_dir_add_cluster` does the same (SUB ffe4f433). `fs_fat_alloc_cluster` returns 0 after scanning the whole FAT (SUB ffe52bcf).

**Evidence: MAIN.** `link_parse_sub_frame` copies `0x37199` to `0x395C2` (MAIN fffb0714–fffb071d) and `link_st_reset` clears it (MAIN fffabff6). The **only reader** is `link_sm_poll`: `BTST #0x1` at MAIN fffabf52, reached when the link state is ≥ 4 and not 7, SUB reports a state ≥ 4 and the job result has bit 6 (`0x40`, job failed). It then calls `disp_popup_sd_full` (message `0x1F`, "SD Card Full"). In both cases it goes on to `link_abort` (link state 7).

**Backups do not set the bit (C).** MAIN writes with ops 5 and 6, type 1. `sd_job_write` sends those to `sd_stream_write` (SUB ffe6b916), which returns −1 on a short write but neither reads the errno nor touches `0x9640`. The three functions that do set the bit are reached as follows:

- `sd_write_file`: type 1 ops 1–3 (`sd_job_write`), type 4 (`sd_job_write_extbuf`), types 5/6 (`sd_rec_job_start`), and `sd_index_rebuild` with its recovery helpers, which then overwrites the byte with `0x40`.
- `rec_fwrite_msg`: a voice recording, started by types 5/6.
- `sd_append_fwrite`: the append stream, opened by type 2.

MAIN V01.03 sends only types 0 and 1 and ops 5, 6, 0x0C, 0x0D, 0x11, 0x50 and 0x73 (see Q17). So with this firmware pair the "SD Card Full" popup cannot appear: a backup to a full card fails with job result `0x40` and takes the ordinary abort path. This is C from the code, and worth confirming with a full card.

**What is still unknown:** which message the user does see when a backup hits a full card (the abort path from MAIN fffb4057 and fffb4061 was not traced to its text).

**Proposed edits**

| file | address | column | old | new |
|---|---|---|---|---|
| sub/sub_sd.tsv | 9640 | comment | `reply +0x41: bit1 write error, bit2 recording, bits3-5 mode flags, bit6 cleared on ack` | `reply +0x41: bit1 fwrite failed with errno -11 (card full; set by sd_write_file, rec_fwrite_msg, sd_append_fwrite, but not by the backup writer sd_stream_write), bit2 recording, bits3-5 play mode flags, bit6 index rebuild done (cleared on ack)` |
| main/main_backup.tsv | 395c2 | comment | `SUB frame +0x41 SD flags` | `SUB frame +0x41 SD flags; bit1 = card full, read only by link_sm_poll (with job result 0x40 -> popup "SD Card Full")` |

- `docs/notes/link_protocol.md`, old: `| 0x41 | `[0x9640]` | `37199`->`395C2` | SD flags | CONFIRMED |` new: `| 0x41 | `[0x9640]` | `37199`->`395C2` | SD flags; bit 1 = card full (errno −11), the only bit MAIN reads (open_OK.md) | CONFIRMED |`
- `docs/writeup/05-main-sub-link.md`, add after the `0x40` row of §5.5: `| `0x41` | SD flags. Bit 1 = card full; MAIN reads only this bit, to show "SD Card Full" after a failed job. The backup writer (`sd_stream_write` SUB ffe6b916) does not set it | **C** |`
- `docs/writeup/05-main-sub-link.md`, old: `handlers), #15 (SUB→MAIN byte `0x41` bit 1), #16 (SD states 4 and 5)` new: `handlers)`
- `docs/open-questions.md`: remove section 15 and its contents row. If numbers must stay stable, replace the body with: `Resolved: bit 1 is "card full" (fwrite errno −11). MAIN reads it only in `link_sm_poll`. See `notes/open_OK.md`.`

## Q16. SUB SD states 4 and 5

**Verdict: resolved, C, for what happens. The intended meaning of 4 is not recoverable from these images (I).** SUB V01.02 **never writes 4** (nor 2 or 3) to `g_sd_state`. MAIN's handling of 4 is unused with this SUB version.

**Evidence: every write of `SUB 0x963F`** (same search as Q15)

| Value | Where | Condition |
|---|---|---|
| 0 | startup clear of the zeroed section `0x4`–`0xE1D0` (section table at SUB ffe3d964) | boot |
| 1 | `sd_job_reset_on_removal` SUB ffe684b5 | `sd_task` sees the card go from mounted to unmounted |
| 1 | `sd_index_rebuild` SUB ffe66797 and ffe66c5f | creating the folders failed |
| 5 | `sd_index_rebuild` SUB ffe66c73 | folders present or created (before the index itself is written) |
| 5 | `link_build_reply` SUB ffe414a8 | a job failed (reply `0x42` & `0x48`) and the state is not 1 |
| 5 | `link_build_reply` SUB ffe415a3 | last chunk of read data sent and the state is not 1 |
| 5 | `link_build_reply` SUB ffe416b4 | job acknowledged, the state is not 1 and `[0x25E28]` ≠ 3 |
| 6 | `sd_job_dispatch` SUB ffe68bed | type 1, ops 1–3 and 5–9 start (write) |
| 7 | `sd_job_dispatch` SUB ffe6891b | type 0, ops 0x0A–0x10 start (read) |

Ops 0x11, 0x50 and 0x73 do not set 6 or 7. `sd_index_rebuild` runs from `sd_task` on the mount edge, from a delayed request (`[0x9239]` = 3; its only writer `sd_request_reindex` ffe66668 is uncalled) and from op 0x73.

**What MAIN receives.** `link_build_reply` copies the state to reply byte `0x40`. When `g_sd_index_ready` (`0x9237`) is 0 it replaces 2, 3, 4 or 5 with 1 (SUB ffe41321–ffe4135d). Reads and writes (6, 7) are not masked. That filter is the only place in SUB that mentions 2, 3 or 4.

```mermaid
stateDiagram-v2
    [*] --> S0: boot
    S0 --> S5: card mounted, folders OK
    S0 --> S1: card mounted, folder creation failed
    S1 --> S5: card mounted or op 0x73, folders OK
    S5 --> S6: write job
    S5 --> S7: read job
    S6 --> S5: acknowledged or failed
    S7 --> S5: last chunk sent or failed
    S5 --> S1: card removed
    S6 --> S1: card removed
    S7 --> S1: card removed
```

**MAIN's reaction (C)**

- `link_sm_poll` (MAIN fffabf24): link state ≥ 4 and SUB < 4 → clear the job result and take SUB's value (0 or 1) as the link state, whose handler is `link_st_reset`. This is how card removal is noticed, and the only way out of link state 7.
- `link_wait_sub_ready` (MAIN fffac014), after a 40-tick timeout: SUB = 5 → `link_start_index_read`; SUB = 4 → link state 4; any other value → keep waiting.
- Link state 4 is therefore reached only through `link_start_index_read` (MAIN fffac061), which writes 4 directly and installs the `$Index` read handler. The table handler `link_st4_wait_card` (MAIN fffac051) is never installed. Link state 3 (`link_st3_follow_sub`) needs SUB = 3 and is unreachable too.

**What is still unknown:** what 4 was meant to be. MAIN waits in it for 5 without a timeout, and SUB's filter treats it as "card there, index not ready", which would fit "card mounted, index being built" (I). No code or string says so.

**Proposed edits**

| file | address | column | old | new |
|---|---|---|---|---|
| sub/sub_sd.tsv | 963f | comment | `reply +0x40: 1 no card/reset, 5 idle, 6 writing, 7 reading` | `reply +0x40: 0 boot, 1 no card/reset/folder error, 5 ready/idle, 6 writing, 7 reading; 2, 3 and 4 are never written (open_OK.md)` |
| main/main_backup.tsv | fffac014 | comment | `After timeout: SUB SD state 4 -> link state 4; state 5 -> read $Index (link_start_index_read)` | `After timeout: SUB SD state 5 -> read $Index (link_start_index_read); state 4 -> link state 4 (never reported by SUB V01.02)` |
| main/main_backup.tsv | fffac051 | comment | `Link state 4: when SUB SD state becomes 5 -> link_start_index_read` | `Link state 4 table handler: when SUB SD state becomes 5 -> link_start_index_read. Unreached with SUB V01.02: SUB never reports 4, and link_start_index_read sets state 4 but installs its own handler` |
| main/main_backup.tsv | 37198 | comment | `SUB frame +0x40: SUB SD/job state (<4 not ready, 4, 5 = card ready; meanings I)` | `SUB frame +0x40: SUB SD state (0/1 no usable card, 5 ready, 6 writing, 7 reading; 4 is handled by MAIN but never sent by SUB V01.02)` |

- `docs/notes/link_protocol.md`, old: `SUB SD/job state (MAIN treats <4 as "not ready", 4/5 as states; `fffac014`) | CONFIRMED (copy), meaning INFERRED |` new: `SUB SD state: 0 boot, 1 no usable card, 5 ready, 6 writing, 7 reading; SUB never sends 2–4 (open_OK.md) | CONFIRMED |`
- `docs/writeup/05-main-sub-link.md`, old: `SUB SD state: 1 reset/no card, 5 idle after an acknowledged job, 6 writing, 7 reading; MAIN treats values below 4 as "not ready" | **C** (SUB's writers), **I** (what state 4 means to MAIN) |` new: `SUB SD state: 0 boot, 1 no usable card, 5 ready, 6 writing, 7 reading; MAIN treats values below 4 as "not ready". MAIN also handles 4, but SUB V01.02 never sends it | **C** |`
- `docs/open-questions.md`: remove section 16 and its contents row, or replace the body with: `Resolved: SUB V01.02 never writes 4; 5 means the card is ready. MAIN's branches for 4 are unused. See `notes/open_OK.md`.`

## Q17. The USB vendor requests 0xD1–0xD4, end to end

**Verdict: resolved for this firmware pair, C; the purpose is I.** SUB contains a complete **PC → card file path**: the PC sends up to `0x18FFF` bytes over USB, and SUB can write them to a file that MAIN names. It is **dormant**: MAIN V01.03 never enables it on purpose and never sends the commands that would use it. It is not a firmware-update path.

**Correction to the question.** SD op `0x12` is the *opposite* direction: `sd_job_read_whole_file` (SUB ffe69056) reads a file from the card into `0x070E1000`. The job that writes the buffer to a file is **type 4, ops 1–3** (`sd_job_write_extbuf` SUB ffe68f0b).

**Descriptors (C, RAM `0xE303`–`0xE334`, initial data at SUB ffe3de9f).** USB 2.00, class `0xFF`/`0x01`/`0x00`, VID `0x26AA`, **PID `0x0000`**, bcdDevice 1.00, no strings. One configuration, self-powered, 500 mA. One vendor interface (`0xFF`/`0x01`/`0xFF`) with EP2 OUT bulk 64 and EP1 IN interrupt 64, interval 25. It is not a DFU, mass-storage or serial class.

**Requests** (`usb_ctrl_request` SUB ffe71252). It dispatches on `bRequest` alone; `bmRequestType` is never checked, so direction is what the handler does.

| Request | Direction | Checks | Effect |
|---|---|---|---|
| `0xD1` | no data stage | `[0xAB17]` = 1, else pipe 1 is stalled and the request is STALLed (ffe713ca). Length = `wValue` + low byte of `wIndex` << 16; must be ≤ `0x18FFF` (ffe71339) | Write pointer = `0x070E1000`, length → `0x5A1D8`, state `0x5A1D4` = 1, bulk pipe enabled, start callback. If too long: state 0 and bulk pipe stalled, but the request itself is still ACKed |
| `0xD2` | no data stage | **none** (not even `[0xAB17]`) | State = 2, bulk pipe stalled, `[0xAB1A]` = 1 (no reader), end callback |
| `0xD3` | no data stage | none | `wValue` → `0xE444`; no reader found |
| `0xD4` | device → host, 1 byte | none | Returns `[0xAB19]`, the report level |

**Bulk data.** `usb_pipe1_rx` (SUB ffe7110f) stores packets only in state 1 and only while offset + packet size ≤ `0x19000` (ffe71166); otherwise it drops them. It does not compare against the announced length, and nothing checks at `0xD2` that all bytes arrived.

**Callbacks.** `link_init` registers them (SUB ffe402b0–ffe402c0).

1. Start, SUB ffe41728: `[0xF064]` = the length (SUB ffe71870 returns `[0x5A1D8]`; the existing comment "empty function" is wrong) and `[0x2C3]` = 0.
2. The next reply frame tells MAIN: `0x42` bit 2 set and the length as 6 hex digits at `0x52` (SUB ffe4138d–ffe413aa, ffe416c0–ffe416fb), once.
3. MAIN is expected to send op `0x13`. SUB does not submit it as a job (ffe40d11); it holds the id.
4. End, SUB ffe4173e: `[0x2C3]` = 1. `link_build_reply` now echoes the op `0x13` id at `0x4E` (SUB ffe413e3–ffe4142c). So op `0x13` means **"tell me when the USB upload has finished"**.
5. MAIN could then send type 4, op 1 (`"w"`), 2 (`"a"`) or 3 (`"r+"` with seek), with folder and name in the usual frame fields. `sd_job_submit` appends `.dat` for folders 1, 3 and 4.

**MAIN never does its part (C).**

- Only seven opcodes are ever stored in `g_link_opcode` (`0x395D1`): 5 (fffac102), 6 (fffac0f5), 0x0C (fffac260, fffac865), 0x0D (fffac26d, fffac6fb), 0x11 (fffac1b8, fffac9d3), 0x50 (fffac5d9), 0x73 (fffac5c8). No `0x12`, no `0x13`.
- `g_link_p1` (`0x395D2`), which SUB uses as the job type, is only ever 0 or 1. No type 4. So **no file name exists** for an upload.
- `link_send_frame` is the only code that fills frame bytes `0xC7`/`0xC8` (MAIN fffa6cb6, fffa6cbc; the "no job" path writes 0). Frames sent without that trailer are kinds that SUB does not read it from: `disp_build_frame_header` gives frame B only F0/60, F3/20 and F1/non-zero.
- Reply byte `0x42` bit 2 is stored in `0x395C3`, whose only reader tests bit 6 (MAIN fffabf44).

**Who sets bit 6 of `usb_set_report_level`? Nobody on purpose.** Its argument is status-frame byte `0xC5` (SUB ffe40a4e). `link_send_frame` fills that byte from `0x3980D`, **LCD CONTRAST** (MAIN fffa6c71–fffa6c80). SUB's display code also uses byte `0xC5` as a level 0–9 (`g_disp_p1` + `0xC5`, `disp_update_backlight_level` SUB ffe733c5). The menu keeps the value at 1–9 (MAIN fffb1e1b), so bit 6 is always 0 and `0xD1` is always refused. The two uses of one byte conflict; the USB one looks like a leftover (I). A side effect is that the USB report follows the contrast setting: flag = bit 2, level 50 for contrast 1/5/9, 90 for 2/6 and 10 for the rest.

No direct access clamps `0x3980D`, so a value of `0x40` or more written raw into EE `0xBB` might enable `0xD1` at the next start (I, not traced through the boot load). Even then MAIN would not save the data.

**Not a firmware-update path (C for the absence).** The buffer immediate `0x070E1000` occurs in four places only: `usb_init`, request `0xD1`, `sd_job_write_extbuf` and `sd_job_read_whole_file`. Only the third reads the buffer, and it writes a file.

**What is still unknown:** what the upload was for, and in which radio. The size limit and the three write modes fit a general file transfer; no string or format check hints at the content. Whether the USB port is wired on this board was not checked.

**Proposed edits**

| file | address | column | old | new |
|---|---|---|---|---|
| sub/sub_rS1.tsv | ffe41728 | name | `link_cb_op13_clear` | `link_cb_usb_upload_start` |
| sub/sub_rS1.tsv | ffe41728 | confidence | `I` | `C` |
| sub/sub_rS1.tsv | ffe41728 | comment | `callback registered via ffe718b4 (slot 0x5A3FC): [0xF064]=result of ffe71870, [0x2C3]=0 (op 0x13 ack flag, link_protocol.md)` | `USB upload-start callback (slot 0x5A3FC, registered by link_init, called on vendor request 0xD1): [0xF064] = upload length from ffe71870, [0x2C3] = 0` |
| sub/sub_rS1.tsv | ffe4173e | name | `link_cb_op13_set` | `link_cb_usb_upload_end` |
| sub/sub_rS1.tsv | ffe4173e | confidence | `I` | `C` |
| sub/sub_rS1.tsv | ffe4173e | comment | `callback registered via ffe718f1 (slot 0x5A400): sets [0x2C3]=1 (op 0x13 ack flag)` | `USB upload-end callback (slot 0x5A400, registered by link_init, called on vendor request 0xD2): [0x2C3] = 1, which lets link_build_reply acknowledge op 0x13` |
| sub/sub_rS1.tsv | f064 | name | `g_link_op13_value` | `g_link_usb_upload_len` |
| sub/sub_rS1.tsv | f064 | confidence | `I` | `C` |
| sub/sub_rS1.tsv | f064 | comment | `set by link_cb_op13_clear (from ffe71870), sent by link_build_reply` | `length of the USB upload just started (link_cb_usb_upload_start); link_build_reply sends it once as 6 hex digits at reply +0x52 with +0x42 bit2, then clears it` |
| sub/sub_rS1.tsv | 2c3 | name | `g_link_op13_flag` | `g_link_usb_upload_ended` |
| sub/sub_rS1.tsv | 2c3 | confidence | `I` | `C` |
| sub/sub_rS1.tsv | 2c3 | comment | `op 0x13 acknowledge flag: link_cb_op13_set=1, link_cb_op13_clear=0, read by link_build_reply` | `USB upload finished: 0 on request 0xD1, 1 on request 0xD2; link_build_reply echoes the id of a pending op 0x13 only when 1` |
| sub/sub_rS2.tsv | ffe71870 | name | `usb_cb_stub` | `usb_get_upload_len` |
| sub/sub_rS2.tsv | ffe71870 | type | `void usb_cb_stub(void)` | `uint usb_get_upload_len(void)` |
| sub/sub_rS2.tsv | ffe71870 | comment | `Empty function (called by the USB upload-start callback ffe41728)` | `returns the upload length [0x5A1D8] (caller: the upload-start callback ffe41728)` |
| sub/sub_rS2.tsv | ffe71742 | confidence | `I` | `C` |
| sub/sub_rS2.tsv | ffe71742 | comment | `From link_handle_frame: bit2 -> [0xAB18], bits0-1 -> level 10/50/90 ([0xAB19]), bit6 -> USB enable flag [0xAB17]` | `From link_handle_frame, frame byte +0xC5: bit2 -> [0xAB18], bits0-1 (1, 2, other) -> level 50/90/10 ([0xAB19]), bit6 -> USB upload enable [0xAB17]. MAIN V01.03 sends LCD CONTRAST (1-9) in this byte, so bit6 is never set in normal use` |
| sub/sub_sd.tsv | ffe68f0b | confidence | `I` | `C` |
| sub/sub_sd.tsv | ffe68f0b | comment | `type 4 ops 1-3: write from external buffer 0x070E1000, length [0x5A1D8]` | `type 4 ops 1/2/3: write the USB upload buffer 0x070E1000, length [0x5A1D8], to a file (mode "w" / "a" / "r+" with seek). MAIN V01.03 never sends type 4` |
| sub/sub_sd.tsv | ffe69056 | comment | `op 0x12: read file in 1 KiB pieces into 0x070E1000` | `op 0x12: read a whole file (card -> buffer) in 1 KiB pieces into 0x070E1000. MAIN V01.03 never sends op 0x12` |

- `annotations/sub/sub_vSB.spec`, line `0xC5 byte backlight`: the source is MAIN LCD CONTRAST (`0x3980D`), so rename the member to `lcd_contrast` and change its comment to `LCD CONTRAST 1..9 from MAIN 0x3980D (disp_update_backlight_level -> 0xE1CE -> LCD command); also read by usb_set_report_level`.
- `docs/notes/link_protocol.md`, old: `| 0x13 | (SUB-side special case) | | | SUB does not dispatch it from a status frame; it is acknowledged via `[0x2C3]` | CONFIRMED (SUB code), meaning unknown |` new: `| 0x13 | (SUB-side special case, never sent by MAIN) | | | wait for the end of a USB upload: acknowledged when vendor request 0xD2 sets `[0x2C3]` (open_OK.md) | CONFIRMED (SUB code) |`
- `docs/notes/sub_rS2.md`, old: `is exactly the buffer that SD job type 4 (`sd_job_write_extbuf`, which writes length `[0x5A1D8]`) and op 0x12 use. So a PC can push a file (up to 100 KiB, which is enough for a 0x18000 CLN image) over USB, and MAIN can then have SUB write it to the card. **C** for the buffer and length match. **I** for the end-to-end flow, since the callbacks `ffe41728`/`ffe4173e` were not traced.` new: `is the buffer that SD job type 4 (`sd_job_write_extbuf`) writes to a file; op 0x12 reads a file into it. The path is complete on SUB but dormant: MAIN V01.03 never sets the enable bit and never sends type 4 or op 0x13. **C**, see open_OK.md Q17.`
- `docs/writeup/06-sub-platform.md` §6.7, old: `That is the same buffer that SD job type 4 and op `0x12` use, so **a PC could push a file over USB and have SUB write it to the card**. **C** (the buffer match), **I** (the end-to-end flow; the callbacks SUB ffe41728/ffe4173e are not traced).` new: `SD job type 4 (`sd_job_write_extbuf` SUB ffe68f0b) writes that buffer to a file, so SUB has a complete **PC-to-card file path**. It is dormant: the enable bit sits in the frame byte that MAIN fills with LCD CONTRAST (1–9), so it is never set, and MAIN never sends the commands that would save the data. **C** It is not a firmware-update path. **C** The device reports VID `0x26AA`, PID `0x0000` and a vendor class. **C**`
- `docs/writeup/06-sub-platform.md`, old: `#11 (X-RPT), #16 (SD states 4 and 5), #17 (the USB `0xD1` flow), #18 (unlabelled SUB variables)` new: `#11 (X-RPT)`
- `docs/writeup/07-sd-and-backup.md`, old: `Open questions: [../open-questions.md](../open-questions.md) #16 (SD states 4 and 5), #17 (the USB-to-card path); the FAT library's vendor is an open point in` new: `Open questions: the FAT library's vendor is an open point in`
- `docs/open-questions.md`: remove section 17 and its contents row, or replace the body with: `Resolved: a complete but dormant PC-to-card file path; MAIN V01.03 never enables or uses it. Op `0x12` reads the card, it does not write. See `notes/open_OK.md`.`

## Q18. The last unlabelled SUB variables

**Verdict: resolved, C.** The regenerated list has three rows classed `real`. None is a separate variable. `open_OC.md` had already ruled out all three.

| Address | Result |
|---|---|
| `000f423f` | False: decimal 999999, the display limit in `fs_utoa_dec` (SUB ffe4ee9b) and `disp_fmt_mb` (SUB ffe80c99). Both compare with 1000000 just before. |
| `0005bac9` | Second byte of `g_rt_loc_tab_5bac8`. The only reference is the pointer at SUB ffe3f790, initial data for `0x5BA8C`, between pointers to `0x5BAC8`. |
| `0005bb11` | The same in the next C-library locale block: second byte of `g_rt_loc_tab_5bb10`, referenced only from SUB ffe3f7d8 (initial data for `0x5BAD4`). |

Both tables are 4 zero bytes. The next block starts at `0x5BACC` (`02 00 01 01`) and `0x5BB14` (`02 08 02 02`); the existing comments wrongly count those words as part of the tables. With a `byte[4]` type the two interior rows disappear from the report. No other named item lies in `0x5BAC8`–`0x5BACB` or `0x5BB10`–`0x5BB13`.

**What is still unknown:** the C-library role of the two 4-byte tables (stays I).

**Proposed edits (Q18, and the counts for Q14)**

| file | address | column | old | new |
|---|---|---|---|---|
| sub/sub_vSC.tsv | 5bac8 | type | (empty) | `byte[4]` |
| sub/sub_vSC.tsv | 5bac8 | comment | `C-library locale state table (02 00 01 01 at +4) referenced from the pointer block at 0x5BA84 (+4, +8 as 0x5BAC9, +0xC..+0x18)` | `C-library locale bytes (4 zero bytes, up to the next block at 0x5BACC) referenced from the pointer block at 0x5BA84 (+4, +8 as 0x5BAC9, +0xC..+0x18)` |
| sub/sub_vSC.tsv | 5bb10 | type | (empty) | `byte[4]` |
| sub/sub_vSC.tsv | 5bb10 | comment | `C-library locale state table (02 08 02 02 at +4) referenced from the pointer block at 0x5BACC (+4, +8 as 0x5BB11, ...)` | `C-library locale bytes (4 zero bytes, up to the next block at 0x5BB14) referenced from the pointer block at 0x5BACC (+4, +8 as 0x5BB11, +0xC..+0x18)` |

- `docs/open-questions.md`: remove sections 14 and 18 and their contents rows. If numbers must stay stable, use the title `The last unlabelled MAIN variables` for 14 with the body `Resolved: the regenerated list had six rows. One was a real table (`g_rf_path_handler_tbl` MAIN fff85aa0); five are false references. See `notes/open_OK.md`.`, and the title `The last unlabelled SUB variables` for 18 with the body `Resolved: the regenerated list had three rows, all false or interior references. Another 1019 SUB ROM addresses are pointer targets only (glyph bitmaps) and are not named on purpose. See `notes/open_OK.md`.`
- `docs/workflow.md`, old: `When this repo was built, MAIN had 5 and SUB 18 real unlabelled variables left.` new: `No real variable is left unlabelled. The report still classes a few false references as `real` (MAIN `400`, `386eb`, `89160`, `30193`, `3fffc`; SUB `f423f`); `docs/notes/open_OK.md` explains each one.`
- `docs/writeup/08-tooling-history.md`, add after the row `| … after the open-items round | 5 | 18 |` (which is a dated record and can stay): `| … regenerated with extension 0.5.0, then settled (2026-12) | 6 → 0 | 3 → 0 |`

## New open items

- **Full card during a backup.** `sd_stream_write` (SUB ffe6b916) does not set the card-full flag, so MAIN's "SD Card Full" popup looks unreachable. Confirm on a radio, and trace which message appears instead.
- **Voice recorder and append stream.** They start from job types 5/6 and 2, which MAIN V01.03 never sends, and playback control needs frame kind `0xF9`, which `disp_build_frame_header` never builds. Chapters 6 and 7 describe them as services; they may be dormant like the USB path (I, not checked further).
- **Name of `disp_update_backlight_level`** (SUB ffe733c5): its input is LCD CONTRAST, so "backlight" is probably wrong.
