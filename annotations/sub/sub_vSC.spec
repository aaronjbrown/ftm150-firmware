# FTM-150 SUB: types for the RAM variables named in annotations/sub/sub_vSC.tsv (agent SC). Little-endian program.
# Syntax as in main_types.spec (struct blocks only).

# ---------------------------------------------------------------- SD job header / reply block (0xE3D8, 0xE3EA, 0xE3FC)
struct sc_sd_job_hdr_t 18  SD job header; the reply block 0xE3FC is a copy that the handlers then overwrite
  0x00 ushort code      C  job: request word 0; reply: 0x0090
  0x02 ushort count     C  job: number of slots (1); reply: 1
  0x04 ushort w4        C  reply: card type (g_sd_reply_card_type)
  0x06 ushort status    C  reply: 0 ok / 0xFFFF error
  0x08 uint   d8        I  cleared
  0x0C uint   dC        I  cleared
  0x10 ushort w10       I  cleared

# ---------------------------------------------------------------- 20-byte file I/O message (rec queue, 0x249B8, 0x24E08)
struct sc_sd_io_msg_t 20  message handled by play_fread_msg / rec_fwrite_msg / sd_append_fwrite
  0x00 ushort dir       C  0 = read, 0xFFFF = write
  0x02 ushort pad       I
  0x04 uint   arg       I  play: caller arg; append: path pointer 0x5A2D6
  0x08 uint   file_off  C  file offset
  0x0C pointer buf      C  data buffer
  0x10 uint   len       C  byte count

# ---------------------------------------------------------------- WAV header template (0x55F60)
struct sc_wav_header_t 44  canonical 44-byte PCM WAV header built by rec_wav_init
  0x00 uint   riff_id     C  "RIFF"
  0x04 uint   riff_size   C  file size - 8 (fixed on close)
  0x08 uint   wave_id     C  "WAVE"
  0x0C uint   fmt_id      C  "fmt "
  0x10 uint   fmt_size    C  16
  0x14 ushort format      C  1 = PCM
  0x16 ushort channels    C  1
  0x18 uint   sample_rate C  16000
  0x1C uint   byte_rate   C  32000
  0x20 ushort block_align C  2
  0x22 ushort bits        C  16
  0x24 uint   data_id     C  "data"
  0x28 uint   data_size   C  file size - 0x2C (fixed on close)

# ---------------------------------------------------------------- ADC channel slot (0xE414, 4 entries)
struct sc_adc_ch_t 4  per-channel enable flag and latest value
  0x00 byte   enable    C  [0] VOX detector on, [1] recording capture on
  0x01 byte   pad       I
  0x02 ushort value     C  latest sample ([0] = S12AD_ADDR0)

# ---------------------------------------------------------------- CMT3 soft timer (0x5A190, 7 entries)
struct sc_soft_timer_t 8  isr_cmt3_soft_timers increments count while count < limit and limit != 0
  0x00 uint limit C  ticks (10 ms) set by tmr_start; 0 = stopped
  0x04 uint count C  elapsed ticks

struct sc_rt_file_t 72  C-library FILE (stdin 0x5BA84, stdout 0x5BACC, stderr 0x5BB14); field names marked I follow the Dinkumware library
  0x00 word     mode     C  1 read, 2 write; stderr 0x802
  0x02 byte     handle   C  0, 1, 2
  0x03 byte     f03      I
  0x04 pointer  buf      C  buffer start
  0x08 pointer  bend     C  buffer end
  0x0C pointer  next     I
  0x10 pointer  rend     I
  0x14 pointer  wend     I
  0x18 pointer  rback    I  initially &cbuf
  0x1C pointer  wrback   I  initially &f24
  0x20 dword    f20      I
  0x24 byte[32] f24      I
  0x44 byte     cbuf     C  one-byte buffer
  0x45 byte[3]  pad      I
