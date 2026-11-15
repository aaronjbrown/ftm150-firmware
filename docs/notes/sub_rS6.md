# SUB range S6 (ffe88000 – ffe8efff): subsystem map

*Source: SUB range S6, `ffe88000`–`ffe8efff`. Dated 2026-11-14. Cleaned copy of the workspace findings file.*

Names in `annotations/sub/sub_rS6.tsv`. All 145 `FUN_` entries in the range have names (111 C, 34 I), plus 11 RAM globals.
The two `thunk_FUN_` entries (ffe8eb9a → ffe8f3c1, ffe8eb9e → ffe8f550, both double-precision helpers used by
`rt_ldtob`) are not `FUN_` entries, so I left them for the range that owns their targets.

| Sub-range | Subsystem | Key functions | Data |
|---|---|---|---|
| ffe881ba–ffe892f8 | LCD **screen F1/0x27** element painters (stacked dual band: top row y≈2, bottom row y≈0x1c; the top/bottom band swap is `g_opscr2_band_swap` 0xE33A, set in ffe87d0c from afc5&3) | `disp_s27_{top,bot}_{mode_icon,freq_alt,modulation_icon,sql_bar,smeter,vol_bar,chnum,name_text,rxmode_icon,volsql_icon}` | display state block 0xAFC8.. (see below), bitmaps ffe3d1ec..ffe3d4f8 |
| ffe89380–ffe8a34f | Redraw predicates for screen 0x27 (one per painter, including ffe87da8/ffe87fab outside the range) | `disp_s27_*_dirty` | dirty map 0xB180..0xB1F2, full-redraw `g_disp_full_redraw` 0xAD2C |
| ffe8a41a–ffe8c20c | LCD **screen F1/0x2A** (side-by-side dual band: band A x=0, band B x=0x61) | `disp_s2a_draw_screen` (called from ffe720a4 when b09e==0xF1, b09f==0x2A), freq big digits, status-row icons (lock/SD/BT/VOX-like/…), banner b03a, mode/mod/shift/sqltype icons, S-meter, SQL/VOL bars, ch number, name | glyph pointer tables 0x5BA5C/0x5BA34, sub-kHz pair bitmaps ffe3d2a0..d30c, S-meter thresholds ffe3d650 |
| ffe8c30e–ffe8cccc | Redraw predicates for screen 0x2A | `disp_s2a_dirty_*` | 0xB17C..0xB1BA |
| ffe8cd3c–ffe8d0e6 | **Software clock** (5 ms tick, 200 ticks = 1 s) | `clk_tick`, `clk_init_default` (2024-06-01 00:00), `clk_set_bcd`, `clk_set_bcd_if_valid` (caller ffe6667b), `clk_advance_second`, `clk_publish` | `g_clk_sec..g_clk_year` 0x5A214..0x5A228 (layout like struct tm), tm buffer at *(0x20764) |
| ffe8d232–ffe8eeab | **C runtime** (CC-RX / Dinkumware) | `rt_initsct` (_INITSCT, tables ffe3d930/ffe3d954), `sprintf`, `rt_printf_core` (_Printf), `rt_putfld`, `rt_puttxt`, `rt_litob`, `rt_ldtob`, `rt_genld`, `strchr`, `malloc`/`free`/`rt_getmem`/`rt_sbrk_grow`, wide-char `rt_wctomb`/`rt_wcrtomb`/`rt_putwstr`, 64-bit `rt_udiv64`/`rt_umod64`, `rt_sdivmod`, soft-float `rt_ddiv`/`rt_dadd` | heap free list 0x5BB6C, rover 0x5BB68, errno 0x5A238, MB_CUR_MAX 0xE38B |

## Display state fields used here (from MAIN, mirrored at 0xAFC8.., dirty bits at +0x1B8)
Band A / band B pairs: afc8/afc9 (bit0 alt-freq, bit1 small font, bit2 name mode, bits3-6 channel mode: 0x08 VFO,
0x10 WX CH, 0x20 HOME, 0x40 memory with group afce/afe1 = M-ALL/M-AIR/M-VHF/M-UHF/OTHER/PMG/PMS/M-GRP),
afca/afcb (bits0-2 FM/AM, bit3 dot, bits5-6 repeater shift), afcc/afcd (bit0 SQL label, bit1 VOL label, bits2-3
S-meter style, bits5-6 rx-mode tag S/S-DX/ASP/…), afcf/afd0 squelch bar 0..32, afd1/afd2 S-meter 0..10, afd3/afd4
volume 0..127, afd5/afd8 3-char channel number, afdb/afdc small icons, afdd/afdf tone/squelch type 1..10,
afe2/b002 8-char name, b022/b02e frequency digits (b028/b029 sub-kHz). Status row: afc4/afc5 bits.
I identified the icons by rendering the ROM bitmaps: descriptor {u16 w, u16 h, u32 ptr}, one byte per pixel, and the
framebuffer is 192×54 bytes at 0xB40E.

## Settings storage / SD backup
This range contains nothing that touches settings or the SD card. The only related item is the **software clock**:
`clk_set_bcd` takes BCD YYMMDD/HHMMSS, the clock starts at 2024-06-01 if it is never set, and `clk_publish` copies it into
the tm buffer at *(0x20764). That buffer is probably the time source for FAT timestamps on backup files (0x20764 is also used
by ffe4434d/ffe6b2b6, which is worth checking against the SD layer). `sprintf` (caller ffe6fd42) and `malloc` are
available to file-name and path code.
