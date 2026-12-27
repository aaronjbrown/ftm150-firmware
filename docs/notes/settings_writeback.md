# FTM-150 MAIN V0103: settings write-back (RAM ↔ settings EEPROM)

*Source: MAIN settings write-back and boot load. Dated 2026-11-14. Cleaned copy of the workspace findings file.*

Scope: when and how MAIN commits settings from RAM to the I2C settings EEPROM, and how it loads them at boot.
Source: `work/bundle/main` and `FTM-150_MAIN_EXP_V0103.SFL.FFF80000.flash.bin` (vector table, ROM defaults).
EE addresses and RAM mirrors are as in `settings_memory_map.md`. Names are from `annotations/main/main_settings.tsv`. The
EEPROM accessors (fff96b00–fff99200, owned by `main_eeprom`) are called by placeholder `EE<op>(…)` plus their address.
**C** = CONFIRMED (seen in code or data), **I** = INFERRED.

## 0. Summary

- **There are two policies.** **C**
  1. **Write-through.** Everything except the 128-byte "resume/state" block at EE 0x0080–0x00FF goes to EEPROM
     straight away, inside the handler that changes it. This covers the settings block (EE 0x280, written whole on
     every dial step), memory channels, names, Home records, VFO slot records, PMG, DTMF, WX names and the
     adjustment block.
  2. **Write-back.** The state block (A/B current records + RAM 0x397F2–0x39851) lives in RAM. A change only sets
     **dirty bit `g_sys_flags` 0x393CC.7**. The block is written in one 128-byte transfer (`EEsave_state` =
     `fff981e3`) at power-off, at power-fail, or at a few explicit events (§4).
- There is **no delayed-save timer** and no periodic flush. The only callers of `fff981e3` are listed in §4, and no
  timer routine calls it or `fff97fed`. **C**
- **Power-fail path.** The supply-sense input raises IRQ14 (vector 78), handled by `isr_power_fail` (`fff8fd7a`).
  If the I2C bus is idle and the dirty bit is set, the ISR saves the state block immediately. If a transfer is in
  progress, it only sets `0x39797.3`, and the STOP routine `fff98180` performs the save when the transfer ends.
  **C**
- **Boot.** The firmware reads EE 0x80 (128 B → RAM 0x397D2), then all VFO slots, settings, the RF block, the
  Home records and the caches. It then checks the magic `g_state_magic` (EE 0xFF): 0xAA = valid, 0x55 = soft reset,
  anything else = full init. **C**

## 1. Key RAM state

| RAM | Name | EE | Meaning | Status |
|---|---|---|---|---|
| 0x393CC | `g_sys_flags` | – | b7 = state block dirty; b6 = EE bus busy (set by `fff96dac`/`fff96dc2`, cleared by `fff98180`); b5 = band A selected (A/B select for every accessor); b4 = redraw; b1 = woke from deep standby; b0 = software-reset boot | C (b4 I) |
| 0x39797 | (main_eeprom) | – | b2 = EE direction (0 read / 1 write); **b3 = power-fail pending** (set by ISR `fff8fd7a`) | C |
| 0x3018B | `g_band_ofs` | – | 0 / 0x10 band offset (`fff96ae8`) | C |
| 0x397D2 / 0x397E2 | `g_resume_rec_a/b` | 0x80 / 0x90 | resume records, only used at boot | C |
| 0x397F2–0x39851 | `g_region` … `g_state_magic` | 0xA0–0xFF | operating-state block (modes, channels, bands, flags, state-type menu items) | C |
| 0x39812/0x39822 | `g_mode_a/b` | 0xC0/0xD0 | 0 VFO, 1 MR, 2 Home | C |
| 0x39814/0x39824 | `g_mem_ch_a/b` | 0xC2/0xD2 | memory index | C |
| 0x39816/0x39826 | `g_vfo_band_a/b` | 0xC4/0xD4 | VFO band 0–4 | C |
| 0x30198 / 0x301E8 | `g_vfo_recs_a/b` | 0x100 / 0x150 (+16·band) | 5 VFO slots per band | C |
| 0x30298 / 0x302A8 | `g_home_rec_a/b` | 0x1A0 / 0x1F0 (+16·band) | current Home record | C |
| 0x302C8 / 0x302D8 | `g_mem_rec_a/b` | 0x800+16n | recalled memory record | C |
| 0x30000 | `g_settings_blk` | 0x280–0x2FF | menu settings block (RAM is 256 B; only the first 128 are stored) | C |
| 0x38965 / 0x38975 / 0x39ACA / 0x39A8E | `g_memop_rec/name/layout/index` | – | staging buffers for store/delete | C |
| 0x39401 / 0x39400 / 0x39402 | `g_menu_item/level/subitem` | – | set-mode position | C |

## 2. Boot load (call graph)

```
reset_entry fff80000 → sys_boot_main fff8fda9                                    C
  ├ init clocks/ports; PIDRC 0x8C04C.0 = 0 (no supply) → pwr_reset_or_standby fff90695
  ├ ADC fff96290(8) < 0x39 → fff90695; > 0xF2 → pwr_shutdown fff906cd           (supply check, I)
  ├ EEbus_recover fff982f1 (fail → fff90695)
  ├ boot_read_dest_code fff99302: strap 0x8C042 → 0x397B6.5; EEread 0x47D → 0x3942D (fff9786c)
  ├ EEread_resume fff9803e: EE 0x80..0xFF → RAM 0x397D2..0x39851
  ├ DPSBKR0 0x8C2A0: 1 = woke from deep standby → 0x393CC.1; 2 = SW reset → 0x393CC.0;
  │   else (cold) set 3 and, if magic ≠ 0xAA, pwr_enter_standby fff9072f
  ├ EEload_all fff983f8:
  │    EEread VFO slots 0x100/0x150 (5 per band, fff97307)
  │    EEread_resume again; copy 0x397D2 → VFO slot[g_vfo_band_a] (or 0x302C8 if 0x39836.4), 0x397E2 → band B
  │    EEread 0x280 → 0x30000 (fff97fe1); 0x400 → 0x30328 (fff97eeb); 0x478 → 0x393CE (fff97976, sanitised to '*')
  │    EEread 0x47E/0x47F stamps; Home rec/name/layout for A and B (fff97422/fff979c0/fff97a38)
  │    used-cache 0x305A4 (fff98692); PMG 0x5600 (fff97db3); DTMF slot A/B (fff9729c); DTMF empty cache (fff9903d)
  │    clear 0x303C8 (fff98fe2); WX names 0x6800 (fff97f3e)
  ├ (wait for SUB heartbeat 0x39798.5)
  ├ EEstate_sanity fff9863f: magic not 0xAA/0x55 and EE 0xAA ≠ 0xFF → magic := 0xAA; bands > 4 → 1 / 3
  ├ EEcheck_magic fff99146:
  │    0x55 → fff991c3 → settings_soft_reset fff99340
  │    0xAA → if 0x3984B.7 = 0: check dest code (fff99298) vs g_region; mismatch → soft reset; match but strap changed (0x397B6 bit 5 ≠ bit 4) → re-map (fff99258) + EEwrite 0x47D (fff97881), soft reset; code > 15 → full init
  │    other → EEfull_init fff991e3: dest_code_default, EEwrite 0x47D/0x47E/0x47F, settings_factory_init, SW reset
  ├ power-on key combos (only when 0x393CC.1): boot_scan_poweron_keys fff9038c,
  │    boot_key_toggle_xband_rpt fff9048d, boot_key_toggle_menu_cat_screen fff90529 (each calls fff981e3 if it changes state)
  ├ pccmd_probe_at_boot fff90555 (renamed; see correction below. On a '0' reply it may set region 0x30 and save, I)
  └ sys_post_boot_init fff90069 → pwr_fail_irq_enable fff90618; stamp 0x393D4 ≠ ROM fff807fd → 0x397CC.5 + fff902ff
```
All steps **C** unless marked.

## 3. Runtime edits → commit

### 3.1 Set mode

- `menu_on_dial` fffb128b → `menu_dispatch_change` fffb16b9 calls `ROM fff85ddc[g_menu_item]`, then sets the
  redraw bit. **C**
- The change handlers commit in one of three ways (**C**):

  | Kind | Helper | Effect | Examples |
  |---|---|---|---|
  | Settings-block items (and some state items) | `menu_commit_settings` fffb4d84 | sets dirty b7 and **writes all 128 B of 0x30000 → EE 0x280 at once** (fff97fed) | MIC GAIN fffb2184, APO fffb2e9e, TOT fffb22eb, DIMMER fffb1dcf, BEEP fffb27c9 … (23 callers) |
  | State-block-only items | inline `0x393CC |= 0x90` | dirty only; written at the next power-down | S-METER SYMBOL fffb1f42, BACKLIGHT fffb1f88, VOX fffb21c2, SUB BAND fffb24d2, MEMORY LIST MODE fffb2629, AUTO DIALER fffb22be, … |
  | Channel-record items | `menu_commit_channel` fffb4d01 | VFO → dirty only (the record is saved as EE 0x80/0x90); Home → EEwrite 0x1A0/0x1F0 (fff9742e); MR → EEwrite 0x800+16n (fff97680), skipped for PMS recalls (0x39836.4) | TX POWER fffb1fbc, SQL TYPE fffb34ce, STEP fffb2d46, TONE fffb3688, … (12 callers) |

- Special handlers (**C**):

  | Handler | What it writes |
  |---|---|
  | `menu_pmg_change` fffb2657 | `0x30059`/`0x30044` → EE 0x280; PMG CLEAR → fff98877 (EE 0x5600) |
  | `menu_item_list_step` fffb1728, `softkey_assign_slot` fffb0edf, `softkey_delete_slot` fffb12f4 | EE 0x280 |
  | `menu_memory_reset` fffb4a0b (item 60) | `fff981e3` + `fff98757`, then reboot |
  | `menu_factory_reset` fffb4b60 (item 61) | `settings_soft_reset`, then reboot |

### 3.2 Channel and memory operations (all write-through)

See the table in §5. Memory-list keys go through `memlist_key_dispatch` fff9f39b. The store primitive is
`mem_store_channel` fffa165d, which writes the record, name, layout word and the used-cache byte. **C**

### 3.3 Dirty-bit setters

77 functions OR 0x80/0x90 into 0x393CC (decomp grep). Examples: dial/frequency changes (fff890ed, fff894f7,
fff896f9), band/mode keys (fff9a949, fff9b9d5, fff9cc20, fff9d0d4), `band_copy_to_other` fff9df2e, scan (fffa4251,
fffa1efc), and every state-type menu handler. **C**

The bit is cleared **only** in `fff982d6`, the tail of `fff981e3` (`0x393CC &= 0x3F`). **C**

## 4. Power-down / state-block save (`EEsave_state` fff981e3)

### 4.1 What the 128-byte transfer writes (**C**)

| Order | EE range | Source |
|---|---|---|
| 1 | 0x80 | band A current record: VFO slot `0x30198 + 16·g_vfo_band_a`, or `g_mem_rec_a` if `0x39836.4` (the flag is cleared first when PMG mode `0x39835.7` is set) |
| 2 | 0x90 | the same for band B |
| 3 | 0xA0–0xFF | 96 B of `0x397F2` |

After the transfer it calls `fff982d6`, which clears dirty/busy. If a power-fail is pending (`0x39797.3`), it then
calls `pwr_reset_or_standby`.

### 4.2 Triggers

| Caller | Trigger | Gated by dirty? | Status |
|---|---|---|---|
| `isr_power_fail` fff8fd7a | IRQ14 falling edge (vector 78; IRQCR14 = 4, IPR = 15, set by `pwr_fail_irq_enable` fff90618). Supply-sense input; probably the same pin as PIDRC.0, which every power check reads (**I**) | yes: if not dirty → `pwr_reset_or_standby` without saving | C |
| `fff98180` (I2C STOP, main_eeprom) | end of an EE transfer while power-fail is pending | yes | C |
| `pwr_off_sequence` fff90e73 | normal power-off; its callers are listed after this table | **no**: always saves | C |
| `fffb4a0b` | MEMORY CH RESET confirm | no | C |
| `fff99322` / `fff99340` / `fff99353` | full init / soft reset / defaults (magic 0xFF, then 0x55, then 0xAA) | no | C |
| `fff9048d`, `fff90529`, `fff90555` | power-on key combos / SUB handshake | no | C (purpose I) |
| `fffb3dae` (BACKUP menu, at fffb403d), `fffadc4d`, `fffae7da`, `fffaec33` | SD/clone backup and restore (main_backup) | no | C |

Callers of `pwr_off_sequence` fff90e73:

| Caller | Trigger | Status |
|---|---|---|
| `pwrkey_poll` fff92081 | power-key long press | I |
| `timers_tick_apo` fff92a86 | APO timer, setting EE 0xA4 | C |
| fff9216f | SUB link lost: no SCI6 frame (`0x39798.5`) and P33 (RXD6) low for 5 s | C |
| fff9370a | supply-voltage ADC > 0xA9 | I |
| fff8f9ab / fffa4251 | fail-safe: memory search or upward memory scan finds no channel; mode = VFO + dirty, then power-off (open_OE.md) | C |

Crash safety:

- `settings_factory_init` writes magic 0xFF **before** it rebuilds the defaults, so an interrupted init repeats on
  the next boot. **C**
- `settings_soft_reset` writes 0x55 first. **C**
- The last ROM default byte (`fff81f9f`/`fff81fff`/`fff8205f` = 0xAA) restores the valid magic when `fff99353`
  saves the state block. **C**

## 5. Every write path

Accessor placeholders (all `main_eeprom`):

| Placeholder | Address(es) | Writes |
|---|---|---|
| `EEw_vfo` | fff973af | VFO slot |
| `EEw_home` | fff9742e | Home record |
| `EEw_mr_cur` | fff97680 | current MR / PMG record |
| `EEw_mr_buf` | fff97646 | `g_memop_rec` |
| `EEw_mr_edit` | fff97611 | 0x302B8 |
| `EEw_name` | fff97af9 | A2 name |
| `EEw_name_del` | fff97abe | A2 name (delete) |
| `EEw_layout` | fff97b6f / fff97b39 | layout word |
| `EEw_hname` | fff979cc | Home name |
| `EEw_hlayout` | fff97a44 | Home layout word |
| `EEw_pmg` | fff97dbf | PMG block |
| `EEw_dtmf` | fff972a8 | DTMF record |
| `EEw_set` | fff97fed | settings block |
| `EEw_rf` | fff97ef7 | RF / adjustment block |
| `EEw_wx` | fff97f4a | WX names block |
| `EEw_dest` / `EEw_stamp*` | fff97881 / fff978f4 / fff9792d | dest code, stamps |
| `EEw_mr_bulk` | fff97ba9 / fff97cc8 | bulk MR clear |

| Caller | Writes | EE address | Trigger | Status |
|---|---|---|---|---|
| `fff981e3` callers (§4) | A/B resume record + state block | A0:0x0080–0x00FF | power-off, power-fail, resets, boot combos | C |
| `menu_commit_settings` fffb4d84 (23 menu handlers), `mem_band_step` fffa2ed4, `softkey_*` fffb1728/fffb0edf/fffb12f4, `menu_pmg_change` fffb2657, `settings_load_defaults` fff99353 | whole settings block 0x30000 | 0x0280–0x02FF | every menu value change / soft-key edit / band jump in MR | C |
| `menu_commit_channel` fffb4d01, `menu_tx_power_change` fffb1fbc, SQL TYPE fffb34ce, `chan_toggle_name_display` fff9bf09, `home_select` fffa6465, `mem_store_channel` fffa165d (index 0xFFFF), `band_copy_to_other` fff9df2e, defaults fff98c6b | Home record (`EEw_home`) | 0x01A0+16b / 0x01F0+16b | menu edit in Home mode, Home store | C |
| `mem_store_channel` fffa165d, `band_copy_to_other` fff9df2e, fff98c6b | Home name + layout | 0x0480/0x03B0+16b; 0x04D0/0x04E0+2b | Home store / copy | C |
| `vfo_band_step` fffa3176, `mem_to_vfo` fffa3463, `wx_mode_toggle` fffa2c70, fff86b30, fff896f9, fff894f7, fff8e339, fff8e379, defaults fff989be | VFO slot (`EEw_vfo`) | 0x0100/0x0150+16·band | band change, M→V, WX toggle, frequency entry / scan stop (I for the last three) | C (triggers partly I) |
| `menu_commit_channel` fffb4d01, `chan_toggle_name_display` fff9bf09, fff9cc95 (MR dial/edit, I), `fff98757` (clear all) | current MR / PMG record (`EEw_mr_cur`) | 0x0800+16n (PMG inline → 0x5600) | menu edit in MR mode, memory reset | C |
| `mem_store_channel` fffa165d (via `mem_write_from_current` fff9f6c9 and `memlist_paste` fff9f958), `mem_toggle_mgrp` fffa04a0 | `g_memop_rec`, name, layout | 0x0800+16n; A2:16n; 0x4CB0+2n | M/W store, paste, M-GRP toggle | C |
| `mem_delete_channel` fffa01cd | cleared record, 0xFF name, 0xFFFF layout, PMG fix-up | 0x0800+16n; A2:16n; 0x4CB0+2n; 0x5600 | delete (two-press confirm `0x397A4.6`) | C |
| `memw_or_pmg_register` fff9ebd5, `pmg_delete_entry` fff9ef4c, `mem_delete_channel`, `fff98877` (PMG CLEAR / memory reset) | PMG list 0x304A8 (80 B) | 0x5600–0x564F | PMG add / delete / clear | C (add/del names I) |
| `dtmf_store_memory` fffb333d; `fff99006` (defaults) | DTMF record 0x30388/0x30398 | 0x0300+16·slot | DTMF memory entry | C |
| `memlist_paste` fff9f958 (WX mode); `fff990e9` (defaults) | WX names + layout 0x399A0 (180 B) | 0x6800–0x68B3 | WX name edit / defaults | C |
| `adj_store_measurement` fff9c1c8, adjustment item handlers fffa5964/fffa5a17/fffa5ac1/fffa5b5d/fffa5be2/fffa5c82/fffa5f0f (ROM table fff85b60…), `settings_factory_init` fff99322 | RF/adjustment block 0x30328 (96 B) | 0x0400–0x045F | adjustment mode, full init | C (mode name I) |
| `fff99146`, `fff991e3`, `key_check_reset_code` fff94eb5, `dest_code_confirm` fff9e5d4, (backup fffad7af) | dest code `g_dest_code` | 0x047D | boot mismatch, full init, secret code, region select | C |
| `fff991e3`, `key_check_reset_code` fff94eb5 | ROM stamps fff807fc / fff807fd | 0x047E / 0x047F | full init, reset code | C |

Read-only runtime paths (no write): `memlist_load_page` fff99400, `memlist_load_page_used` fff99767,
`memlist_scroll` fff99c23, `dtmf_list_load_page` fff99399, PMS pair reads fff88740/fff888cc (8-byte reads),
`fff97598`/`fff9748b` (PMG link reads). **C**

## 6. main_eeprom-range functions this topic relies on

These are suggested names only; they are not in the TSV.

| Address | Suggested name | Role |
|---|---|---|
| fff981e3 | `ee_save_state_block` | §4 |
| fff982d6 | `ee_save_done` | clears 0x393CC b6/b7; continues a pending power-fail |
| fff98180 | `ee_stop_and_check_pf` | |
| fff9803e | `ee_read_state_block` | |
| fff983f8 | `ee_load_all_settings` | |
| fff9863f | `ee_state_sanity` | |
| fff99146 | `ee_check_state_magic` | |
| fff991c3 | `ee_soft_reset_boot` | |
| fff991e3 | `ee_full_init_boot` | |
| fff9889a | `ee_rom_defaults_to_ram` | ROM fff81f41/fff81fa1/fff82001 by region; ROM fff82060 → 0x30000 |
| fff98757 | `ee_clear_all_memories` | |
| fff989be / fff98c6b | `ee_default_vfo` / `ee_default_home` | |
| fff99006 / fff990e9 / fff99114 / fff98877 | `ee_clear_dtmf` / `ee_clear_wx` / `ee_default_rf` / `ee_clear_pmg` | |

## 7. Open questions

1. Resolved: IRQ14 is PC0, the same pin as PIDRC.0; no LVD register is used (open_OE.md).
2. Resolved: callers fff8f9ab and fffa4251 are fail-safes for a memory search that finds no channel (open_OE.md).
3. The exact meaning of the boot key combos (`fff9048d`: EE 0xE9 b5/b6 with 0x39843.6; `fff90529`: EE 0xFB b6) and
   of `boot_sub_handshake` forcing region 0x30.
4. `fff9216f` heartbeat: what sets `0x39798.5` (ISR fffa6ed5, vector 86) is not confirmed.
5. Write cost: each menu dial step rewrites all 128 B of EE 0x280. No wear levelling was seen.


## Correction (review, 2026-11-14)

`fff90555` is not a handshake with SUB. SUB is on SCI6; `fff90555` talks on **SCI1** (the PC/clone port). It sends `0x20`
and waits 16 ticks; a `'0'` (0x30) reply puts MAIN in PC-command mode (`[0x397CC]` bit 4, loop `pccmd_mode_loop`
`fff902c7`). It is applied in Ghidra as `pccmd_probe_at_boot` (from `annotations/main/main_backup.tsv`). **C** The name `boot_sub_handshake` is
therefore wrong. The other names in this file are as applied, except where `annotations/*/*.tsv` marks a row `#dup-resolved`.
