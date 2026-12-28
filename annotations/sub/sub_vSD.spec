# FTM-150 SUB: types for the SUB ROM const tables named in annotations/sub/sub_vSD.tsv (agent SD). Little-endian program.
# Syntax as in main_types.spec (struct blocks only).

# ---------------------------------------------------------------- LCD bitmap / glyph descriptor (FFE37488..FFE3D870)
struct sd_glyph_t 12  bitmap descriptor passed to disp_draw_bitmap / ui_get_bytes_0_2 (reads w,h); fonts index arrays of these
  0x00 ushort width C  pixels
  0x02 ushort height C  pixels
  0x04 pointer pixels C  w*h bytes, row-major, one byte per pixel (0x00 off, 0xFF on), in ROM FFE00258..FFE2F0xx
  0x08 dword reserved I  always 0 in every descriptor checked

# ---------------------------------------------------------------- on-screen keyboard key (24 tables of 40 at FFE3952C, stride 0x1E0)
struct sd_key_t 12  one key of a keypad/keyboard page; renderers loop 40 keys
  0x00 byte x C  0xFF = key slot unused
  0x01 byte y C
  0x02 ushort pad I  0
  0x04 pointer cap C  sd_glyph_t* normal key cap (size also used to blank the key when b13e[i] bit4)
  0x08 pointer cap_pressed C  sd_glyph_t* drawn when b13e[i] bit5

# ---------------------------------------------------------------- S-meter segment (8 tables of 10)
struct sd_smeter_seg_t 16  segment i is drawn while the S level >= thr
  0x00 byte thr C  1..10
  0x01 byte x C  x offset of the segment
  0x02 ushort pad I  0
  0x04 pointer glyph_style0 C  sd_glyph_t*
  0x08 pointer glyph_style1 C  sd_glyph_t*
  0x0C pointer glyph_style2 C  sd_glyph_t*

# ---------------------------------------------------------------- serial ring init (FFE36FD8, 4 entries)
struct sd_serial_ring_init_t 12  copied by serial_init_all into g_serial_rings[port] +4..+0xF
  0x00 dword rx_buf C  RAM address
  0x04 dword tx_buf C  RAM address
  0x08 ushort rx_size C
  0x0A ushort tx_size C

# ---------------------------------------------------------------- SD job slot (init tables FFE372F4, FFE37384)
struct sd_job_slot_t 36  layout of g_sd_job_slots entries (0x22E8C / 0x22F1C), field names from sub_sd.tsv
  0x00 ushort op C
  0x02 ushort type C
  0x04 ushort folder I
  0x06 ushort pad06 I
  0x08 dword dir C  char* directory buffer (0x9643..)
  0x0C dword name C  char* file name buffer (0x9843..)
  0x10 dword len I
  0x14 dword off I
  0x18 ushort result I  result or count
  0x1A ushort pad1A I
  0x1C dword rsv I
  0x20 dword data C  byte* data buffer (0x98C3 + 0x400*n)

# ---------------------------------------------------------------- C runtime section tables (rt_initsct)
struct sd_sect_copy_t 12  _INITSCT D-table entry
  0x00 dword src_start C  ROM
  0x04 dword src_end C  ROM (exclusive)
  0x08 dword dst C  RAM

struct sd_sect_clear_t 8  _INITSCT B-table entry
  0x00 dword start C  RAM
  0x04 dword end C  RAM (exclusive)

struct sc_rec_queue_msg_t 20  message passed by value to rec_queue_post, play_read_chunk, rec_write_chunk
  0x00 ushort kind C  0 = play, 1 = record
  0x02 ushort pad I
  0x04 uint arg I  record: path pointer 0x25E2A
  0x08 uint len C  record: byte count
  0x0C pointer buf C
  0x10 uint file_off C  play: file offset

struct sb_bt_vox_t 6  BT VOX parameters passed by value to bt_vox_set_params
  0x00 byte cmd C
  0x01 byte enable C
  0x02 ushort delay C  ms
  0x04 ushort level C  threshold
