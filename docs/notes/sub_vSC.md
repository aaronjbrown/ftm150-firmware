# SUB RAM variables 0xC000-0x7FFFF + peripherals (work list SC)

*Source: SUB RAM `0xC000`–`0x7FFFF` and peripherals (work list SC). Dated 2026-11-15. Cleaned copy of the workspace findings file.*

Names: `annotations/sub/sub_vSC.tsv` (215 rows: 158 C, 57 I). Types: `annotations/sub/sub_vSC.spec` (`sc_sd_job_hdr_t`,
`sc_sd_io_msg_t`, `sc_wav_header_t`, `sc_adc_ch_t`, `sc_soft_timer_t`). RAM is 512 KB at 0 (RX64M class);
0x68000-0x80000 is the user-stack area (ISP 0x68000, USP 0x80000).

## Map
| range | contents |
|---|---|
| 0xB40E-0xDC8E | 1-byte-per-pixel framebuffer (192x54, rows 0xC0), existing; the 50 work-list rows inside are row addresses of disp_pack_framebuffer |
| 0xDC8E-0xE1CE | `g_lcd_page_buf` 7 pages x 0xC0, sent to the LCD controller at CS6 0x02000000 (`g_lcd_bus_port`, A0 = P65) |
| 0xE1D0-0xE38C | D section (initialised from FFE3DD6C): audio/SD flag bytes 0xE1E1-0xE1F0, BT state bytes 0xE1F1-0xE201, BT response line 0xE202[256], USB descriptors 0xE303-0xE334 (VID 0x26AA, bulk EP2 OUT, int EP1 IN) |
| 0xE38C-0xE3D4 | link soft timers 0xE390[3], BT peer-update counters, input ADC filter histories |
| 0xE3D8-0xE412 | SD job header, compaction header, reply block (3 x 18 bytes), card type, timer-6 period |
| 0xE414-0xE424 | ADC channel table (4 x {enable, value}); [1].enable = recording capture |
| 0xE42C-0xE45E, 0xE6BC-0xE6CC | Bluetooth: VOX config/level detector, HFPCONN queue, HUNG toggles, power delay |
| 0xE724-0xEB24 | heap (rt_sbrk) |
| 0xF0D8-0xF0FE | serial port-id words (one per SCI2/SCIFA10/SCI6/SCI1 block, stride 0xC) |
| 0x1F130 | fs lock object; 0x20970 fs check flag |
| 0x22F1C-0x22FB4 | compaction job queue (4 x 0x24) + count/active/index/pointer |
| 0x22FB8, 0x24E24 | 0x1000-byte cluster maps for playback seek |
| 0x23FB8 | rec queue 0x80 x 0x14 (`sc_sd_io_msg_t`) |
| 0x249B8-0x24E18 | audio I/O message, Backup.bin compaction state (src path/size/pos/fps/record buf/limits/callback), append record + message |
| 0x25E24-0x3DF46 | WAV engine: mode, state, path[258], total len, pos, active buffer, buffer A pos/len/state, buffer A [0x18000] (B at 0x3DF48.. existing) |
| 0x55F54-0x5A18C | audio callback/FILE*, skip mode, WAV header template (44 B), append ring 0x80 x 0x84 |
| 0x5A18C-0x5A25C | BT/VOX counters, 7 CMT3 soft timers 0x5A190, USB upload state, struct tm 0x5A1E0, tick/error counters |
| 0x5A2D4-0x5A3F8 | append stream state/path/size/cb/fp, play data length, BT AT wait, VOX hang counter, USB callbacks |
| 0x5A404-0x5BA84 | D-init glyph pointer tables: 5 fonts x 256 (0x5A594..) and 15 digit tables x 10 (12x17 / 12x23 / 24x28), 2 level-column icon tables x 5 |
| 0x5BA84-0x5BC90 | C library: FILE structs of stdin/stdout/stderr (0x5BA84, 0x5BACC, 0x5BB14), conversion state tables, lconv 0x5BBB8, +Inf 0x5BC80 |
| 0x68010 / 0x68520 | 1bpp LCD conversion buffers (disp_lcd_pack_pages only) inside the user-stack area |

## Findings
- **The `bt_lvl_*` functions are the Bluetooth headset VOX.** MAIN frame byte 0xC1 bit1 / 0xC3 (gain) / 0xC4&7 (delay
  index into FFE36D8A = 500,1000,...,3000 ms) feed `g_bt_vox_cfg`; bt_lvl_monitor compares ADC ch0 with gain*16 and
  holds for delay/10 ticks; the result goes back to MAIN through bt_lvl_is_active in link_build_reply. Suggest
  renaming bt_lvl_* to bt_vox_*.
- `g_sd_journal_reset_en` (0xE1E5) is D-initialised 0 and never written, so sd_task never calls sd_repair_journal_reset.
- The reply block 0xE3FC still has no reader (agrees with sub_sd_writer.md).
- `g_sd_tmr6_period` (0xE412) is set from a MAIN frame byte (&7 -> 100..6000 ticks); timer-6 expiry sets [0x963E]=1.
- Compaction (op 0x5A): records whose byte 0 has bit 7 clear are dropped, up to slot+0x1C records; the rest are copied to Backup.bin, which then replaces the original.
- Settings / SD backup: nothing here stores settings. The SD-related state is job/compaction/append/WAV bookkeeping only.
- Peripherals: S12AD ADSSTR1-7/ADDISCR/ADCMP*, S12AD1 ADSSTRL/ADDISCR/ADCMP*, SYSTEM_LVCMPCR/LVDLVLR (RX64M addresses),
  MTU6_TCR2 0xC1A4C. ADCMP* names are I (only init writes of 0 seen).

## Left unnamed (150 rows)
- Interior of named arrays/structs: framebuffer rows (0xC00E..0xDBCE, 50 rows), page-buffer rows 0xDC8F/0xDD4E..0xE10E,
  0xE392/0xE394, 0xE3BE-0xE3C4, 0xE3CA-0xE3D0, header fields 0xE3DC-0xE3E8/0xE3EE-0xE3FA/0xE3FE-0xE40C, ADC table
  0xE416/0xE418/0xE41E/0xE422, HFPCONN address 0xE44E/0xE452/0xE456, 0x22F20-0x22F3C, 0x249BC-0x249C8, 0x24D88,
  0x24E0C-0x24E18, 0x25F47, WAV header fields 0x55F64-0x55F88, 0x5A194, 0x5BAC9, 0x5BB11, 0x5BC84.
- Index artifacts: 0x5A518 / 0x5A52C (tables at 0x5A51C / 0x5A530 indexed from 1).
- 0xE468: only used as a base register for 0xE52E / 0xE530 (named separately).
- Section-boundary word from the rt_initsct tables: 0x5A23C. 0xE6D4 is the table of open files, g_rt_files.
- False references (immediates or const data, not variables): 0xC000, 0xC0EE, 0xC350, 0xD808, 0xE000, 0xE808, 0xE850,
  0xEA5F, 0x1FFC4, 0x20000/2/3, 0x30003, 0x68000 (ISP value), 0x70003-0x70022 and 0x90020 / 0xB00xx / 0xF0094 (glyph
  {w,h} words in ROM tables), 0xF423F (999999).
- **Dropped at integration:** `g_lcd_bus_port` at 0x02000000 (external LCD controller on CS6). The SUB program has no memory block there, so it can't be labelled. Add an uninitialised block in Ghidra to name it.
