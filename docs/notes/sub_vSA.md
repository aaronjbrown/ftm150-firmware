# sub_vSA: SUB RAM below 0x8000 (work list SA, 167 rows)

*Source: SUB RAM below `0x8000` (work list SA). Dated 2026-11-14. Cleaned copy of the workspace findings file.*

Names: `annotations/sub/sub_vSA.tsv`. There is no spec fragment because no new type was needed.

## Main result: most of the work list is false references

I sorted every `; ref` in `work/bundle/sub/disasm.asm` for the 167 addresses by operand form:

| Kind | Rows (about) | Example | Meaning |
|---|---|---|---|
| Stack slot `0xNNNN[SP]` | 0x1494–0x1499, 0x1768–0x17ae | `MOV.B #0x0,0x1497[SP]` | locals of `sd_index_rebuild` (frame > 0x17B0 bytes) |
| Struct field `0xNNN[Rn]`, base unknown | 0x200–0x2c6 in `sd_*`/`sdhi_*` | `MOVU.W 0x2c6[R1]` | fields of `g_sd_card` (0x22B7C): CSD +0x201, CID +0x211, SCR +0x221, switch status +0x269..0x286, RCA +0x2AA, +0x2AC, resp +0x2B0..0x2BE, type +0x2C0, +0x2C4, +0x2C6 |
| Struct field | 0x234–0x23c, 0x442–0x468 in `fs_*` | `MOV.B #0x0,0x442[R1]` | FILE struct (0x468 B, `g_fs_files`) fields: +0x234/+0x236 dirent time/date, +0x238 sector buffer, +0x442..+0x466 flags/positions/cluster map |
| Struct field | 0x100c, 0x100d, 0x1620–0x1632, 0x60c, 0x617 | `MOV.B #0x0,0x1630[R1]` | fs volume/path context (+0x100c path, +0x1630..0x1632 journal flags), dir-entry pointer +0xb attr bits |
| Framebuffer row offsets | 0x1080–0x1d40 (step 0xC0) | `MOVU.B 0x1080[R2]` (real target 0xC48E) | `disp_pack_framebuffer` row offsets into the 0xB40E-area display image |
| Immediate constants | 0x200, 0x206, 0x301, 0x31d, 0x3e8, 0x3ff, 0x400, 0x401, 0x468, 0x600, 0x800, 0xbb7, 0xbb8, 0xfff, 0x1000, 0x1200, 0x1770, 0x1d4b, 0x1e00, 0x2d0 | `MOV.W #0xbb8,[R14]` | sector size, struct sizes, timer reloads, DAC mid-scale 0x800, masks, register values |

None of these is a global. I did **not** name them. The integrator may want to define the FILE, `g_sd_card` and fs-context structs elsewhere, and treat the leftover `DAT_` labels in these ranges as junk. Several of them (0x2c6–0x12c3) fall inside the new `g_link_rx_ring` array.

## Real globals: the MAIN link (SCI2) block at 0x2E–0x1AC3

Here `RESOLVED` references (a base register loaded with `MOV.L #addr`) show the address is absolute.

| Address | Name | Contents |
|---|---|---|
| 0x2E | `g_link_disp_frame_dirty` | "frame copy changed" retry flag between `link_handle_frame` and `link_store_disp_frames` |
| 0x2F / 0x30 | `g_link_bt_c2_connect` / `_prev` | status byte 0xC2 bit0 and its previous value (detects the rising edge for BT connect) |
| 0x31..0x102 | `g_link_reply_frame` byte[0xD2] | SUB->MAIN reply. The layout is in the TSV comment and adds to link_protocol.md §2.2: +0x3E/+0x3F carry SUB firmware version "01"/"02" (hex-parsed from ROM string ffe00100+0x10/+0x13), and +0x52..0x57 carry `g_link_usb_upload_len` as 6 hex chars |
| 0x103..0x1DE | `g_link_disp_frame_a` byte[0xDC] | first frame of a display pair (a non-status frame) |
| 0x1DF..0x2BA | `g_link_disp_frame_b` byte[0xDC] | second frame (a valid status frame); F3 1B marks the raw-copy special case |
| 0x2BB/0x2BC/0x2BD | `g_link_wr_chunk_len/idx/cnt` | header of the FF 01 data frame (bytes 3/4/5) |
| 0x2BE/0x2BF/0x2C0 | `g_link_rd_last_len/chunk_idx/chunk_cnt` | read-back chunking state (reply +0x4F/+0x50/+0x51) |
| 0x2C1 | `g_link_rx_again` | run assemble+handle a second time after an FF frame |
| 0x2C2, 0x2C3 | (already named) `g_link_data_id`, `g_link_usb_upload_ended` | |
| 0x2C4..0x12C3 | `g_link_rx_ring` byte[0x1000] | port 0 RX ring |
| 0x12C4..0x1AC3 | `g_link_tx_ring` byte[0x800] | port 0 TX ring |

The compiler addresses the two frame copies from one base (0x103, with +0xDC for frame b), so they are one object in the source. I named them as two arrays so the decompiled code reads better. 0x103 is not on the work list. I added it as the array base for row 0x105, and row 0x1E0 is interior to frame b.

### ROM serial-port table `ffe36fd8` (4 × 12 B, LE)

Each entry is `{u32 rx_buf, u32 tx_buf, u16 rx_size, u16 tx_size}`. `serial_init_all` copies it into `g_serial_rings` (0xF070, stride 0x18: +4 rx, +8 tx, +0xC/+0xE sizes, +0x10/+0x12 tx head/tail, +0x14/+0x16 rx head/tail).

| Port | RX | TX | Use |
|---|---|---|---|
| 0 | 0x2C4 (0x1000) | 0x12C4 (0x800) | SCI2, MAIN link |
| 1 | 0x1AC4 (0x100) | 0x1BC4 (0x40) | ? |
| 2 | 0x1C04 (0x100) | 0x1D04 (0x40) | SCI6, Bluetooth module (`bt_*` calls serial_open/read/write(2)) |
| 3 | 0x1D44 (0x100) | 0x1E44 (0x40) | ? (ends at 0x1E84 = `g_fs_fat_cache_buf`) |

I left the port 1–3 buffers unnamed because they are not on the work list. Suggested names: `g_bt_rx_ring` at 0x1C04 and `g_bt_tx_ring` at 0x1D04.

## Rows left unnamed

All 167 rows were checked. 0x2E, 0x2F, 0x30, 0x31, 0x1DF, 0x2BB–0x2C1, 0x2C4 and 0x12C4 are named, together with the extra base 0x103. Rows 0x32–0x84 are interior to the reply frame, 0x105 to frame a and 0x1E0 to frame b. Every other row is a stack, field or constant false reference (table above).

## Bearing on settings, the SD backup and the link

- The read-back of SD data to MAIN works in 64-byte chunks: total = ceil(len/0x40), the index is 1-based, and the last chunk length is in +0x4F. This is confirmed in `link_build_reply`.
- Writes from MAIN arrive in FF 01 frames of up to 0x40 bytes × 16 chunks, assembled at `g_sd_request`+0x21. The job is submitted when idx >= total.
- None of these globals is settings storage.
