# MAIN range C: fff9a000 to fffa1fff

*Source: MAIN range C, `fff9a000`–`fffa1fff`. Dated 2026-11-14. Cleaned copy of the workspace findings file.*

Source: `work/bundle/main/decomp.c` and `functions.tsv`, plus ROM tables read from the flash.bin (big-endian).
Names are in `annotations/main/main_rC.tsv`: all **153/153** `FUN_` entries are named (108 C, 45 I), plus 23 RAM globals.
No function in this range appears in any ROM pointer table in fff80100 to fff86317. Every one is reached by a direct call.

## Subsystem map

| Sub-range | Subsystem | Key functions | Globals / ROM |
|---|---|---|---|
| fff9a12f-fff9a607 | Bit-banged I2C to an **electronic volume** pair at address 0x88. SDA=PC2; SCL=PB2 (chip 0) or PA5 (chip 1) | `vol_write_reg(reg,val,chip)`. Its caller fff95864 writes regs 1 and 2 from the level table fff8087f and caches the values in 0x3807A-0x3807D | 0x393FE=3 on bus failure |
| fff9a610-fff9a944 | Bit-banged I2C to an **audio IC** at 0x30 (SDA=P67, SCL=P61). Chip identity is INFERRED | `aic_write_reg(reg,val)`. Init is in fff8af36; reg 0x1A comes from fff806ba[g_ee_block2[0x2F]&0xF]; reg 0x34=0x0C/0x0D is switched in adjustment mode | EE 0x42F (block2+0x2F) |
| fff9a945-fff9beae | **Key dispatch** | `key_short_dispatch` / `key_short_band_b` / `key_long_dispatch`, and `key_mode_action(idx)` | Key code in vreg 0x30180, also kept in 0x393D8. ROM fff85ac8 = [mode 0..3][7] handlers (VFO/MEM/HOME/WX × digit, up, down, 0x15, alt up/down, long digit) |
| fff9c3e9-fff9ca81 | **Direct entry** (frequency or memory number from the keypad or the mic selector) | `dent_start`, `dent_add_digit`, `dent_commit_freq`, `dent_commit_mem_ch` | g_entry_buf 0x386ED (0xCA = blank), g_entry_len 0x3942F, g_dent_mem_mode 0x39792, 0x397A1.1 = active |
| fff9cae4-fff9cbef | DTMF memory keys | `dtmf_key_handler`, `dtmf_autodial_request` | g_dtmf_slot_a/b, g_dtmf_empty_cache |
| fff9cc20-fff9deda | **Band scope / PMG view** (g_band_flags4.0 = scope active; 0x3984D.1 = PMG view). Agrees with another range's `scope_exit` at fff8f506 | `scope_enter`, `scope_leave`, `scope_save/restore_band_state`, `scope_cursor_step`, `scope_pick_peak_at_x` | Cursor 0x39745/0x39747 (centre 0x3C), channel tables 0x39910 (A) / 0x39880 (B), level arrays 0x38A63/0x389E9 |
| fff9e448-fff9e688 | Selector cursor, destination-code select | `chsel_cursor_step`, `dest_key_next`, `dest_dial_step` | ROM fff855f6 selector table (40 items per page); fff80954/64/74 destination step tables |
| fff9e80c-fff9f2ff | Memory-list entry, **PMG** | `pmg_mode_toggle`, `pmg_find_dup_freq`, `pmg_alloc_slot`, `memw_*` | g_pmg_list 0x304A8, g_pmg_prev_mode_a/b |
| fff9f64f-fffa1738 | **Memory list and channel edit** (write, move/paste, edit RX/TX freq, name, skip) | `memlist_*`, `medit_*` (parse_rx/tx_freq, commit_name, name_begin) | g_memlist_state 0x393F2 (0 off, 1 list, 2 actions, 3 field edit, 4 paste/confirm), g_medit_item 0x393F3, g_memop_* |
| fffa189d-fffa1fa4 | **UI event poll** (main loop) and scan events | `ui_evt_poll` (0x393FB), `evt_band_dispatch` (0x393FC), `evt_pmg_dispatch` (0x393FD), `evt_dial_dispatch` (ROM fff85b38[mode]), `dual_rx_check_home`, `dual_rx_resume_*`, `band_a/b_reload` | 0x393FB: .5/.4 short key, .3/.2 long key (hold timer in fff928e0). 0x393FC: .7/.6 dual receive back to the working channel, .5/.4 Home busy, .3/.2 look at Home, .1/.0 dial |

Key codes seen (INFERRED from usage): 0x00-0x0A digits, 0x11/0x12 dial or up/down, 0x13 menu, 0x14 band copy (long), 0x15 V/M or MW, 0x18/0x19/0x24 per-band lock, 0x1A back, 0x1B/0x1C scope or band, 0x1D power level, 0x1E enter, 0x21 PMG, 0x22/0x23 band select, 0x25-0x28 remapped by main band, 0x73-0x76 memory-list soft keys, 0x82-0x87 scope/PMG.

## Relevance to settings storage and SD backup

- Every persistent write in this range goes through the existing EE accessors. Nothing here touches SD or the link directly:
  - `mem_store_channel`, `mem_toggle_mgrp`, `mem_delete_channel`: EE 0x800+16n, A2:16n, 0x4CB0+2n.
  - `memw_or_pmg_register`, `pmg_delete_entry`: `ee_write_pmg`, EE 0x5600.
  - `memlist_paste` (WX): `ee_write_wx_names`, EE 0x6800.
  - `dest_code_confirm`: EE 0x47D.
  - `adj_store_measurement`: `ee_write_block2`, EE 0x400.
- Several operating-state fields saved and restored here sit inside the 96-byte state block 0x397F2 (EE 0xA0-0xFF). That block is written at power-down, so these fields end up in a backup:
  - 0x39813/0x39823 (EE 0xC1/0xD1): mode saved on scope entry.
  - 0x39838/0x39848 (EE 0xE6/0xF6): flags1 saved on scope entry.
  - 0x39832/0x39842 (EE 0xE0/0xF0): mode before PMG mode.
  - 0x3981E/0x3981F: WX alert bitmap (set by memlist_paste).
  - A restore taken during scope or PMG mode should therefore bring these back consistently. **INFERRED**
- The audio-IC init reads EE 0x42F (g_ee_block2[0x2F]), which is RF/adjust data: restoring SYS/CLN overwrites the codec setting. **INFERRED**
- `memlist_action_cursor_step` and `memlist_key_dispatch` gate list actions on bit 6 of the SUB status frame bytes g_link_status_src_b[0x9A..0x9D]. Some memory-list actions can therefore be disabled from the SUB side. **CONFIRMED** in code; the reason is unknown.

## Open questions

- Resolved: 0x3984B.3 (menu item 13) is SUB BAND, 1 = OFF (`sub_band_set_off` / `sub_band_set_on`, see open_QC.md).
- The P6 audio chip at I2C 0x30 is unidentified.
- What 0x39A9A holds (a 0..319 position used by `scope_pick_peak_at_x`) is unknown.
