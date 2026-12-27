# FTM-150 SUB: types for the SUB ROM const tables named in annotations/sub/sub_vSE.tsv (agent SE). Little-endian program.
# Syntax as in main_types.spec (struct blocks only).

# ---------------------------------------------------------------- UART baud-rate table entry (FFE00118, FFE0012E)
struct se_sci_baud_t 2  SMR clock select + BRR for one baud code; sci*_set_format ORs data/stop/parity bits into smr
  0x00 byte smr C  SMR/SCSMR base value (CKS bits 0-1)
  0x01 byte brr C  BRR/SCBRR value

# ---------------------------------------------------------------- serial port config word (FFE2F33C, 4 x 6 bytes)
struct se_serial_cfg_t 6  argument of sci1/sci2/sci6/scifa10_set_format
  0x00 ushort baud_x100 C  baud / 100 (0x30,0x60,0x90,0xC0,0x180,0x1E0,0x3C0,0x480,0x9C4,5000); unknown -> 9600 entry
  0x02 byte data_bits C  7 -> SMR.CHR (0x40), else 8
  0x03 byte stop_bits C  2 -> SMR.STOP (0x08)
  0x04 byte parity C  0 none, 1 odd (PE|PM 0x30), 2 even (PE 0x20)
  0x05 byte flow C  flow control as parsed by the uncalled serial_set_format_str: 1 H, 2 X, else 0; no set_format function reads it, 0 in the ROM table

# ---------------------------------------------------------------- bar-graph step (meter / SQL bars, 33 entries)
struct se_bar_step_t 2  one step of a level->bar-width table; readers use only .width
  0x00 byte level C  0..32 (equals the index)
  0x01 byte width C  bar width in pixels passed to disp_fill_rect

# ---------------------------------------------------------------- SJIS code remap pair (sjis_normalize_nec)
struct se_sjis_map_t 4  zero-terminated list of SJIS -> SJIS replacements
  0x00 ushort from C  source SJIS code (lead<<8|trail); 0 ends the list
  0x02 ushort to C  replacement SJIS code
