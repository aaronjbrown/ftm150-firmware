# Open items, work list OM (questions 21, 26 and part of 13), 2026-12-27

*Source: open questions 21, 26 and 13. Static reading of `work/bundle/{main,sub}` (disassembly first) and of the two flash images. MAIN V01.03, SUB V01.02. Nothing was sent to a radio.*

How "all accesses" was searched: every disassembly line whose resolved reference is the address, the raw flash for the address as a 32-bit immediate or pointer, and (SUB) raw relative branches into the function. Pointers computed at run time cannot be excluded completely by static reading.

## Q21. A backup to a full SD card

**Verdict: resolved from the code, C.** The user sees the popup **"Error"** for about 3 s, never "SD Card Full". A truncated file stays on the card. There is no free-space check. The truncated file is not offered for restore once the card has been indexed again. Not tried on a radio.

**Evidence: SUB**

- `sd_stream_write` SUB ffe6b916: when `fs_fwrite` returns fewer bytes than asked it closes the file (ffe6b9e6) and returns −1 (ffe6b9e9). When `fopen "w"` fails twice it also returns −1 (ffe6b9b5). It reads no errno and does not touch `0x9640`. **C**
- `sd_job_write` SUB ffe68d8d passes the failure on (status `0xFFFF`, ffe68e8f) without calling `g_link_reply_ack`; `sd_job_dispatch` SUB ffe688b4 then sets bit 6 of `g_sd_job_result` `0x9641`. **C**
- `link_build_reply` SUB ffe41051 sends state 6 at `+0x40`, `0x9640` with bit 1 clear at `+0x41`, and `0x40` at `+0x42`. Because `+0x42 & 0x48` is not zero, it **does** echo the job id at `+0x4E` (about ffe41485–ffe41494), and then returns the state to 5 (ffe414a8). So the failure is reported at once and does not depend on MAIN's timeout. This corrects `sub_sd_writer.md` §2. **C**

**Evidence: MAIN**

- `link_sm_poll` MAIN fffabf24 tests result bit 6 (fffabf44) before the job handler runs, so the echoed id is not taken as success. `0x395C2` bit 1 is clear (fffabf52), so the "SD Card Full" popup is skipped, and `link_abort` MAIN fffacaf4 sets link state 7. **C**
- The backup loop is MAIN fffb3ed8–fffb3ee4, inside `bk_menu_backup`. The addresses fffb4057 and fffb4061 named in the question belong to the **restore** branch. The backup loop sees state 7 (fffb3edc) and goes to fffb3ec5, which calls `bk_show_link_error` MAIN fffb41c4: message `0x1B`, an error beep and 60 ticks of 50 ms. **C**
- Message `0x1B` in `g_disp_popup_text_tbl` (fff80e45, stride `0x22`, so fff811db) decodes to **"Error"**. The same table gives `0x1F` (fff81263) "SD Card Full", `0x52` "Saving..." (shown while the backup runs), `0x51` "Loading...", `0x5C` "Completed" with the file name on line 2, and `0x0C` "Formatting...". **C**
- If SUB's scan of a full FAT took longer than MAIN's 100-tick timeout, `link_wait_write_ack` would call the same `link_abort`, with the same message. **C**

**Free space.** `fs_get_free_space` SUB ffe5741a is reached only through `sd_get_capacity_mb` SUB ffe6b687. Its callers are `sd_index_rebuild` SUB ffe6667b, the SD INFORMATION screen (`disp_sdinfo_refresh_capacity` SUB ffe80d22) and `sd_job_card_info` SUB ffe6a513 (op `0x6E`, which MAIN never sends). Nothing on MAIN's backup path tests it. The user can look at SD INFORMATION first. **C**

**What stays on the card**

- `fs_fwrite_core` SUB ffe46ca4 updates the directory entry after every write, short ones included, and errno −11 can only arise when a new cluster is needed (ffe46d49, ffe46f88). The file therefore keeps everything written up to the last cluster boundary. With no free cluster at all the file has zero length; if the directory itself cannot grow there is no file. SUB does not delete the remains. **C**
- With ten backups on the card, `bk_pick_slot_name` MAIN fffac3bb reuses the oldest name, and `fopen "w"` frees that file's clusters before the first write. So the oldest backup is lost even when the new one fails, for whatever reason. Its freed clusters also make a full card unlikely in that case. **C** for the order, **I** for the likelihood.

**Is the partial file offered for restore?** No, in practice. MAIN's list in RAM shows the new name at the top until the index is read again, but the link stays in state 7, so choosing it shows "Error" at once. After the card is re-inserted, or at power-up, SUB indexes only exact sizes: `0x18000` for ALL (SUB ffe67008), `0x400` for SYS (SUB ffe6769f) and `0xA200` for MEM (SUB ffe67d6f). The next backup then reuses the name and truncates the file. **C** One corner case: on a card with 512-byte or 1 KiB clusters, an ALL file cut at exactly `0x400` bytes would pass the size test for a SYS file. **I**

**Two further findings**

- **The link stays blocked after a failed backup.** State 7 ends only when SUB reports a state below 4 (card removed, fffabf3e–fffabf6a) or at a restart (fff9022f). Until then a new backup, a restore or FORMAT shows "Error" at once, because their loops test for state 7 (fffb3edc, fffb4057, fffb4149). **C**
- **A failure while closing the file is shown as "Completed".** For the close (op `0x11`) `0x397AE` bit 7 is already clear (fffada3d), so `bk_check_link_abort` MAIN fffad896 does not set the error flag, and the wait loop fffb3ef4–fffb3f04 tests only `g_bk_req`, which `link_abort` sets to zero. SUB in turn ignores the result of `fclose` (`sd_fclose_if_open` SUB ffe6c752) and always reports op `0x11` as successful. The full-card case is not affected, since clusters are allocated at write time. **C** (code), **I** (that it ever happens)

**What is still unknown:** nothing that code can show. The behaviour has not been seen on a radio.

**Proposed edits**

- `docs/open-questions.md`: remove section 21 and its contents row, and add to the resolved table: `| 21 | A backup to a full SD card | The user sees "Error" for about 3 s, not "SD Card Full". A truncated file stays on the card but fails the index's size check, so it is not offered for restore. There is no free-space check. The card must be re-inserted before SD functions work again. Not tried on a radio. | [open_OM](notes/open_OM.md) |`
- `docs/open-questions.md`, resolved row 15: old `Card full. See question 21 for what follows from it.`, new `Card full. SD backups never set it; question 21 says what the user sees instead.`
- `docs/writeup/07-sd-and-backup.md` §7.5, new paragraph after "Power loss during a backup.": `**Full card during a backup.** There is no free-space check before a backup. When the card fills up, SUB closes the short file and reports a failed job, and MAIN shows "Error" for about 3 s (`bk_show_link_error` MAIN fffb41c4), not "SD Card Full". The short file stays on the card, but the index accepts only exact sizes, so it is not offered for restore, and the next backup overwrites it. Until the card is taken out and put back, or the radio is restarted, every further backup, restore or FORMAT also shows "Error". With ten backups on the card, the oldest is truncated before the new one is written. **C** (code; not tried on a radio)`
- `docs/writeup/05-main-sub-link.md`, row `0x41`: old `does not set it |`, new `does not set it, so a backup to a full card shows "Error" instead (07 §7.5) |`
- `docs/notes/sub_sd_writer.md` §2, the sentence that starts `On failure the id is **not** echoed`: old `On failure the id is **not** echoed, so MAIN times out (100 ticks, `FUN_fffacaf4`). **C** (`FUN_ffe68d8d` sets `EF4A` only when the status is 0).` (it is broken over two lines in the file), new `On failure the handler does not set `EF4A`, but the result byte `0x9641` gets bit `0x40`, and `link_build_reply` echoes the id with it. MAIN aborts on that bit at once (`link_sm_poll` MAIN fffabf44); it does not wait for its timeout. **C** (open_OM.md)`

| file | address | column | old | new |
|---|---|---|---|---|
| main/main_vMB.tsv | fff80e45 | comment | `8 TX PROHIBIT, 0x1F SD Card Full,` | `8 TX PROHIBIT, 0x0C Formatting..., 0x1B Error, 0x1F SD Card Full,` |
| main/main_vMB.tsv | fff80e45 | comment | `0x4B Can't FORMAT,` | `0x4B Can't FORMAT, 0x51 Loading..., 0x52 Saving..., 0x5C Completed + file name,` |
| main/main_backup.tsv | fffb41c4 | comment | `Shows message 0x1B and waits 60 ticks ([0x39513]); called from backup/format menus when link state becomes 7 (abort)` | `Shows popup 0x1B "Error", beeps and waits 60 ticks of 50 ms ([0x39513]); called from the backup, restore and format menus when the link state is 7 (abort), so also for a full SD card` |
| main/main_backup.tsv | fffad896 | comment | `sets error flag [0x397A5] bit2` | `sets error flag [0x397A5] bit2. Not effective for the close (op 0x11): bit7 is already clear then (fffada3d), so a failed close is shown as Completed` |

New open item, if wanted: "MAIN shows 'Completed' when the closing step of a backup fails" (main, sub). The code is settled; only a test with a card removed at the right moment would show it.

## Q26. Dormant recorder and append paths in SUB

**Verdict: confirmed, C.** With MAIN V01.03 no path starts the voice recorder, the WAV player or the append stream. The code is complete, but dormant.

**Writers of the job type**

- The type is one byte of the request, `0xEB32`. It has two writers: `link_init` (0, SUB ffe4023f) and `link_handle_frame`, from frame byte `+0xC8` (SUB ffe40ca0). `sd_job_submit` SUB ffe6861a copies it into the job slot at ffe6876c. The only other write to a slot's type is the copy of the start-up table `ffe372f4` (type 0, SUB ffe66553). **C**
- `sd_job_submit` is called only at SUB ffe40d1c, ffe40d34 and ffe40ff1, all in `link_handle_frame`. `sd_job_dispatch` is called only from `sd_task` (SUB ffe6b50c). Neither address occurs as a pointer in flash. **C**

**Callers of the start functions.** Every chain has one root; no function-pointer table contains any of them. **C**

| Function | Called from |
|---|---|
| `sd_rec_job_start` SUB ffe6a825 | `sd_job_dispatch` at ffe68c65 (type 6) and ffe68cde (type 5) |
| `rec_start_new` ffe6aa62, `rec_start_append` ffe6aafb | `sd_rec_job_start` at ffe6a969 and ffe6a9d5 |
| `rec_capture_on` ffe6e4c1 | `rec_open_new` (ffe6d7c0), `rec_open_append` (ffe6da10), `rec_resume` (ffe6da36) |
| `rec_pause_req`, `rec_resume_req` | ffe40d67 and ffe40d89 in `link_handle_frame`, which cannot run: the local they depend on is set to 0 at ffe40d38. They also need a recording in progress |
| `sd_append_stream_open` ffe6a1bf | ffe6a177, type 2 only (`CMP #2` at ffe6a13b); type 3 is recognised but opens nothing |
| `sd_stream_open_append` ffe6db08 | ffe6a256, and ffe6a347 in an orphan block (ffe6a2b0–ffe6a3a0) that has no caller or pointer |
| the producer of append data, ffe6dc65 | nobody |
| `rec_ctl_dispatch` (player) ffe6a7b4 | `sd_task` when `0xE1E7` is 5. Its only writer, `sd_request_mgmt_job` (ffe6a7a6), needs a frame of kind `0xF9`/06, or op `0x0D` with folder 6 |

**What MAIN V01.03 can send**

- Frame byte `+0xC8` comes from `g_link_p1` `0x395D2` (MAIN fffa6cbc). All its writers store a constant: 1 at fffac113, and 0 at fffac1bd, fffac27c, fffac5ea, fffac6fe, fffac868 and fffac9d6. So types 2 to 6 are never sent. **C**
- The ops are 5, 6, `0x0C`, `0x0D`, `0x11`, `0x50` and `0x73`; the folder (`0x395D3`) is 0, 1 or 3. The first frame byte is `F0`, `F1` or `F3` (`FF` for data frames), never `F9`. So the player cannot start either. **C**

**Other inputs.** The USB vendor requests `0xD1`–`0xD4` only move data to and from the external buffer at `0x070E1000`. Panel keys are only reported to MAIN. Neither submits a job. **C**

**What does run.** The initialisation (`rec_wav_init`, `play_timer_init`), the sample interrupts, `sd_background_poll` with nothing queued, and `sd_rec_recover` SUB ffe6b1a5 at every index rebuild. The last one repairs the WAV file named in `I:\RECBACKUP` if a card brings such a file along. **C**

**What is still unknown:** what MAIN firmware, if any, uses these paths. A damaged frame that still passes the frame check is not considered. **I**

**Proposed edits** (chapters 6 and 7 do need rewording)

- `docs/open-questions.md`: remove section 26 and its contents row, and add to the resolved table: `| 26 | Dormant recorder and append paths in SUB | Confirmed: every start path begins with a job type (2, 5, 6), a folder number or a frame kind that MAIN V01.03 never sends. The recorder, the WAV player and the append stream never run with this firmware pair. | [open_OM](notes/open_OM.md) |`
- `docs/writeup/06-sub-platform.md` line 3: old `the Bluetooth module, the USB port and the voice recorder.`, new `the Bluetooth module and the USB port. It also contains a complete voice recorder, which MAIN V01.03 never starts (6.8).`
- `docs/writeup/06-sub-platform.md` §6.3: old `| 16 kHz record and playback samples | **C** |`, new `| 16 kHz record and playback samples; recording and playback are dormant (6.8) | **C** |`
- `docs/writeup/06-sub-platform.md` §6.8 heading: old `## 6.8 Voice recorder and other services`, new `## 6.8 Other services, and a dormant voice recorder`
- `docs/writeup/06-sub-platform.md` §6.8 row: old `| voice recorder / player | standard RIFF/WAVE,`, new `| voice recorder / player (**dormant**) | complete code, but only job types 5 and 6 start a recording and only a folder-6 or `0xF9` request starts the player, and MAIN V01.03 sends none of them. Standard RIFF/WAVE,`
- `docs/writeup/06-sub-platform.md` footer: old `#20 (board-level facts), #26 (dormant recorder paths)`, new `#20 (board-level facts)`; add `[../notes/open_OM.md](../notes/open_OM.md)` to the evidence list.
- `docs/writeup/07-sd-and-backup.md` §7.7: old `| `I:\RECBACKUP` | recovery journal for voice recordings | **C** |`, new `| `I:\RECBACKUP` | recovery journal for voice recordings. MAIN V01.03 starts none, so it is only checked for, at every index rebuild | **C** |`
- `docs/writeup/07-sd-and-backup.md` §7.7: old `| WAV files | the voice recorder ([chapter 6](06-sub-platform.md)) | **C** |`, new `| WAV files | the dormant voice recorder ([chapter 6](06-sub-platform.md)); not created with MAIN V01.03 | **C** |`
- `docs/writeup/00-overview.md` line 16: old `the Bluetooth module, the USB port and the voice recorder.`, new `the Bluetooth module and the USB port.`; line 25: old `Bluetooth, USB, voice recorder |`, new `Bluetooth, USB (and a dormant voice recorder) |`

## Q13. The parts code can settle

**Verdict: partly settled.** Speed: 9600 bit/s. EEPROM page: MAIN's own writes need 256 bytes or more. PLL register 8 bit 10 is the FM modulation enable, so `0xFB` gives an unmodulated carrier. PA.2 is the S-DX line; PB.7 is an option strap for ASP.

### EEPROM page size

- No write routine splits at a page boundary. Each does one start (`ee_begin_write` MAIN fff96dc2), a chain of bytes and one stop. **C**
- `ee_write_wx_names` MAIN fff97f4a (body `ee_xfer180` fff97f92) writes `0x6800`–`0x68B3` in one cycle, across `0x6840` and `0x6880`. With pages of 128 bytes or less the names would wrap and be damaged. A restore writes the same area in two cycles, 128 bytes at `0x6800` (fffae1d9) and 52 bytes at `0x6880` (fffae20e). Both can only be right with a page of **at least 256 bytes**. **C** (the writes), **I** (the page size, assuming the names work)
- No fixed-address write of MAIN crosses a 256-byte boundary: the largest others are 128-byte blocks at multiples of `0x80`, and the odd-sized ones (80 bytes at `0x5600`, 96 at `0x400`, 16-byte records) stay inside a page. That fits a 256-byte page exactly, but does not exclude a larger one. **C** (the writes), **I** (exactly 256)
- For `0xF4`: a 64-byte write that starts at `0x4C1`–`0x4FF` crosses `0x500`. With 256-byte pages it wraps to `0x400` and overwrites alignment bytes. With 512-byte pages it would not. The address check does not prevent it. **I**, and to be treated as real.

### Serial line speed

| Input | Value | Where |
|---|---|---|
| main oscillator | 16 MHz | not readable in code (**I**, but see below) |
| PLLCR | `0x1700`: no pre-divider, × 12 → 192 MHz | MAIN fff964a7 |
| SCKCR | `0x22C22222`: PCLKB = PLL ÷ 4 = 48 MHz | MAIN fff963fa |
| SMR, BRR, SEMR | `0x01` (PCLK/4, 8N1), `0x4D`, `0x40` | MAIN fff90c66, fff90c7e, fff90c76 |
| SCR | `0x00`, `0x70`, `0xF0`: clock bits 0, internal clock | MAIN fff90c5e, fffacb59, fffacc38 |

- SEMR bit 6 is BGDM (double-speed baud generator) with ABCS = 0, so the rate is PCLKB ÷ (32 × 2^(2n−1) × (N+1)) with n = 1 and N = 77: 48 000 000 ÷ (32 × 2 × 78) = **9615 bit/s**, 0.16 % above 9600. **C** (registers and arithmetic)
- Cross-checks: the clone setting (SMR 0, SEMR 0, BRR `0x26`, MAIN fffb47d7–fffb47e7) gives 38 462, close to 38 400, and the SUB link setting gives 500 000 with the same 48 MHz. A different crystal would put all three off standard rates; so would reading SEMR without BGDM (4808). SUB's rate table (SUB ffe00118) also pairs SMR `01` and BRR `4D` with 9600. **I**, close to certain.
- Assumed: 16 MHz crystal, and the RX65-class meaning of SEMR bit 6.

### PLL register 8 bit 10 (command `0xFB`)

- The PLL is an LMX2571 (question 9). `open_OG.md` decodes R8 bit 10 as FSK_EN, the switch for modulation through the FSK port, which is how this radio applies its transmit audio. **C** (bit set in transmit only), **I** (the audio path)
- `pll_tune_current_band` MAIN fff8a25b is the only code that sets it (fff8a62d–fff8a66f), and only when the band transmits (test at fff8a628). `g_pll_r8` itself holds 2 or 4. There is no band dependence. **C**
- It is left clear in two cases. In PC mode, when `g_rf_cal_flags` bit 3 is set (fff8a633). In adjust mode, when item 0 (REFERENCE) is selected and `0x397CD` bit 7 is clear (fff8a647–fff8a65a). Bit 3 has no other reader; its only writer is `0xFB` (fffad6ef, fffad6f4). **C**
- So `0xFB` is the PC counterpart of the REFERENCE adjustment: **transmit a plain carrier, without modulation, to measure its frequency**. It acts at the next transmit tuning. **C** (same bit, same place), **I** (the purpose)

### PA.2 and PB.7 (command `0xFD`)

**PA.2** is an output, low at start-up (`port_init` MAIN fff90963). It is written in four places: `band_validate_and_init` (fff89148, fff89156), `key_short_dispatch` (fff9ab6e, fff9abaf), `key_long_dispatch` (fff9bc76, fff9bc97) and `0xFD`. All follow `memlist` `0x3984A` bit 0. **C** (`pll_write_reg` and `dac8_write` pulse PA.1, not PA.2.)

- The key is `0x1D`, the panel's **S-DX** key (`open_OF.md`). The four settings it makes, with the label SUB draws (`open_OI.md` §2): **C**

| Setting | `memlist` bit 0 | bit 7 | `audio_cfg` bit 7 | PA.2 | How |
|---|---|---|---|---|---|
| S | 0 | 0 | 0 | low | short press, `0xFD 00` |
| S-DX | 1 | 0 | 0 | high | short press, `0xFD 01` |
| ASP | 1 | 1 | 0 | high | short press, needs PB.7 low; `0xFD 02` |
| AUTO | 1 | 1 | 1 | high | long press, needs PB.7 low; not reachable by `0xFD` |

- With PA.2 the firmware changes the RF BIAS DAC (channel 4, EE block 2 `0x30` or `0x31`; item 9, `adj_item9_rf_bias` MAIN fffa5f0f), the squelch thresholds (`sql_build_thresholds` MAIN fff9459b) and the S-meter calibration. `0xFD` does all but the DAC. **C**
- PA.2 is therefore the hardware side of S-DX, a receiver front-end line for both bands. It is **high** when S-DX is on. "Attenuator" is probably the wrong word: S-DX suggests more sensitivity, not less, with its own bias. **I** The names `AUDIO_ATT_A`, `MEML_ATT_B` and `MEML_KEY_80` are misleading in the same way.

**PB.7** is an input with no pull-up set by MAIN (port B direction `0x24`, fff90a2c; no write to a pull-up register found). It is read in two places only: `band_validate_and_init` (fff89113) and `0xFD` (fffad770). **C**

- Low sets `0x397C3` bit 7, which lets the S-DX key reach ASP and AUTO. High clears a stored ASP setting, and makes `0xFD` refuse values of 2 and up. **C**
- With `memlist` bit 7 set, `audio_speaker_mute` MAIN fff95b84 raises PA.7, muting the speaker while it switches; in AUTO it does so by the S-meter state kept by `sql_poll` MAIN fff935a4. `audio_update` MAIN fff952a7 holds P0.7 high for S-DX without ASP, and low otherwise. So ASP switches something in the received audio path, and PB.7 low says that it is fitted. **C** (the pins), **I** (that ASP is an optional audio-processing part)

**What is still unknown:** the EEPROM marking, the crystal marking, and the circuits behind PA.2, PA.7 and PB.7.

**Proposed edits**

- `docs/open-questions.md` §13, `Unknown`: new text `- **Unknown:** the EEPROM page size. MAIN's own writes need at least 256 bytes; if it is exactly 256, a `0xF4` write starting at `0x4C1`–`0x4FF` wraps into `0x400` (**I**, `notes/open_OM.md`). The circuits behind PA.2 (S-DX) and PB.7 (ASP fitted) are not known.`
- `docs/open-questions.md` §13, `Known`, add: `The registers give 9615 bit/s, that is 9600, with the 16 MHz crystal. `0xFB` turns off FM modulation for the next transmission; `0xFD` selects S, S-DX or ASP (`notes/open_OM.md`).`
- `docs/open-questions.md` §13, `Approach`: old `listen for the `0x20` probe byte at power-up to settle the speed, which needs no reply and changes nothing.`, new `listen for the `0x20` probe byte at power-up to confirm the speed, which needs no reply and changes nothing.`
- `docs/writeup/05-main-sub-link.md` line 11 (the MAIN SCI1 row only; another row has the same ending): old `| **C** (registers), **I** (baud) |`, new `| **C** (registers: 9615 bit/s at PCLKB 48 MHz), **I** (crystal) |`
- `docs/writeup/05-main-sub-link.md` row `0xFB`: old `keep PLL register 8 bit 10 clear in TX (purpose unknown) | ACK | **C** |`, new `leave FM modulation off (LMX2571 FSK_EN, R8 bit 10) at the next transmit tuning, for a plain carrier; the REFERENCE adjustment does the same | ACK | **C**, **I** (purpose) |`
- `docs/writeup/05-main-sub-link.md` row `0xFD`: old `receiver line PA.2, probably an attenuator | ACK | **C**, **I** (purpose) |`, new `receive setting as on the S-DX key: 0 = S, 1 = S-DX (PA.2 high), 2 = ASP; 2 is refused when PB.7 is high | ACK; NAK | **C**, **I** (circuit) |`
- `docs/writeup/04-settings-storage.md` line 21, add at the end: `A restore writes the same area as 128 + 52 bytes, so both only agree with pages of 256 bytes or more. No fixed-address write in MAIN crosses a 256-byte boundary ([open_OM](../notes/open_OM.md)).`

| file | address | column | old | new |
|---|---|---|---|---|
| main/main_state_flags.tsv | 3983a | comment | `bit7 band A ATT (I, long press, PORTA.2)` | `bit7 receive setting AUTO, both bands (long press of S-DX, needs PB.7 low)` |
| main/main_state_flags.tsv | 3984a | comment | `bit0 band B ATT (I), bit7 key latch (?)` | `bit0 S-DX on, both bands (PA.2 high, second RF BIAS, SQL and S-meter calibration), bit7 ASP (needs PB.7 low)` |
| main/main_ui_flags.tsv | 397c3 | comment | `bit7 set at boot fff8911f, enables key 0x1D` | `bit7 set when PB.7 is low (fff8911f): lets the S-DX key 0x1D reach ASP and AUTO` |
| main/main_ui_flags.tsv | 397be | comment | `bit3 PC command 0xFB override (fffad6ef/f4, read fff8a633)` | `bit3 PC command 0xFB: no FM modulation (FSK_EN) at TX tuning (fffad6ef/f4, read fff8a633)` |
| main/main_backup.tsv | fffad6ce | comment | `non-zero leaves PLL R8 bit10 clear at the next TX tune in PC mode` | `non-zero leaves PLL R8 bit10 (FSK_EN, FM modulation) clear at the next TX tune in PC mode, for a plain carrier` |
| main/main_backup.tsv | fffad732 | comment | `PC cmd 0xFD [0/1/2+]: PA.2 + memlist` | `PC cmd 0xFD [0 S/1 S-DX/2+ ASP]: PA.2 + memlist` |

`annotations/main/main_types.spec`, comments only; renaming the constants (`AUDIO_RX_AUTO`, `MEML_SDX`, `MEML_ASP`) is left to the owner of the enum:

- `AUDIO_ATT_A             0x80 I  …` → `AUDIO_ATT_A             0x80 C  receive setting AUTO, both bands (long press of the S-DX key); not an attenuator`
- `MEML_ATT_B              0x01 I  …` → `MEML_ATT_B              0x01 C  S-DX on, both bands: PORTA.2 high, second RF bias and calibration set`
- `MEML_KEY_80             0x80 ?  …` → `MEML_KEY_80             0x80 C  receive setting ASP, needs PORTB.7 low`
- `RFC_PCCMD_FB            0x08 ?  …` → `RFC_PCCMD_FB            0x08 C  PC command 0xFB: no FM modulation at TX tuning; tested by pll_tune_current_band`
