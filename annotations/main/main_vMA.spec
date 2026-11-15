# MA fragment (main). Suggested type for the 128-byte memory-list page buffer at 0x3881B (4 rows x 32 bytes),
# currently labelled g_vfo_cur_band in the project. Not applied to any row of annotations/main/main_vMA.tsv because 0x3881B is
# not in the MA work list; the coordinator may retype 3881b as ma_memlist_row_t[4]. See docs/notes/main_vMA.md.
struct ma_memlist_row_t 32  One memory-list page row: record + name (memlist_load_page, memlist_scroll, memlist_key_dispatch)
  0x00 vfo_record_t rec   C  EE 0x800+16n (0xCA-filled when the channel is unused)
  0x10 char[16]     name  C  EE dev1 16n (0xFF-filled when no name)
