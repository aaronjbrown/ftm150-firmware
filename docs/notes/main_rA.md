# MAIN range A (fff86718 – fff8ffff): VFO / RF / PLL / band tasks

*Source: MAIN range A, `fff86718`–`fff8ffff`. Dated 2026-11-14. Cleaned copy of the workspace findings file.*

Source: `work/bundle/main` decomp + disasm, flash.bin for ROM pointer tables. Names: `annotations/main/main_rA.tsv`
(194/194 `FUN_` named: 81 C, 113 I; 61 RAM globals). `main`, `sched_set_band0/1_*` and `isr_irq14_power_fail` in
this range were already named.

## Subsystem map

| Sub-range | Subsystem | Key functions | Globals / ROM |
|---|---|---|---|
| fff86718–fff8674b | C runtime | `crt_dtbl_init_data` (4 data bytes, not code), `crt_sbrk` | 0x40C heap ptr |
| fff8674c–fff881a6 | VFO frequency arithmetic (BCD) | `freq_bcd_cmp`, `freq_get_vfo_band`, `vfo_step_freq`, `vfo_auto_step_lookup`, `vfo_align_to_step`, `band_load_cur_record`, `txrx_apply_rpt_offset`, `ars_auto_shift_lookup`, `mode_auto_am_select` | band state 0x304f8/0x30508; step table fff8024e; band plans fff80104–fff80214; ARS table fff805e2 |
| fff8837f–fff89c58 | VFO band rotation, limits, PMS, WX channels, retune wrappers, TX start/stop | `vfo_band_next/prev/select`, `vfo_load_band_limits`, `pms_load_limits_from_mem`, `vfo_dial_step_apply`, `wx_step_channel`, `tx_start`, `txrx_rx_restore_both` | limits 0x30564–0x30579 (ROM `g_band_upper_freq_lut` fff82390 / `g_band_lower_freq_lut` fff823ff, see below), default VFO records fff85be0 |
| fff89c59–fff8af35 | PLL synthesiser (2 chips, bit-banged) | `pll_write_reg`, `pll_init_regs`, `pll_tune_current_band`, `pll_lookup_spur_flags`, `pll_classify_freq_range` | 0x39af0–0x39afc (R8..R1), spur tables fff832ef–fff8395b, ref tables fff85934/599c/5a04/5a6c, IF offset fff8592c |
| fff8af36–fff8b076 | IF/baseband chip via fff9a8b3 | `ifc_init_regs`, `ifc_set_reg34_*`, `ifc_apply_reg1a_cal` | EE block2[0x2F] → ROM fff806ba |
| fff8b077–fff8bc51 | RF path / filter lines, BPF DAC, commit+schedule | `rf_path_select` (ROM table **fff85aa0**: [0..4] RX by VFO band, [5..9] TX), `rf_out_lines_a/b`, `rf_set_bpf_tune_dac`, `rf_commit_tune_sched_rx` | 0x3808a–0x38090 line words, 0x38082–85 DAC cache |
| fff8bc52–fff8d822 | Per-band scheduler tasks (tables fff858fc A / fff85914 B) | state 0 `band*_task_rx_busy`, 1 `band*_task_rx_poll`, 2 `band*_task_standby`, 3 `band*_task_tx`, 4 `band*_task_tx_end`, 5 idle | substate at RAM 0x404 (A) / 0x408 (B), set by `sched_set_band*_substate` |
| fff8d8c2–fff8e1a0 | Tone squelch decode, bell, TX power/modulation | `tone_decoder_start` (enables IRQ5/IRQ13 edge ISRs), `tone_*_pager_check`, `tx_set_deviation` (EE block2[0x12/0x13]), `tx_set_power_drive` (EE block2[10..]) | 0x39793/0x39794 |
| fff8e1a1–fff8e3b8 | Dual receive and scan helpers | `dual_rx_start/stop`, `scan_key_start`, `scan_load_resume_a/b`, `scan_flag_stop_*` | 0x3981b/0x3981d, ROM fff807f1 |
| fff8e3b9–fff8f532 | **Band scope** (string "BAND SCOPE" fff82c68) | `scope_setup`, `scope_setup_vfo_range`, `scope_setup_mem_range`, `scope_shift_*`, `scope_clear_buffers` | RSSI 0x389e9/0x38a63, peaks 0x38add/0x38b57 (121 B each), centre 60 |
| fff8f716–fff8fb9f | WX skip bitmap, memory search, offset BCD | `wx_ch_is_skipped`, `mem_recall_validate_cur`, `mem_search_*`, `mem_offset_to/from_bcd` | 0x3981E/F, g_mem_used_cache |
| fff8fba0–fff8fd6c | Data band busy line and receiver select (PE3/PE4), band-task substate setters | `data_busy_*`, `data_rx_select`, `data_band_cfg_flags` | 0x397a3, 0x397f8 |

## Band-state struct (per band, 16 bytes, A at 0x304f8, B at 0x30508)
| Off | Meaning | Evidence |
|---|---|---|
| +0 | flags: bit7 TX active, bit4 AM, bit5 low-power/narrow (I), bit3 record-locked, bit1 shift on, bit0 shift minus | `tx_start`, `mode_auto_am_select`, `txrx_apply_rpt_offset` (CONFIRMED bit7/1/0, others INFERRED) |
| +1..+3 | freq BCD (byte1 low nibble = 100 MHz, high nibble = sub-10 kHz code) | `pll_tune_current_band` CONFIRMED |
| +4 | step code / mode | `vfo_step_lookup` |
| +5..+7 | tone fields (record bytes 9–11) | `band_load_rec_tone` |
| +8 | VFO band index of freq | `freq_get_vfo_band` |
| +9 | previous band index, +0xA jump class, +0xB flags (bit1 RX inhibit, bit7 special), +0xC–0xD runtime flags, +0xE word tone mode (0x2040/0x4020 swapped by reverse) | |

Channel/VFO record layout used here (16 bytes, via `band_get_cur_rec_ptr`): +0 used/band, +1 flags, +2..4 freq,
+5 step/mode, +6..8 odd-split freq, +9..11 tone, +0xC u16 repeater offset in 50 kHz units (`mem_offset_to_bcd`).

## PLL
`pll_write_reg(reg, val)`: 24-bit frame (0, 7-bit address, 16-bit data) on PA1/P67, latch P01 or PE1. Which chip
serves the current band is `g_sys_flags.5 XOR [0x39796].3`, so the two PLLs can be swapped between bands. The register
use (R0 = 0x203/0x3 for calibration, fractional N in R1/R2, integer in R4|0x3000, 7-bit addresses up to R60) matches a
TI LMX2571. **INFERRED**.

## Bearing on settings storage / SD backup
- Nothing in this range reads or writes the backup/clone format. It only uses the EEPROM record accessors
  (`ee_read_vfo_record`, `ee_write_vfo_record`, `ee_read_mem_record_cur`, `ee_xfer8`).
- `pms_load_limits_from_mem` reads memory records straight from **EE 0x800 + 16·ch** (pairs at index ≥ 999 = PMS L/U),
  which confirms the memory-record base and the 16-byte stride. **CONFIRMED** (fff88740).
- `vfo_save_record_cur` writes the VFO record when a band is changed. With 0x39834.2 set it also sets a per-band bit
  in 0x30572 first.
- The RF calibration bytes that get backed up with EE block2 (`g_ee_block2` = A0:0x400–0x45F) are used here.
  [0]/[3]/[5]/[8] are BPF tune offsets, [0x12]/[0x13] TX deviation VHF/UHF, [10..] TX power drive, [0x2F] IF chip
  reg 0x1A index, [0x30]/[0x31] gain. Restoring a backup from another radio would therefore carry over its RF
  alignment. **INFERRED** from usage.
- The settings bytes used here are `g_settings_blk` 0x0E+band (bell), 0x44 (PMG hold), 0x52/0x53 (pager code
  indices), 0x59 (PMG timer), and the EE 0xC9/0xCB/0xD9/0xDB scan-resume fields (0x3981b/d, 0x3982b/d).
- I did not name 0x304f8, 0x30506, 0x3058e/f, 0x389e9 or 0x38a63 because they are heavily used outside this range.
  0x404/0x408 (band-task substates) are below the 0x30000 global window.


## Correction (review, 2026-11-14)

The statement that restoring a backup from another radio would carry over its RF alignment is wrong. `fffadf1d` (restore) never writes EE `0x0400`–`0x047F` in any mode (CLNFTM150nn_dat_format.md §10, in the ftm150-backup repo, **C**), and the PC poke refuses that range too. The byte roles in `g_ee_block2` listed above still stand.


## Band-limit tables: `g_band_upper_freq_lut` (fff82390) and `g_band_lower_freq_lut` (fff823ff)

Added 2026-11-14 from the author's manual RE of the frequency-entry and rounding code, then checked against the ROM
bytes (`FTM-150_MAIN_EXP_V0103.SFL.FFF80000.ghidra.bin`) and the readers below.

Each table is 37 × 3-byte BCD frequencies (`bcd_freq_t[37]`, 111 bytes). The lower table starts right after the
upper one (0x2390 + 111 = 0x23FF). The format is the band-state/memory-record one: byte 0 low nibble = 100 MHz digit,
byte 0 high nibble = sub-10 kHz fraction code, byte 1 = 10/1 MHz, byte 2 = 100/10 kHz. `freq_bcd_cmp` (fff86abd)
compares the low nibble, then byte 1, then byte 2, and only then the whole byte 0, so the fraction code breaks ties.
**C**

### Readers and how they index

| Reader | Index (byte offset) | Meaning |
|---|---|---|
| `vfo_load_band_limits` fff88615 | region byte (`g_state_block` 0x397F2 = EE 0xA0) bit 4 = 0: `(region & 0xF)·3`, + 0x30 when VFO band = 3 (UHF). Bit 4 = 1: `vfo_band·3 + 0x60` | Entries [0..15] = VHF TX window, [16..31] = UHF TX window, both by region low nibble. [32..36] = RX band edges by VFO band. **C** (code) |
| `medit_parse_rx_freq` fffa0f08 | `band_class·3 + 0x60` | Memory-entry frequency check against the RX band edges [32..36]. **C** |
| `vfo_freq_out_of_range` fff88517 (via `tx_freq_out_of_band` fff884ba, only for VFO bands 1 and 3) | byte offset in R1: `(region & 0xF)·3`, + 0x30 for UHF, from `tx_freq_out_of_band`; from `vfo_freq_invalid_cur` (fff88443) the same when region bit 4 = 0, or `vfo_band·3 + 0x60` when it is 1 | Range check straight against the ROM tables, edges included. **C** (`open_OH.md`) |

`dest_code_to_region` (fff99298) builds the region byte from ROM `fff808c4` = `30 31 … 3A 0B 3C … 3F`. So bit 4 is set
for every destination code except 11. With bit 4 set, the VFO dial limits are the RX band edges rather than the TX
windows. **C** (table). Bit 4 does not affect TX inhibit: `tx_freq_out_of_band` always uses the TX windows. **C** (`open_OH.md`)

### Entries [0]–[31]: TX windows by region

The firmware indexes by the region low nibble (0–15). In the author's reading, each region jumper owns one
even/odd pair: the **even** entry is the MARS/CAP/wide-TX (unlocked) range and the **odd** entry is the factory
amateur TX range. VHF uses entries [2r, 2r+1] and UHF uses [16+2r, 16+2r+1], where r = jumper 0–7. The ranges are
**C** (ROM bytes). The region labels and the even = wide / odd = ham meaning are the author's interpretation, **I**.

| Region slot (nibble) | VHF wide-TX (even) | VHF ham TX (odd) | UHF wide-TX (even) | UHF ham TX (odd) |
|---|---|---|---|---|
| 0 (0/1): USA / Americas | 137.000–174.000 | 144.000–148.000 | 400.000–480.000 | 430.000–450.000 |
| 1 (2/3): regional, 420–470 | 137.000–174.000 | 144.000–146.000 | 420.000–470.000 | 430.000–440.000 |
| 2 (4/5): EUR / AUS / UK | 137.000–174.000 | 144.000–146.000 | 400.000–480.000 | 430.000–440.000 |
| 3 (6/7): Taiwan / Americas | 137.000–174.000 | 144.000–148.000 | 400.000–480.000 | 430.000–440.000 |
| 4 (8/9): Thailand | 137.000–174.000 | 144.000–147.000 | 400.000–480.000 | 430.000–440.000 |
| 5–7 (10–15): export variants | 137.000–174.000 | 144.000–146.000 | 400.000–480.000 | 430.000–440.000 |


### Entries [32]–[36]: the five RX bands (offset 0x60)

| Index | VFO band | Lower (raw → MHz) | Upper (raw → MHz) | Coverage |
|---|---|---|---|---|
| [32] | 0 | `01 08 00` → 108.000 | `81 36 99` → 136.995 | AIR (VHF AM airband) |
| [33] | 1 | `01 37 00` → 137.000 | `01 74 00` → 174.000 | VHF (2 m amateur + commercial) |
| [34] | 2 | `41 74 00` → 174.0025 | `83 99 99` → 399.995 | VHF-high / 220 / MilAir |
| [35] | 3 | `04 00 00` → 400.000 | `05 50 00` → 550.000 | UHF (70 cm amateur + commercial) |
| [36] | 4 | `05 50 00` → 550.000 | `89 99 99` → 999.995 | UHF-high / 800–900 MHz |

The edge values use the fraction code to stop adjacent bands overlapping. Band 2 starts one code step above
174.000, so 174.000 MHz belongs only to band 1. The upper edges 136.99**5** and 399.99**5** sit just below the next
band's start. Band 3's upper edge and band 4's lower edge are both 550.000.

**Decoding note.** The MHz values above use the fraction-code table in `CLNFTM150nn_dat_format.md` (+2 hi nibble,
**C** for all 12 codes): 4 = +2.5 kHz and 8 = +5.0 kHz. The author's notes read these as 174.005, 136.998, 399.998
and 999.998. The conclusion (no overlap at 174.000) holds either way.

### Names

- `fff82390` → `g_band_upper_freq_lut` (`bcd_freq_t[37]`)
- `fff823ff` → `g_band_lower_freq_lut` (`bcd_freq_t[37]`)

Both are typed `bcd_freq_t[37]` in the project and in `annotations/main/main_rA.tsv`. The upper table was typed as six
`vfo_record_t` at first; that was corrected on 2026-11-14 (see `main_types.md`).
