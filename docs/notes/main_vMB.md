# MAIN ROM const tables fff80100–fff82fff (work list MB)

*Source: MAIN ROM const tables `fff80100`–`fff82fff` (work list MB). Dated 2026-11-14. Cleaned copy of the workspace findings file.*

Source: `FTM-150_MAIN_EXP_V0103.SFL.FFF80000.ghidra.bin` (BE) and `work/bundle/main` (decomp + disasm). Names in
`annotations/main/main_vMB.tsv` (149 rows), types in `annotations/main/main_vMB.spec` (`mb_bandplan_ent_t`, `mb_ars_ent_t`, `mb_ars_flags_t`,
`mb_popup_text_t`, `mb_menu_name_t`). LCD text uses glyph codes (0–9 = 00–09, A–Z = 0A–23, a–z = 24–3D, space = 64).

## Map

| Range | Name | Contents |
|---|---|---|
| fff80100–8021b | `g_bandplan_step_tbl` mb_bandplan_ent_t[71] | AUTO-step band plans, 4 sets by region (A ≥13, B 1–2, C 0/3–10, D 11–12), each ends at 1000 MHz. The code points into each set by 100 MHz digit. These 20 entry points are named as labels without a type (`g_bandplan_{a,b,c,d}_{1xx,2xx,3xx,4xx,other}`). |
| 8021c | (already named) | sub-kHz encoder LUT |
| 8024e–8038d | `g_step_incr_tbl` byte[320] | step × multiplier increment, [step*0x20+(mult−1)*2] |
| 8038e–8039d | `g_subkhz_norm_tbl` | sub-kHz code normalisation after a fractional step |
| 8039e / 803ee / 8043e / 8048e | `g_align_{6k25,12k5,25k,8k33}_tbl` | snap-to-grid tables (80, 80, 80, 160 B) |
| 805ce–805e1 | `g_fentry_12k5_digits_tbl` | direct-entry last-digit fixup for 12.5/25 kHz |
| 805e2–806b9 | `g_ars_shift_tbl` mb_ars_ent_t[36] | ARS sub-bands (see below) |
| 806ba–806c9 | `g_aic_reg1a_cal_tbl` | audio IC reg 0x1A by EE block2[0x2F] |
| 806ca–8074c | `g_bpf_dac_{vhf,uhf}_tbl` (+ `_ref` labels at 806e1 / 80710) | BPF tune DAC curves, 2 MHz per entry, referenced to 146 / 438 MHz |
| 8074d–80758 | `g_rx_period_aux_tbl`, `g_rx_poll_period_tbl` | band-task periods by rf_hw_state |
| 80759–807f0 | `g_txpwr_trim_*`, `g_txmod_trim_*` | signed per-2 MHz TX power / modulation trims (power trims are all 0) |
| 807f1–807f7 | `g_dual_rx_interval_tbl` | 10,20,40,60,100,140,200 |
| 807f8–807fd | `g_fw_version` 01 00 00 03, `g_rom_stamp_47e`=00, `g_rom_market_code`=01 | identity bytes |
| 807fe–80802 | `g_bell_repeat_tbl` 00 02 04 07 FF | BELL RINGER 1/3/5/8/continuous |
| 80803–80853 | ADC poll schedule, mic A–D remap, 5×5 mic ladder map, squelch curve (30), S-meter fallback cal (2×8) | |
| 80854–80873 | `g_poweron_key_code_tbl`, `g_dest_reset_code` | power-on key codes (see below) |
| 80874–808a3 | rear-SP index, `g_vol_curve_tbl`[32], `g_mic_gain_tbl` {15,24,40,72,CB} | audio |
| 808a4–808d3 | `g_dest_strap_remap_tbl`[32], `g_dest_region_tbl`[16] | destination → region |
| 808d4–80953 | `g_scope_peak_ofs_tbl`[128] | band-scope peak centring |
| 80954–80983 | dest key/dial up/down next-code tables | |
| 80984–8099e | memory/VFO band rotation (2×5 by region bit4), `g_lcd_dimmer_level_tbl` 40 40 40 40 28 1E 00 | |
| 8099f–80e44 | `g_disp_dialog_text_tbl` mb_popup_text_t[35] | confirm dialogs |
| 80e45–81b26 | `g_disp_popup_text_tbl` mb_popup_text_t[97] | popup messages (all 97 decoded; indices match main_rD: 0x1F SD Card Full, 0x2E MEMORY Resetting..., 0x4B Can't FORMAT) |
| 81b27–81c22 | band labels (blank), sub-kHz digit glyphs (16×4 at 81b3b), WX freq text, edit labels, YES/NO | |
| 81c23–81cc2 | menu frame kind [26], dest names [16×4], header strings (Firm/Region/Panel ERR, X-REPEATER), screen-layout tables | |
| 81cc3–81e70 | `g_key_layout_col_tbl`[270], `g_key_code_map_tbl`[144] | front-panel key decode (SUB frame bits) |
| 81e71–81f3f | adjust-mode labels | |
| 81f40 / 81fa0 / 82000 | `g_state_def_rgn12` / `_rgn_std` / `_rgn13` **ee_state_block_t** | default state images |
| 82060–820df | `g_settings_defaults` | settings block defaults |
| 820e0–8213f | `g_adj_defaults` | EE block2 defaults |
| 82140–823ff+ | (already named) | VFO default records, band LUTs |
| 82476–8247b | `g_dtmf_start_delay_tbl` (I) | |
| 8247c–825ae | `g_beep_seq_01`…`g_beep_seq_35` | the 53 beep sequences that g_beep_seq_ptrs fff85bf4 points to |
| 825af–826ae | `g_popcount8_tbl` | checked against popcount |
| 827af / 828af | `g_ascii_to_glyph_tbl` / `g_glyph_to_ascii_tbl` | 256 B each |
| 829af–82aee | `g_menu_screen_kind_tbl` [64 items × 5 levels] | |
| 82c2f–830ee | `g_menu_item_name_tbl` mb_menu_name_t[64] | |

## Key decodes

- **ARS** (`ars_auto_shift_lookup`): the entries come in lo/hi pairs. A frequency inside a pair turns the shift on, with
  the direction from hi.flags bit7 and the offset from hi.+4. Bit0 on the hi entry means another pair follows. The
  start offset depends on band and region: 220 band +0x00 (1.6 MHz, regions 1–3); 144 band +0x0C (regions 1–2) and
  +0x48 (regions 3–8), both 0.6 MHz; 430 band +0x78 (regions 1–2, 5 MHz), +0x9C (regions 3/4/7/8, 438.2–439.44,
  7.6 MHz), +0xA8 (regions 5/6, 433–435, 1.6 MHz), and +0xC0 (region ≥13, 5 MHz, only when sql type ≤1). Region ≥13 also
  sets TONE ENC with tone index 8.
- **Region default images.** Earlier notes treat these as 95-byte images at fff81f41/fa1/2001. They are really whole
  96-byte `ee_state_block_t` images at **fff81f40/fff81fa0/fff82000**. `settings_state_defaults` copies image bytes
  +1..+0x5F, so it skips the region byte, and the 0xAA magic is the last byte. Selection: region 1–2 → 81f40; regions 0
  and 3–12 → 81fa0; region ≥13 → 82000.
- **Settings default copy.** `settings_state_defaults` copies **256 B** fff82060–fff8215f into RAM 0x30000–0x300FF. RAM
  0x30080–0x300FF therefore also gets `g_adj_defaults` and the first 32 B of `g_vfo_def_air`/`g_vfo_def_144_by_region`.
  To avoid overlapping those names, `g_settings_defaults` is typed byte[128].
- **Power-on key codes** (`key_check_reset_code`), 6 keys each, list ends with FF:
  - 197197 = adjust mode
  - 948948 = reset-code-1
  - 9 4 8 9 0A 8 = destination select (dest 3/5, market code 1)
  - 8 4 6 4 0A 8 = destination select (dest 0x0B/0x0C plus strap)

  A separate 7-key code 8437948 (`g_dest_reset_code`) restores the default destination and model stamp, then reboots.
  Key code 0x0A probably means the "0" key (I).
- **Front-panel keys.** `g_screen_layout` selects a row of 10 bytes. Layouts with bit7 set use the second half at
  +0xDC (22 + n). Bytes +1..+9 hold the column for the 9 SUB key bits. The column then indexes 16-byte row k+1 of the
  key-code map (rows start at fff81dd1; row 0 is unused).
- **Beep sequences.** These are ids 1..0x35 (53). `snd_beep_play` reads `fff85bf4 + 4*id − 4`. The 0x35th pointer
  (fff85cc4 → fff825ac "00 CF FF") is a valid entry, but its only user, `snd_beep_35` fff91420, is uncalled. This is one more than the "1..0x34" in main_core; `snd_beep_00`
  (id 0) would read fff85bf0, which is the VFO default pointer table.

## Settings / backup / link relevance

- `g_fw_version[0]` = 0x01 goes into backup/clone header +0x0A and the checksum. `g_rom_market_code` = 0x01 must match
  EE 0x047F. `g_rom_stamp_47e` = 0x00 is written to EE 0x047E.
- `g_dest_region_tbl` (30 31 … 3A 0B 3C … 3F) gives the region byte at EE 0xA0. The validity rule depends on
  `g_rom_market_code` (1: region nibble must not be F).
- The LCD dimmer setting is sent to SUB through `g_lcd_dimmer_level_tbl` (link_send_frame).

## Rows left unnamed (115)

All of them except one are interior elements of the tables above: offsets the code computes, or the
field-by-field accesses that Ghidra split into separate DAT_ symbols. Examples are 801cf/d0/d3, 8024f, 805cf, the ARS
sub-starts 805ee/62a/65a/67e–688/68a/6a2, 807f9–fb, 80821–25, 80827, 80845–51, 80855–59, 8086e–73, 8089e, 80989,
80e46, 81b3d, 81b7c–82, 81bf9, 81c15/16, 81c3e–40, 81cc4–ccc, 81da0–da8 (second half of `g_key_layout_col_tbl`),
81df1–e61, 81e72–7b, 81edf–ee1, 81f00/16/17/36, 81f41/42, 81fa1, 82001, 82061, 820e2, 8247a and 82c41.

The exception is **fff808fe**. It is not a real reference: disasm shows `0xfff80809 + 0xF5`, the −0x0B key-code bias,
folded into a wrong address in `mic_*_letter_key`.

Integration notes:
- The true base of the sub-kHz digit table is fff81b3b, which is not on the work list. `g_disp_subkhz_digits` is
  therefore placed at fff81b3c without a type.
- The band-plan and BPF `_ref` labels are interior labels and have no type.
