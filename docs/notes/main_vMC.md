# MAIN ROM const tables 0xFFF83000-0xFFF86317 (work list MC)

*Source: MAIN ROM const tables `fff83000`–`fff86317` (work list MC). Dated 2026-11-15. Cleaned copy of the workspace findings file.*

Source: the MC work list (199 rows), the BE ROM image, and `work/bundle/main` decomp/disasm. Names are in
`annotations/main/main_vMC.tsv` (114 rows, all `C`), new types in `annotations/main/main_vMC.spec`. LCD text uses the radio font
(0-9 = 00-09, A-Z = 0A-23, a-z = 24-3D, space = 64).

## Map

| Range | Contents | Users |
|---|---|---|
| fff832ef-fff83a96 | 8 PLL spur range tables (dword entries, see below) | `pll_lookup_spur_flags`, `pll_lookup_spur_flags_alt` |
| fff83a97 | `"$Index"`, the SD backup index file name | `bk_index_read_start`, `bk_index_rx_part1/2` |
| fff83a9e-fff83c7d | 30 x 16-byte backup file names CLN/MEM/SYS FTM150 00-09, `[mode*10+slot]` | `bk_pick_slot_name` |
| fff83c7e | `"AH086$\0"` model magic of the backup/clone header | bk/clone header build and check |
| fff83c85 | byte[16]: destination codes that need the strap (`g_dest_strap_flags` bit 5) | `pccmd_fe_set_variant` |
| fff83c95 | (first,last) item per menu category 0-11 | menu category navigation |
| fff83cad | P1-P4 defaults, 3 region groups | `menu_mic_program_key_change` |
| fff83cb9 / fff83cf0 | STEP up / down successor, `[vfo_band*11 + step]` | `menu_step_change` |
| fff83d27 | DCS code bytes, 104 | `tone_dcs_build_codeword`, `menu_disp_tone_sql_freq` |
| fff83d8f / fff83f33 | ASCII "D023..D754" / "T067..T254" (not referenced by code, not in my list) | |
| fff83fff-fff84032 | "DCS CODE" title, attr 0x10, "DCS    " soft key, "Write to FUNCTION MENU" hint | `menu_draw_item_list`, `menu_copy_fn_menu_hint` |
| fff84033-fff84e7f | set-mode value labels: 25-byte `mc_lcd_label_t` lists, plus APO (5-byte) and REAR SP (6-byte) lists, CTCSS digits (4-byte) | `menu_disp_*`, `menu_val_*` |
| fff84e80-fff853a5 | sub-screen cells (9/10/12/13/19/21-byte records) for VOX, SUB BAND, PMG, BAND SKIP, P-keys, PAGER, BACKUP, BLUETOOTH, VOICE MEMORY, SOFTWARE VERSION | `menu_scr_*` |
| fff853a6 | destination labels, 16 x 4 chars | `menu_scr_software_version` |
| fff853e6 | `g_sql_mode_word_tbl` (already named) | |
| fff853fe-fff85535 | 12 x word[13] PLL R6/R5 sets per range | `pll_calc_vco_regs` |
| fff85536 | sub-10 kHz fraction in Hz, 16 | `pll_tune_current_band` |
| fff85556 / fff85560 | PMG hold reload word[5] / TOT seconds word[9] | `scope_get_hold_value`, `tx_load_tot_timer` |
| fff85572 / fff85594 | `g_name_layout_end_mask_tbl`, `g_beep_pitch_hz` (already named) | |
| fff855b8 | DTMF (col, row) Hz pairs, 16 | `snd_dtmf_tone_on` |
| fff855f8 | character selector (kind, code), 4 pages x 40 | `chsel_cursor_step` |
| fff8573a | PR FREQ / pager decoder windows, 30 x 4 words | `tone_setup_band` |
| fff8582a | CTCSS decoder periods (750000/f), 50 | `tone_dec_set_ctcss_window` |
| fff8588e | PR FREQ match thresholds for PR 3-30, + 0xFFFF | `tone_dec_aux_a/b` |
| fff8592c | first IF offsets 56.75 / 55.85 MHz | `pll_tune_current_band` |
| fff85934-fff85a9f | PLL reference tables: 3 x dword[26] + dword[13] | `pll_tune_current_band` |
| fff85ac8-fff85bdf | handler tables: keys [mode*7+key], scan ticks, dial, adjust items, band-B display, key-guide layouts (WX table and default-VFO pointers between them are already named) | |
| fff85d0c | PC-command handlers, 31 | `pccmd_rx_poll` |
| fff85db0 | voice-unit command handlers 0x80-0x85 | `vu_st1_idle` |
| fff85ddc / fff85edc / fff85fdc / fff861dc | set-mode per-item tables, 64 each: change, aux, screen builder + flag (8-byte entries), value display | menu dispatch |
| fff862dc.. | `g_dtbl` / `g_btbl` (already named) | |

## Decoded details

- **Spur tables.** Entry = `[MHz 10/1 BCD][kHz 100/10 BCD][sub-10k code << 4][flags]`, keyed on the low three
  frequency bytes. The table is picked by the 100 MHz digit (1/2/4) and by TX/RX. The walk returns the flags of the
  first entry whose key is above the frequency, or of an exact key with bit 6 set. Bit 7 ends the table
  (`99 99 80 C0`). Entries come in pairs (start `00`, end `4n`), so a frequency in (start, end] returns `0x4n`.
  Code bits: bit 0 = spur (PORT9.0 / level tweak), bit 1 → `g_pll_spur_flags` |= 0x20, bit 2 → |= 0x10,
  bit 3 → |= 0x08. Only the TX 4xx table uses codes 42-45. **No table sets bit 3**, so the "spur08" R5/R6 set
  (fff85502/1c), reference table fff85a6c and the bit-3 power scaling in tx_set_power_level (x0xCD/256) are never selected (open_OA.md §6: all 8 tables walked; the BSET #3 at fff8a2ed is the only setter of g_pll_spur_flags bit 3). fff85a6c holds only 13 valid dwords before other
  data at fff85aa0, so the `+13` index would overrun it.
  Tables: TX 1xx 19 ranges (140.25-169.40), TX 4xx 98 (429.875-450.70); RX 1xx 9, 2xx 1 (225.19-225.21), 4xx 57;
  alternate set 17 / 1 / 39 (used when `misc_fb` bit 3 = 0).
- **DCS** (fff83d27): each byte is the low 8 bits of the octal code. Index bit 6 (indices 64-103) adds 0o400, so the
  table covers D023…D371 and then D411…D754.
- **CTCSS**: digits (fff849b7) and decoder periods (fff8582a) both have 50 entries, 67.0 to 254.1 Hz.
- **Destination codes** (fff853a6, by `g_dest_code`): ALL, A2, A3, B2, B3, C2, C3, A4, A4B3, TH, THB3, TW, TWB3,
  F2, F3, FW. Codes 0, 2, 4, 6, 8, 10, 12, 14 and 15 are refused by PC command 0xFE unless the strap bit is set.
  The hidden SOFTWARE VERSION view also prints the market as USA (0), EXP (1), JPN (2), AUS (3) or CHN (4).
- **TOT** (fff85560): seconds 0, 300, 600, 900, 1200, 1800, 60, 120, 180. This confirms the stored order
  OFF, 5, 10, 15, 20, 30, 1, 2, 3 min.
- **PMG** (closes the open point in settings_menu_map.md §2.2, in the ftm150-backup repo): `0x2C4` PMG HOLD 0-4 = **2 / 5 / 10 / 20 / 30 s**
  (labels fff84fa9…). `0x2D9` PMG TIMER 0-2 = 0.5 / 1 / 2 s (fff84f85…). The hold reload is fff85556 = 50, 110,
  210, 410, 610 ticks.
- **VOICE MEMORY**: RX MUTE shows "ON" when `vm_beep` bit 2 is **clear** and "OFF" when it is set. LANGUAGE bit 6
  set = JAPANESE. This matters for the menu-map polarity notes.
- **Set-mode screen flag** (fff85fe0 + 8k): 1 for 35 plain value items, 0 for keypad and the 28 sub-screen items.
- **Menu categories** (fff83c95): 0-5, 6-10, 11-13, 14-17, 18-27, 28-29, 30-38, 39-43, 44-45, 46-48, 49-56,
  57-61. Items 62/63 (M->V, SETUP) are in no category.

## Rows left unnamed (85), all interiors or base-offset artefacts

- Element or field addresses inside the arrays above: fff836fb, fff8395f (spur walk +4); fff83c96 (`.last`);
  label entries fff841dc, fff842ef, fff84321/3a/53/6c, fff8447f, fff844b1/ca/e3, fff84515/2e/47, fff84579/92,
  fff845c4, fff8488b, fff84b60, fff84b92, fff84d54; CTCSS digit fields fff849b8-ba; sub-screen cells fff84f16,
  fff84f4f/58, fff84fa0/a1, fff84fed/ffa, fff85014, fff85021-2c (unrolled copy), fff85203, fff85240, fff85258,
  fff85277/8a/9d, fff852e9…fff85361 (incl. fff8534a), fff853a7-a9; fff855ba (`.row_hz`); fff8581a-28 (PR window
  fields); fff85fe0 (`.simple`); pointer-table rows fff85b1c (WX key row), fff85b44, fff85b58, fff85b5c,
  fff85bc8, fff85bcc.
- Base-minus-offset artefacts: fff855f6 (= chsel base − 2, lies in the DTMF table), fff85888 (= PR table − 6,
  lies in the CTCSS period table), fff85bcc (= key-guide table − 4).
- fff85bbc: the second entry of the band-A display table at **fff85bb8** (disp_band_a_vfo/memory/home). That base is
  not on my list. It should be retyped pointer[3] wherever it is named.
- fff862e0 (`PTR_crt_sbrk`) and fff862e4: these are inside `g_dtbl` (fff862dc, 9 dwords). `g_dtbl` is typed as a
  single `pointer`, so I suggest `dword[9]`.

## Integration notes

- `g_bk_slot_name_tbl` (char[480]) covers the referenced string fff83a9e and 29 unreferenced CLN/MEM/SYS strings.
  If Ghidra has string data items at fff83aae…, they must be cleared before the array type is applied.
- Two auto strings sit inside label data: `s_dddddddddddddddddddddd_fff84e6a` (inside the "ON" label fff84e67) and
  `s_dddddddd_ddddddddddddddddddWRITE_fff85139` (inside the BACKUP rows; level 4 reads it at +0x1C and +0x52, i.e.
  fff85155 / fff8518b). I left the type empty for fff84e67 and fff85116.
- settings_menu_map.md calls fff85cdc a "per-item handler" table. It actually holds the link-state handlers
  (`link_st5_idle`…), and the PC-command table starts at fff85d0c.
- Nothing here bears directly on the EEPROM layout or the MAIN↔SUB frames, apart from the backup header magic and
  file names (already in main_backup_content.md, in the ftm150-backup repo) and the TOT and PMG value meanings above.
