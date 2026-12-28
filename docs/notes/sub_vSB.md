# SUB RAM 0x8000–0xBFFF: variable names (work list SB)

*Source: SUB RAM `0x8000`–`0xBFFF` (work list SB). Dated 2026-11-15. Cleaned copy of the workspace findings file.*

Outputs: `annotations/sub/sub_vSB.tsv` (102 rows: 70 C, 32 I), `annotations/sub/sub_vSB.spec` (3 structs, 7 flag enums).
Sources: `work/bundle/sub` (decomp, disasm), SUB ROM job templates `ffe372f4..`, and the MAIN builders of status frame A
(`disp_build_frame_a`, `disp_build_status_icons`, `disp_build_frame_a_meters`, `disp_tone_icon_a`, `disp_put_mem_empty`,
`disp_init_frame_a_tail`, `disp_build_frame_header` in `work/bundle/main`). The MAIN builders write `g_link_status_src_a[off]`,
which is the same offset as SUB `0xAFC2+off`. So the page-1 layout is confirmed from both sides.

Of the 300 work-list rows, 102 are named. The other 198 are either covered by a struct or array type on a named base
(page-1 fields, BT records, array interiors) or are false references (constants). None was left out for being opaque.
The full list is at the end.

## 1. Map

| Range | Content | Names |
|---|---|---|
| 0x9234–0x9237 | input startup timer, SD index-ready flag | `g_in_startup_tmr`, `g_sd_index_ready` |
| 0x923A, 0x963B–0x963E, 0x9642 | SD append-stream state, reply byte +0x43 | `g_sd_append_active/_slot`, `g_sd_stream_open`, `g_sd_reply_43` |
| 0x9743–0x9842 | directory strings of the second job-slot table (0x22F1C), 4 × 0x40 | `g_sd_job2_dir` |
| 0x9CC3 / 0xA0C3 / 0xA4C3 | data buffers of job slots 1–3, 1 KiB each (slot 0 = `g_sd_job_data` 0x98C3). From ROM templates ffe372f4 (9 dwords per slot, +0x20 = data ptr) | `g_sd_job_data1..3` |
| 0xA8C3 (256) | path of the file to play | `g_play_path` |
| 0xA9C3, 0xA9E2, 0xAB1B, 0xAB3A | **Bluetooth 0x1F-byte records** `sb_bt_dev_t {flag; addr[13]; name[17]}`: peer from MAIN, status text for MAIN (`sb_bt_status_t`), HFP device, scan/paired list [8] | `g_bt_peer`, `g_bt_status_text`, `g_bt_hfp_dev`, `g_bt_dev_list`, `g_bt_dev_count` (0xAC32) |
| 0xAA01–0xAA15 | BT command sequencer flags and timeouts (scan start/stop, init sequence, HFPAUDIO, RESTORE, MICEN, PLIST) | `g_bt_*` (see TSV) |
| 0xAA16 (256), 0xAB16 | AT command transmit buffer and a fault-injection counter (compared with [0xE302]; replaces the command's first byte with 'Z') | `g_bt_at_txbuf`, `g_bt_at_tx_count` |
| 0xAB17–0xAB1A | USB vendor upload enable, interrupt report bytes, upload done | `g_usb_*` |
| 0xAD2D/0xAD2E | page-2 frame waiting for its page-1 partner | `g_disp_rx_p2_pending(_flag)` |
| 0xAE0A / 0xAEE6 | last received page 1 / page 2 (0xDC each) | `g_disp_rx_p1` (`sb_disp_p1_t`), `g_disp_rx_p2` |
| 0xAFC2 / 0xB09E | display shadows: page 1 (struct) and page 2 (per-screen union, labels) | `g_disp_p1`, `g_disp_p2`, `g_disp_p2_*` |
| 0xB17A / 0xB256 | XOR change masks of page 1 / page 2 | `g_disp_chg_p1` (`sb_disp_p1_t`), `g_disp_chg_p2`, `g_disp_chg_p2_*` |
| 0xB332 (0xDC) | page-2 frame set aside when page 1 is F3/0x1B | `g_disp_rx_p2_f3_1b` |
| 0xB40E (0x2880) | 192 × 54 pixel buffer, 1 byte per pixel, rows of 0xC0 (ends at the page buffer 0xDC8E) | `g_disp_pixbuf` |

## 2. Display data path (confirmed)

- `link_handle_frame` stores the first status frame of a pair at RAM 0x103 and the second (the A frame, which carries
  the SD-job trailer) at 0x1DF. `link_store_disp_frames` then calls `disp_frame_store2(0x103)` (to 0xAD2E, flag 0xAD2D) and
  `disp_frame_store(0x1DF)` (to 0xAE0A, and 0xAD2E to 0xAEE6). So **page 1 = MAIN status frame A** and **page 2 = frame B**.
  Exception: when 0x1DF is F3/0x1B, frame B goes to 0xB332 and only bytes +2.. of frame A are copied into 0xAE0C, so the
  screen is kept.
- `disp_update` runs only when `rx_p1[0] == rx_p2[0]`. `disp_frame_diff` then copies both pages to 0xAFC2/0xB09E and
  writes the XOR masks to 0xB17A/0xB256 (one contiguous 0x1B8 image and mask). A change in p1 +0/+1, p2 +0/+1 or p1
  +0x9B..+0xBC (popup) sets `g_disp_full_redraw`.
- `ui_screen_dispatch`: p2[0] = 0xF1 → screen p2[1] (0x20..0x60); 0xF3 → menu layout p1[1]; 0xF0 → splash p1[1].
- `io_set_outputs_from_link` reads `rx_p1.busy_tx_a/b` (0xAE0E/0xAE0F). These are the per-band TX (bit1) and busy (bit2)
  states from MAIN, driving PORT8.0/8.2 (band A) and PORT6.4/PORTC.1 (band B), probably the TX/BUSY LEDs. **C** for the
  bits, **I** for LEDs.

## 3. Page-1 struct `sb_disp_p1_t` (0xDC). Work-list row → field

afc2 frame_kind, afc3 layout_id, afc4 icons1, afc5 icons2, afc6/afc7 busy_tx_a/b, afc8/afc9 mode_a/b, afca/afcb mod_a/b,
afcc/afcd meter_a/b, afce group_a, afcf/afd0 sql_a/b, afd1/afd2 smeter_a/b, afd3/afd4 vol_a/b, afd5 chnum_a, afd8 chnum_b,
afdb/afdc icons_a/b, afdd/afdf sqltype_a/b, afe1 group_b, afe2 name_a, b002 name_b, b022 freq_a (b025/b028/b029 = [3]/[6]/[7],
b028/b029 = sub-kHz pair), b02e freq_b (b031/b034/b035), b03a banner, b087 lcd_contrast (+0xC5).
The same offsets apply to `g_disp_chg_p1` (b17b..b215) and `g_disp_rx_p1` (ae0b, ae0e, ae0f).

Flag bits (all from the MAIN builders):
- +2 icons1: 0x08 AUTO DIALER, 0x10 APO (blinks near timeout), 0x20 sub-band mute ('M'), 0x40 key lock.
- +3 icons2: bits0-1 main band (1 B, 2 A; SUB band-select globals 0xE335/7/8/9 = (x&3)==1), 0x08 VOX, 0x20 BT on, 0x40 SD
  ready (MAIN g_link_state >= 3; blinks in 3/4/7, steady in 5/6/>=8). g_link_state follows the SUB card state (reply +0x40,
  forced to 1 until $index.dat is ready), so the SD icon is off with no usable card, blinks while $Index is read or after an
  aborted job, and is steady while the card is ready (idle) or a backup/restore runs (open_OB.md item 3).
- +6/+7 mode: bit0 text frequency, bit1 small font, bit2 name, bits3-6 VFO/WX/HOME/MEM.
- +8/+9: bits0-2 FM/AM, bit3 scan blink (drawn as the dot), bits5-6 shift.
- +0xA/+0xB: bit0 SQL knob, bit1 VOL knob, bits2-3 S-meter symbol (EE 0xB2), bits5-6 receive tag (audio_cfg.7 → 0x60,
  memlist ATT_B → 0x20/0x40).
- +0x19/+0x1A: bit4 BELL RINGER armed (settings_blk[0xE] / [0x1E] with a tone squelch), bit5 'X' (WX/memory scan skip).
- Union use in other modes: F0/09 splash text lines at +0x0B (10 chars) and +0x15. MAIN sends two copies of each frame
  (`src_a`/`src_a2`), which makes icons blink.
- The trailer (+0x86 len hex, +0xBD id, +0xBE..+0xC6 radio status, +0xC7 op, +0xC9 dir, +0xCA name) also lands in the
  page-1 shadow. Only +0xC5 (LCD contrast) is used by the display; the dimmer (+0xBF) and backlight colour (+0xBE) act on the DAC and port 6 directly (open_OI.md).

## 4. Page 2 (0xB09E), a per-screen union

Only the bytes with a dominant role are labelled. Row and line areas are named once at their base:
- header: b09e kind, b09f screen id, b0a0 keypad page, b0a1..b0a5 cursors/modes (meanings depend on the screen, see the TSV).
- F1/0x25 level columns b0a6..b0aa (peaks b0ab..b0af). F1/0x24 text lines b0a8 + n·0xB. SET grid: selection b0aa,
  button flags b0aa+idx (idx 1..12, bit4).
- lists: cursor b0ab, header b0b7..b0ba, rows b0da (stride 0x23 / 0x16 / 0x17 by layout; m04 keys b0db + n·0xA),
  mem list rows b0ac + n·0x23, popup b138..b13b.
- keyboards: field b0b2 (20 chars, F3/0x10), b118 (11 chars, mem tag), b0cc (entry digits); key flags b13e[40]
  (key 14 = b14c layout variant, key 26 = b158).
- scope: bars b0ad/b0b9/b0be selected by width mode b0e3 (its change byte b29b is named).

No struct was made for page 2, because its bytes overlap between screens (e.g. b0ab is a list cursor and also SET button 1
flags and a column peak). Every page-2 change byte that mirrors a named field is named `g_disp_chg_p2_<field>`.

## 5. Rows left unnamed (198)

- **False references / constants (not variables):** a500, a501, a502, a503, a50b (PRCR keys 0xA50x, MOV.W immediates);
  aa55 (journal mark 0xAA55); bb00 (immediate in usb_init); b000 and b103 (immediates/registers in ucs2_upcase);
  afe5 and b008 (address arithmetic `afc2 + row*0x23` in lay07). afc6/afc7 also come from index arithmetic, but they are
  real fields and are covered by the struct.
- **Covered by the `sb_disp_p1_t` type** (on afc2 / b17a / ae0a): afc3–afe2, b002, b022, b025, b028, b029, b02e, b031,
  b034, b035, b03a, b087; b17b–b1f2, b215; ae0b, ae0e, ae0f.
- **Interior of BT records:** a9c4 a9c8 a9cc a9d0 a9d1 a9d5 a9d9 a9dd a9e1 (g_bt_peer); a9e3 a9f0 (g_bt_status_text);
  ab1c ab20 ab24 ab28 ab29 ab2d ab31 ab35 ab39 (g_bt_hfp_dev); ab48 (g_bt_dev_list[].name).
- **Interior of other arrays:** a8c4 (g_play_path); aee7 aee8 (g_disp_rx_p2; aee8 = +2, tested ==1 on F3/0x11);
  b14c b158 (g_disp_p2_key_flags); b304 (g_disp_chg_p2_key_flags); b4ce…bf4e (14 pixel-row bases of g_disp_pixbuf,
  used by disp_pack_framebuffer).
- **Page-2 union interiors** (row/line/key/column members, see §4): b0a7 b0a9 b0ae b0af b0b0 b0b3–b0b6 b0be b0bf b0c7 b0c9
  b0cd b0ce b0d4 b0d5 b0db b0dc b0e1 b0e4 b0e5 b0ea b0eb b0ed–b0f2 b0f5 b0f8–b0fa b0fd–b103 b106 b108 b109 b10c b10d b113
  b116 b117 b11d b120–b123 b127 b12a b12b b130 b131 b139–b13b, and their change bytes b268 b26b b276 b281 b285 b287 b28c
  b2aa b2b1 b2cd.

## 6. Settings storage / SD / link

- Nothing in this range is backup content. The page-1 trailer bytes are the SD-job request (link_protocol.md 2.1) seen
  by the display shadow. `g_disp_p1.job_*` is only a copy; the SD layer reads `g_link_rx_frame`.
- SD: slot buffers 0x98C3/0x9CC3/0xA0C3/0xA4C3 are shared by both job-slot tables (templates ffe372f4 and ffe37384).
  `g_sd_index_ready` (0x9237) is the status byte `sd_get_status_byte` reports to MAIN. `g_sd_reply_43` (0x9642) goes into
  reply +0x43 but has no SUB writer.
- Bluetooth: the peer record comes from MAIN page-2 F3/0x11 bytes +0xA0 (name) / +0xB0 (address), but only when p2+2 == 1.
- `g_bt_at_tx_count` (0xAB16) with [0xE302] is a deliberate command-corruption hook (first byte → 'Z' every N commands),
  probably for testing. **I**
