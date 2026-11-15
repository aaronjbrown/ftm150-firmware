# Program types not in any type spec

Found on 2026-11-15 by comparing the `type` rows of a read-only `FTM150ExportState` dump of the maintainer's MAIN
project with the `struct`/`enum` lines of `annotations/main/*.spec`. SUB has none: its 27 program types are all in
`annotations/sub/*.spec`.

These nine MAIN types were made in the Ghidra GUI and never written to a spec (`main_types.spec` says so in its
header: "Types not listed here (vreg32_t, lcd_cell_t, pmg_entry_t, ...) are left untouched"). A clean rebuild therefore
lacks them, and every row that uses them cannot be typed. FTM150ApplyNames reports a type problem for each and keeps
the name:

- existing tables: `main_core.tsv` `g_band_ofs` (`vreg32_t`), `main_settings.tsv` `g_pmg_list` (`pmg_entry_t[5]`),
  `main_ui_flags.tsv` `g_mem_layout_a/b`, `g_home_layout_a/b`, `g_edit_layout` (`name_layout_t`);
- `main_types.spec`: the `vfo_working_t.sql_mode_word` field (`sql_mode_word_t`) and `retype 000304a8 pmg_entry_t[5]`;
- `main_gui_harvest.tsv`: `g_scratch_r0/r1/r2/r4` (`vreg32_t`), `g_lcd_text_cells` (`lcd_cell_t[16]`),
  `g_entry_vfo_band` (`freq_entry_t`), `g_sql_mode_word_tbl` (`sql_mode_word_t[12]`), `g_name_layout_end_mask_tbl`
  (`name_layout_t[17]`).

This is the largest group of differences in [equivalence.md](equivalence.md): 37 of MAIN's 47, and 15 `FTM150CheckTypes`
mismatches.

**Follow-up:** write spec lines for them (the layouts below are exact copies of the project's types, made with
`FTM150DumpTypes`), decide whether they are **C** or **I**, then re-run the rebuild and the equivalence compare. Nothing
was added to the specs here; a spec line needs its own evidence.

| Type | Kind | Size | Used by (harvest rows; see the list above for table rows) | Layout |
|---|---|---|---|---|
| `freq_entry_t` | struct | 4 | `g_entry_vfo_band` MAIN 38985 | +0 `byte band`, +1 `bcd_freq_t freq` |
| `lcd_cell_t` | struct | 2 | `g_lcd_text_cells` MAIN 386c1 (`[16]`) | +0 `byte hi_byte`, +1 `byte lo_byte` |
| `name_layout_t` | struct | 2 | `g_name_layout_end_mask_tbl` MAIN fff85572 (`[17]`); `vreg32_t.layout` | +0 `ushort codes` |
| `pmg_entry_t` | union | 16 | no harvested row | `vfo_record_t inline_chan` / `pmg_link_t mem_link` |
| `pmg_link_t` | struct | 5 | `pmg_entry_t.mem_link` | +0 `chan_flags0_t flags`, +1 `byte padding1?`, +2 `ushort mem_idx`, +4 `byte padding2?` |
| `sql_mode_word_t` | enum | 2 | `g_sql_mode_word_tbl` MAIN fff853e6 (`[12]`) | OFF 0x0, DCS_ENC 0x20, TONE_ENC 0x40, OVERRIDE 0x100, JR_FREQ 0x200, PR_FREQ 0x400, REV_TONE 0x800, DCS 0x2020, TONE_DCS 0x2040, DCS_TSQL 0x4020, TONE_SQL 0x4040, PAGER 0x8080 (all `SQL_WORD_` prefixed) |
| `vreg32_t` | union | 4 | `g_scratch_r0/r1/r2/r4` MAIN 3017c, 30180, 30184, 3018c | `uint u32` / `void *ptr` / `vreg_bytes_t byte` / `vreg_words_t word` / `vfo_record_t *rec` / `name_layout_t *layout` / `byte *bytes` |
| `vreg_bytes_t` | struct | 4 | `vreg32_t.byte` | +0..+3 `byte` fields named `3`, `2`, `1`, `0` |
| `vreg_words_t` | struct | 4 | `vreg32_t.word` | +0 `ushort hi16`, +2 `ushort lo16` |

All types are unpacked (`packing=false`, align 1).

Note on `vreg32_t`: three of the harvested labels (`g_scratch_r0`–`r2`) sit in MAIN `0x3017C`–`0x30187`, the compiler's virtual
registers, which the naming rules say not to name as globals. They are kept in the harvest because they are the
maintainer's own GUI work; whether they stay is the maintainer's call.
