# MAIN range B (fff90000–fff9a000): subsystem map

*Source: MAIN range B, `fff90000`–`fff99fff`. Dated 2026-11-14. Cleaned copy of the workspace findings file.*

Names: `annotations/main/main_rB.tsv` (191 functions, all 191 `FUN_` in range named, 0 left; 36 globals).
Sources: `work/bundle/main` decomp/disasm, ROM tables read big-endian from the flash.bin.
The EEPROM driver (fff96b00–fff99200) and the core items named in main_core/main_eeprom/main_settings are not repeated here.

## 1. Sub-ranges

| Range | Subsystem | Key functions | Globals / ROM |
|---|---|---|---|
| fff902ff–fff90e03 | boot / init leftovers | `main_loop_lockout` (market-code mismatch loop), `boot_xband_rpt_blocked`, `dac8_zero_all`, `dac8_load_cal`, `mtu8_clkout_init` | ROM fff807fd (market code) |
| fff910b2–fff91867 | sound: DTMF, T-CALL, beep sequencer states | `snd_dtmf_tone_on` (dual-tone DDS), `dtmf_seq_load_start`, `dtmf_send_digit`, `snd_tcall_start` (1750 Hz), `snd_dtmf_seq_step`, `snd_*_tick` | DTMF Hz pairs ROM **fff855b8** (941/1336 = '0', 697/1209 = '1', … A–D, *, #). Pitch table fff85594[17] = **1750** (T-CALL) |
| fff91a59–fff9295b | UI event tick (20 Hz / 4 Hz): dial and knob encoders from SUB, countdown timers | `ui_event_tick`, `enc_dial_a/b_event`, `enc_knobs_dispatch`, `enc_knob_a/b_vol_sql`, `sql_level_step`, `timers_countdown_20hz`, `mic_key_repeat_tick`, `tick_4hz` | `g_link_rx_frame[0..3]` = encoder deltas (bit6 = negative). Volume 0x3980b/0x3980c (0..31), squelch 0x3981a/0x3982a (0..16) |
| fff92b3e–fff93323 | microphone keypad (front + rear) | `io_poll_inputs` (dispatcher), `mic_front_key_scan` / `mic_rear_key_scan`, `*_key_dispatch`, `*_pkey_map` (P1–P4 → settings 0x5F–0x62), `*_pkey_function` | key map ROM **fff8080d** (5×5 ladder), A–D remap fff80809 |
| fff9333e–fff9436d | PTT / TX request, P-key functions | `ptt_mic_poll` (adc0 AN005), `ptt_ext_poll` (PORT7.5), `ptt_on_press/release`, `key_fn_tcall`, `key_fn_moni_or_dtmf`, `key_fn_swap_ptt`, `txrx_post_ptt_event`, `txrx_ptt_release` | `g_ptt_flags` 0x397a2 |
| fff934f3–fff93a67 | analog monitors | `meter_smeter_poll`, `sql_poll`, `pwr_supply_voltage_poll` (>17 V → off), `pa_temp_poll` + `fan_on/off` (PORTA.3), `ptt_update_from_link` | cal ee_block2[0x2e] (voltage), ADC poll bits 0x397cb |
| fff9440b–fff94e81 | mic ladder decode; squelch and S-meter tables | `mic_rear_read_key` (adc0 AN006/AN007), `mic_front_read_key` (SUB bytes 0xD/0xE), `sql_build_thresholds`, `sql_set_threshold_read`, `meter_build_tables`, `meter_lvl_*` | squelch curve ROM fff80824; cal points ee_block2 0x18/0x36 (meter), 0x20–0x27 / 0x3E–0x45 (squelch) |
| fff95297–fff95e71 | audio routing, volume, mute, serial DAC | `audio_update`, `audio_eval_rx_gates`, `audio_path_rx/tx`, `audio_set_volumes` (curve fff8087f → fff9a565), `audio_speaker_mute`, `mic_gain_*`, **`dac8_write`** (4-bit ch + 8-bit value bit-bang on PA.1/P6.7/PD.5) | mic gain table fff8089f[settings 0x5d] = {15,24,40,72,CB} |
| fff9607b–fff96b65 | small helpers | `ui_activity_a/b/main` (APO reload), `apo_timer_reload`, `bcd_add_byte`/`bcd_sub_byte`, `bcd_to_bin`, `nibble_to_hex_ascii`, `char_ascii_to_radio` (ROM fff827af) / `char_radio_to_ascii_vreg` (fff828af), `band_get_vfo_rec_ptr` | |
| fff983f8–fff991e3 | boot load and defaults (inside the EEPROM area) | `ee_load_all_at_boot`, `state_sanitize_at_boot`, `mem_clear_all`, `pmg_clear`, `settings_state_defaults`, `vfo_load_defaults`, `home_load_defaults`, `dtmf_clear_all`, `wx_names_clear`, `adj_load_defaults`, `boot_check_state_magic`, `boot_soft_reset`, `boot_factory_reset` | ROM defaults fff81f41/fff81fa1/fff82001 (state, by region), fff82060 (settings), fff820e0 (adjust block), fff82150 (memory record), ptr table fff85be0 (VFO/Home) |
| fff99a86–fff99aa5 | memory list search | `memlist_find_used(_from/_next)` | cursor 0x38779 |

## 2. Notes

- **Mic keypads.** There are two mic paths. The front mic is measured by SUB and arrives in link frame bytes 0xD/0xE. The rear (body) mic uses MAIN adc0 AN006/AN007. Both decode a 5×5 resistor ladder (thresholds 0x1E/0x4E/0x7A/0xAD/0xE2) through ROM fff8080d to these key codes: digits 0–9, 0x0B–0x10 = A–D/*/#, 0x11/0x12 = UP/DWN, 0xFA–0xFD = P1–P4, 0x29. CONFIRMED.
  P-keys map through `g_settings_blk[0x5F..0x62]`, so **settings bytes 0x5F–0x62 are the P1–P4 key assignments**. CONFIRMED. The function codes are 0xE3 (MONI/DTMF, I), 0xE4 (T-CALL, C), 0xDD (PTT on the other band, I) and 0xEA/0xEB (repeat key). The region default writes `settings[0x62]` = 0xE6 or 0xE4 (`settings_state_defaults`).
- **Volume and squelch knobs.** SUB sends encoder deltas in frame bytes 2/3. A knob turns the squelch level (0x3981a/0x3982a, 0–16, EE 0xC8/0xD8) while 0x397a5.5/0x397a4.5 (SQL-adjust mode) is set, and otherwise the volume (0x3980b/0x3980c, 0–31, EE 0xB9/0xBA). Both changes OR 0x90 into `g_sys_flags`, so they go to EEPROM through the normal state-block dirty path (written at power-down). CONFIRMED for the code; the EE offsets come from RAM − 0x39752.
- Calibration (adjust block `g_ee_block2` 0x30328, EE 0x400) contains:
  - S-meter points at +0x18 and +0x36
  - squelch points at +0x20..0x27 and +0x3E..0x45 (set chosen by 0x3984a.0)
  - DAC trims at +0x2C/+0x2D (channels 3/8)
  - the supply-voltage scale at +0x2E

  `adj_load_defaults` restores it from ROM fff820e0 (factory init only).
- The VOX setting (0x39808, EE 0xB6) and VOX MIC (0x39805.7) control the mic-select port lines in `audio_path_rx`.

## 3. Settings storage / SD backup relevance

- No function in this range talks to the SD card or the backup link. Range B only feeds the settings mirrors: `ee_load_all_at_boot` order (VFO ×10, resume block, settings1, block2, id5, stamps, Home ×2, cache, PMG, DTMF ×2, WX names) and the default and reset paths.
- `boot_factory_reset` (fff991e3) runs when the magic is not 0xAA/0x55 or the dest code is above 15. A dest code that does not match the region only causes a soft reset. It writes the dest code and stamps, runs `settings_factory_init`, then software-resets with DPSBKR0=2. `boot_soft_reset` (magic 0x55) runs `settings_soft_reset`. CONFIRMED.
- `ee_load_all_at_boot` replaces any character of the 5-byte ID (`g_ee_id5`) outside 0-9/A-Z/a-z with '*'. A restored backup with bad ID bytes is therefore sanitised at boot, not rejected. CONFIRMED.
- `ee_load_all_at_boot` patches a VFO record whose bytes 0x22/0x23/0x24 are 01 74 00 (byte 0x22 → 0x81) at every boot. This is a migration fix-up that a restore will also go through. CONFIRMED (meaning I).
