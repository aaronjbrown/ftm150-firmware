# Uncalled MAIN functions (job G7)

*Scope: the 47 functions of MAIN that nothing outside the group calls or points to, seeded by `annotations/main/seed_entries.txt`, plus the timing of `delay_nops` and `delay_short`. Sources: `work/bundle/main` (disassembly first) and the big-endian ROM image. All addresses are MAIN. Table: `annotations/main/main_gG7.tsv`.*

## What the code is

**It is leftovers, not a removed subsystem.** 35 of the 47 are one-line wrappers `snd_beep_NN` around `snd_beep_play` fff91471. The other 12 are unused twins of live helpers. No search of the ROM for a pointer to any of the 47, in either byte order, found one. **C**

**One of them completes a feature: a 5 MHz dial step.** `dial_step_5mhz_toggle` fffa2bc8 is the only code that sets `WK_STEP_5MHZ` (0x30503/0x30513 bit 2, at fffa2c4c). The rest of the feature is still in live code: `vfo_calc_dial_step` fff8674c multiplies the dial count by 5 MHz, `disp_freq_digits` fffab4ea blanks the kHz digits, and the timeout in `timers_countdown_20hz` fff9216f clears the bit. Nothing live sets the bit, so those branches never run in V01.03. **C** (all writes to the two bytes that the disassembly resolves were checked; a write through a pointer it does not resolve would not show). The function may never have been finished: it loads 0x30503, then tests bit 7 of 0x3017F (fffa2bfb), a leftover value. The live twin `dial_fast_step_toggle` fffa2a77 tests bit 7 of the byte it loaded, `WK_HOME_REC`. That this is a mistake is **I**.

## Counts

| | Functions |
|---|---|
| In the work list | 47 |
| Named, C | 47 (35 `snd_beep_NN`, 12 others) |
| Named, I | 0 |

The names say only what the code does. What event each unused beep was meant for is not shown anywhere.

## Beeps

The number in R1 is a beep id, 1 to 0x35, an index into `g_beep_seq_ptrs` fff85bf4. The names follow the live `snd_beep_NN`. Each comment gives the pitches from fff85594 and the times from `g_beep_dur_table` fff8246e in ms. **C**

- Of the 53 ids, 17 can sound: 01, 02, 04–07, 0C–11, 2E, 30–33. Of the other 36, 35 have an uncalled wrapper and 2D has none. **C**
- `snd_beep_play` treats ids in groups, which the older comment does not say. Ids 0x2A–0x2F are the only ones accepted while either band transmits (fff91485–fff914b9). Ids up to 0x15 need BEEP on, 0x3983D bit 3 (fff9153b). Ids from 0x32 set `SKF_BEEP_PLAYING` 0x39798 bit 4, which blocks ids below 0x32 until `snd_beep_stop` (fff914d1, fff9152a). **C**

## Delays

CPU clock 48 MHz (`main_core.md` §1, **C**), so one cycle is 20.8 ns. The NOP counts are **C**. The times are **I**: they assume one cycle per NOP and about 6 cycles for BSR plus RTS, and leave out interrupts.

| Function | Content | NOPs alone | With calls | If it had been 17 NOPs |
|---|---|---|---|---|
| `delay_nops` fff965a1 | 232 NOPs + RTS | 4.83 µs | about 5.0 µs | about 0.5 µs |
| `delay_short` fff96582 | 10 × `delay_nops` | 48.3 µs | about 50 µs | about 5 µs |
| `delay_nops_40` fff9668a, uncalled | 40 NOPs + RTS | 0.83 µs | about 1 µs | – |

What the callers wait, at 50 µs per `delay_short`:

| Caller | Count | Time |
|---|---|---|
| `audio_speaker_mute` fff95b84 | 1, then 60 | 50 µs, then 3 ms |
| `main` fff8fda9, two loops | 50 | 2.5 ms each (the power-key loop also calls fff9072f each time) |
| `txrx_ptt_release_sequence` fffa22bc | 100 | 5 ms |
| `sys_init_and_run` fff90069; `ifc_init_regs` fff8af36 after the ADC3101 reset | 200 | 10 ms |
| `clone_rx_poll` fffae970 | 20 | 1 ms |
| `pccmd_f2_factory_reset_off` fffad58c | 10 × 256 | 0.13 s |
| Reset paths: `key_check_reset_code`, `adj_key_dispatch`, `dest_code_confirm`, `pccmd_3a_reset`, `sys_software_reset` | 10,000 then 20,000 | 0.5 s then 1.0 s |

The ADC3101 bus (`aic_i2c_send_byte` fff9a6c5) uses three `delay_nops` per bit, so a bit takes at least 15 µs and the clock is at most about 67 kHz. **I**

**Comments and notes that used 17 NOPs: none is left with a wrong time.** A search of `annotations/`, `docs/`, `agents/`, `tools/` and `ghidra_scripts/` finds the number only in `main_core.tsv` (row fff965a1) and `docs/notes/main_core.md` line 111, both already corrected. No text gives a time or a bus speed worked out from it. The rows that mention these delays give loop counts only, and the counts are right: `main_rD.tsv` fffa22bc (100×), `main_core.md` lines 54 and 59 (50 and 200×), `open_OG.md` line 24 (200).

A related error did turn up: `stub_nop2` fff966b3 is called an empty function, but it is 16 NOPs + RTS, a delay of about 0.5 µs between edges in `pll_write_reg`, `dac8_write` and the `vol_i2c_*` functions. **C** (content and callers)

## RAM cells and older "no reader / no writer" statements

Cells checked: 0x30503/13, 0x3056F/7F, 0x39748, 0x397C3, 0x397CD, 0x39797, 0x3979F, 0x393CC, 0x393CE–D2, 0x302F8, 0x3985A, 0x39A8E, 0x39833/34 and the beep state 0x39436–39, 0x3877B, 0x39798, in `annotations/main`, `docs/notes`, `docs/writeup` and `docs/open-questions.md`. No statement of that kind about these cells is made wrong by the new code. Three things need a change:

- **0x3985A and 0x302F8** are described as loaded from the EEPROM by `ee_access_edit_layout` and `ee_access_edit_name`. The read direction is used only by the uncalled `ee_read_edit_layout` and `ee_read_edit_name`. In live code both accessors only write, and only from `mem_delete_channel` (fffa0265, fffa0269). The list fills the cells from its page rows. **C**
- **0x30503 bit 2** has no live writer that sets it, which no row says.
- **0x393CE–D2** (`g_ee_id5`): the only references are the EEPROM accessor and the boot check in `ee_load_all_at_boot`. The five characters are read and cleaned at boot, then nothing with a resolved address uses them. **C** for the resolved references.

## Proposed edits elsewhere

| File | Row or line | Old | New |
|---|---|---|---|
| `annotations/main/main_eeprom.tsv` | line 147, `comment` row fff97982 | whole row (`[C] Uncalled write twin of ee_read_id5 … not a function in Ghidra`) | delete: it is a function now, and the row competes with the plate comment from `main_gG7.tsv` |
| `annotations/main/main_eeprom.tsv` | fff97976 | `Write twin at fff97982 is dead code (no caller)` | `Write twin ee_write_id5 fff97982 is uncalled` |
| `annotations/main/main_ui_flags.tsv` | 3985a | `loaded from EE 0x4CB0 + 2 x channel by ee_access_edit_layout (fff97b5d)` | `copied from the memory-list page row (memlist_open fff9e7ea, memlist_cursor_step fff9e992, memlist_refresh_sel fffa0a83); the direct EE read ee_read_edit_layout fff97b2d is uncalled` |
| `annotations/main/main_vMA.tsv` | 302f8 | `EE dev1 addr idx*16 (ee_access_edit_name), copied` | `written to EE dev1 addr idx*16 by ee_write_edit_name (the read twin fff97ab2 is uncalled), copied` |
| `annotations/main/main_types.spec` | line 109 | `WK_STEP_5MHZ      0x04 I  5 MHz dial step (vfo_calc_dial_step: multiplier x 5; disp_freq_digits blanks the kHz digits)` | `WK_STEP_5MHZ      0x04 C  5 MHz dial step (vfo_calc_dial_step: multiplier x 5; disp_freq_digits blanks the kHz digits); set only by the uncalled dial_step_5mhz_toggle fffa2bc8, so never set in V01.03` |
| `annotations/main/main_rB.tsv` | fff966b3 | `Empty function (RTS), called around dac8_write` | `16 NOPs + RTS: short delay between edges in pll_write_reg, dac8_write and the vol_i2c_* functions` (a name such as `io_delay_16nop` would fit better) |
| `annotations/main/main_core.tsv` | fff965a1 | `232 NOPs + RTS (fff96689).` | `232 NOPs + RTS (fff96689), about 5 us at 48 MHz.` |
| `annotations/main/main_core.tsv` | fff96582 | `calls delay_nops 10 times` | `calls delay_nops 10 times, about 50 us at 48 MHz` |
| `annotations/main/main_core.tsv` | fff91471 | `sets g_beep_state=1. The decompiler` | `sets g_beep_state=1. Only ids 0x2a-0x2f play during TX; ids up to 0x15 need BEEP on (0x3983d.3); ids from 0x32 set SKF_BEEP_PLAYING, which blocks lower ids. The decompiler` |
| `docs/notes/main_vMB.md` | lines 77–78 | `The 0x35th pointer (fff85cc4 → fff825ac "00 CF FF") is used too.` (split over two lines) | `The 0x35th pointer (fff85cc4 → fff825ac "00 CF FF") is a valid entry, but its only user, snd_beep_35 fff91420, is uncalled.` |
| `docs/notes/settings_memory_map.md` | line 251 | `` `fff97982` is an uncalled write twin of `ee_read_id5` `` | `` `ee_write_id5` `fff97982` is an uncalled write twin of `ee_read_id5` `` |

`AGENTS.md` §1 (function counts) and `docs/open-questions.md` §27 (MAIN "about 900 bytes of such gaps") also predate the new functions.

## Open

- Which key or menu choice was meant to call `dial_step_5mhz_toggle`. Nothing in MAIN shows it; another firmware version might.
- The events behind the unused beeps.
- The exact delay times need a pin measurement, for example the ADC3101 clock on P61.
