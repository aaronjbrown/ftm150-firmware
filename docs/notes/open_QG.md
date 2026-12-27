# QG: naming review of 69 inferred rows (MAIN)

*Scope: the 69 rows tagged `I` in `main_vMA.tsv` (18), `main_vMB.tsv` (3), `main_rA.tsv` (12), `main_rD.tsv` (7), `main_rE.tsv` (1) and `main_gui_harvest.tsv` (28). Sources: the MAIN and SUB bundle text (disassembly before decompiler), ROM bytes, and the notes `open_OA`, `open_OE`, `open_OF`, `open_OG`, `open_OH`, `open_OI`, `open_OJ`, `open_QA`, `open_QD`, `open_QE`. Static reading only. Tags: **C** shown by code or data read here, **I** reasoned.*

## Counts

| Table | Start | Promoted to C | of these renamed | Left I |
|---|---|---|---|---|
| `main_vMA.tsv` | 18 | 6 | 1 | 12 |
| `main_vMB.tsv` | 3 | 3 | 1 | 0 |
| `main_rA.tsv` | 12 | 6 | 1 | 6 |
| `main_rD.tsv` | 7 | 6 | 0 | 1 |
| `main_rE.tsv` | 1 | 0 | 0 | 1 |
| `main_gui_harvest.tsv` | 28 | 24 | 0 | 4 |
| **Total** | **69** | **45** | **3** | **24** |

No GUI harvest name was changed.

## Renames

| Address | Old | New | Evidence |
|---|---|---|---|
| 0x39668 | `g_vg_freq_first` | `g_vg_freq_only` | fffaf192–fffaf1a2: if nonzero (band A), `vg_add_frequency`, `vg_send`, return. Nothing follows the frequency, and the band word comes before it. |
| fff82476 | `g_beep_dur_table2` | `g_dtmf_start_delay_tbl` | The only reader is `dtmf_seq_load_start` (fff9122c–fff91236): entry 4 (0x3C = 60 ticks of 12.5 ms = 750 ms) goes to `g_beep_step_timer`, with `g_beep_state` = 4, which selects `snd_dtmf_seq_step`. The beep sequences do not use it. |
| fff8a130 | `pll_calc_vco_regs` | `pll_calc_div_regs` | It selects LMX2571 R6 and R5, which hold the output dividers, multiplier and pre/post dividers (register table in `open_OG.md`). They are not VCO settings. |

## Rows the earlier reviews had left I, and the new evidence

- **C** `vfo_load_band_limits` (fff88615): the table index was read in full: `(region & 0xF) * 3`, plus 0x30 for band 430, or `0x60 + band * 3` when region bit 4 is set.
- **C** `pll_lookup_spur_flags` (fff89d46) and `pll_lookup_spur_flags_alt` (fff89e71): three RX ranges are centred on 112.6, 168.9 and 225.2 MHz, which are 2, 3 and 4 times the normal 56.3 MHz reference, and one TX range is centred on 168.9 MHz. Flag bit 0 selects the 45.9 MHz reference (`open_OG.md`). That is the evidence for "spur"; the ROM has no text that says so.
- **C** `tx_set_deviation` (fff8dd2f) and `tx_set_power_drive` (fff8e008): the adjust items labelled DEVIATION and POWER edit the EEPROM bytes these functions read.
- **C** `key_decode_sub_frame` (fffa9b00): the sender was checked. SUB `link_build_reply` (ffe41126–ffe411a4) sets exactly the bits decoded here, one per `in_get_keyN`. The printed key names stay **I** (`open_OF.md`).
- **C** `mem_step_next_used` (fffa4251), `disp_build_frame_a_meters`, `disp_build_frame_b_scope`, `disp_build_frame_b`, `disp_build_edit_screen`: read in full, with their callers.

## Corrections

- `main_vMA.tsv` 0x3807E and 0x38086 (both C): the comments had TX power and TX deviation swapped. DAC channel 1 is deviation and channel 7 is TX power. The `txrx_ptt_release_sequence` comment in `main_rD.tsv` called channel 7 "TX modulation DAC"; fixed too.
- `mem_step_next_used`: the 10-channel step moves by 10, not 9. It adds 9 and then the loop adds 1.
- `g_sys_err_flags` (0x393CB): only bit 0 is used, as "the last request was refused". It is not a system error state. The name is from the GUI and is kept.

## Rows left I

- 0x38165–0x38169 `g_bk_req_aux1`..`4`, `g_bk_req_flags`: only cleared (`link_st_reset`, `link_abort`, `bk_index_close_wait`). No direct reference sets or reads them for a decision.
- 0x386E1, 0x386E2 `g_menu_fvs_aux0`, `1`: only written with 0 (fffb8ba2, fffb8ba7). No reader found.
- 0x38BDB, 0x38BDC `g_scope_aux_tmr_b`, `a`: counted down at 20 Hz, but nothing found loads them or tests for expiry. The comments now give the exact conditions.
- 0x80000 `SYSTEM_MDMONR`, 0x89163 `S12AD1_ADSAMPR`, 0x8916E `S12AD1_ADSAM`: the accesses fit the RX hardware manual (mode pin wait at fff8fdb5; the 3, 0x20, 2 write sequence at fff9652b–fff9653b), but no register source is in the repo. A manual page or an r_bsp header line settles them.
- fff8fba0, fff8fbc1, fff8fbe2, fff8fc03, fff8fc2c, fff8fc4d `data_busy_*`: the code shows how PE3 is driven, not what the pin is wired to. A schematic or a measurement at the DATA jack settles them.
- fffa2442 `dial_evt_393fd_handler`: no setter of 0x393FD bit 7 and no writer of 0x39743 by direct reference.
- fffb02bc `bt_evt6_set_vox_latch`: input handlers test and clear 0x3956E bit 0, but the meaning of that bit and the source of the event are not shown.
- 0x38777 `g_band_lut_byte_ofs` (GUI name): true in `medit_parse_rx_freq` only. Most users hold the dial step or a channel index there. A neutral name such as `g_step_idx_work` would fit; this is the user's choice.
- 0x3017C, 0x30180, 0x30184 `g_scratch_r0`..`r2` (GUI names): not touched. The project rule says never to name 0x3017C–0x30187, and the harvest table names three cells there. The user has to decide which one stands.

## Proposed edits elsewhere

- `annotations/main/main_vMC.tsv`, rows fff853fe and fff85418: `pll_calc_vco_regs` → `pll_calc_div_regs` in the comments. The table names `g_pll_vco_r6_*` and `g_pll_vco_r5_*` have the same fault; `g_pll_div_r6_*` and `g_pll_div_r5_*` would match. Not checked for use elsewhere.
- `docs/notes/main_vMC.md`, line 28: `pll_calc_vco_regs` → `pll_calc_div_regs`.
- `docs/notes/open_OA.md`, line 199: `pll_calc_vco_regs` → `pll_calc_div_regs`.
- `docs/notes/main_vMB.md`, line 44: `g_beep_dur_table2` (I) → `g_dtmf_start_delay_tbl`.
- `annotations/main/functions.tsv` is generated and still has `pll_calc_vco_regs`; the next rebuild updates it.
- `docs/open-questions.md`, line 41: the counts of `I` rows need a recount once all naming jobs are in.

## New open questions

- **C (code), I (effect):** in `vfo_step_freq` the up path uses the code rounded by `g_subkhz_norm_tbl`, but the down path (fff875a0–fff875b2) overwrites the rounded code with the plain difference. `vfo_align_to_step` fff875bc then puts the VFO back on the grid, so only fast turns and the band scope are affected ([open_H2](open_H2.md) §5).
- Several options look unfinished, since no direct reference writes them: `g_vg_freq_only` (0x39668), `g_scope_pick_x` (0x39A9A, so key 0x87 in the scope does nothing) and the two `g_scope_aux_tmr` cells. An indirect write cannot be excluded.
- In `mem_step_next_used` the downward scan loop has no try limit, while the upward one stops after 2000 tries and starts the power-off sequence. Whether the downward loop can hang with no usable channel was not tested.
