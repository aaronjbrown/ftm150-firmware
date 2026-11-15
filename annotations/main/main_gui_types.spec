# FTM-150 MAIN: the program types the maintainer made in the Ghidra GUI and no other spec lists, applied by
# ghidra_scripts/FTM150ApplyTypes.java after main_merge.spec (annotations/apply-order.toml).
#
# Layouts are exact copies of the types in the maintainer's project, read with FTM150DumpTypes (-readOnly) on
# 2026-11-15: same sizes, offsets, member types and member names, unpacked (align 1). The members have no comments
# there, so none are given here. The meaning of each type is the maintainer's GUI work and has not been reviewed:
# treat it as [I]. Syntax: see main_types.spec; `union` takes the same member lines as `struct`, `setfield` is
#   setfield <struct> <offset> <type> <field> [<C|I|?> <comment...>]
# Member types are written without spaces (`void*`).

# ---------------------------------------------------------------- compiler virtual registers 0x3017C-0x3018F (g_scratch_r*, g_band_ofs)
struct vreg_bytes_t 4  GUI type: a vreg32_t viewed as bytes, most significant first
  0x00 byte 3
  0x01 byte 2
  0x02 byte 1
  0x03 byte 0

struct vreg_words_t 4  GUI type: a vreg32_t viewed as two words
  0x00 ushort hi16
  0x02 ushort lo16

struct name_layout_t 2  GUI type: name/layout code word (g_mem_layout_a.., g_name_layout_end_mask_tbl)
  0x00 ushort codes

union vreg32_t 4  GUI type: one 32-bit compiler virtual register and its uses
  0x00 uint u32
  0x00 void* ptr
  0x00 vreg_bytes_t byte
  0x00 vreg_words_t word
  0x00 vfo_record_t* rec
  0x00 name_layout_t* layout
  0x00 byte* bytes

# ---------------------------------------------------------------- display, entry, PMG, squelch
struct lcd_cell_t 2  GUI type: one LCD text cell (g_lcd_text_cells)
  0x00 byte hi_byte
  0x01 byte lo_byte

struct freq_entry_t 4  GUI type: direct-entry band + BCD frequency (g_entry_vfo_band)
  0x00 byte band
  0x01 bcd_freq_t freq

struct pmg_link_t 5  GUI type: PMG entry that links to a memory channel
  0x00 chan_flags0_t flags
  0x01 byte padding1?
  0x02 ushort mem_idx
  0x04 byte padding2?

union pmg_entry_t 16  GUI type: PMG list entry (g_pmg_list): an inline channel or a link to a memory channel
  0x00 vfo_record_t inline_chan
  0x00 pmg_link_t mem_link

enum sql_mode_word_t 2  GUI type: squelch mode word (g_sql_mode_word_tbl[sql type], vfo_working_t.sql_mode_word)
  SQL_WORD_OFF          0x0
  SQL_WORD_DCS_ENC      0x20
  SQL_WORD_TONE_ENC     0x40
  SQL_WORD_OVERRIDE     0x100
  SQL_WORD_JR_FREQ      0x200
  SQL_WORD_PR_FREQ      0x400
  SQL_WORD_REV_TONE     0x800
  SQL_WORD_DCS          0x2020
  SQL_WORD_TONE_DCS     0x2040
  SQL_WORD_DCS_TSQL     0x4020
  SQL_WORD_TONE_SQL     0x4040
  SQL_WORD_PAGER        0x8080

# main_types.spec declares vfo_working_t.sql_mode_word with this type before it exists; set the field again now.
setfield vfo_working_t 0x0E sql_mode_word_t sql_mode_word C  g_sql_mode_word_tbl[type]; 0x2040/0x4020 swapped by reverse

# ---------------------------------------------------------------- data that uses these types (as in the project)
retype  0003017c vreg32_t 4
retype  00030180 vreg32_t 4
retype  00030184 vreg32_t 4
retype  00030188 vreg32_t 4
retype  0003018c vreg32_t 4
retype  000304a8 pmg_entry_t[5] 80
retype  000386c1 lcd_cell_t[16] 32
retype  00038985 freq_entry_t 4
retype  00039852 name_layout_t 2
retype  00039854 name_layout_t 2
retype  00039856 name_layout_t 2
retype  00039858 name_layout_t 2
retype  0003985a name_layout_t 2
retype  fff853e6 sql_mode_word_t[12] 24
retype  fff85572 name_layout_t[17] 34
