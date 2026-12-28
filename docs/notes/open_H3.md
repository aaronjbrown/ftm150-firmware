# Names still tagged I, work list H3 (question 19), 2026-12-27

*Scope: the effective `I` rows of `annotations/main` and `annotations/sub`, without the `gG*` tables of the same round. Sources: `work/bundle/{main,sub}` (disassembly first, now with the 47 MAIN and 272 SUB functions that no call reaches), and the public Renesas hardware manuals and `iodefine.h` headers listed in §1. Counts are from a script that merges all tables by address.*

## Counts

| Program | `I` at start | Now C | Renamed (included in C) | Still `I` |
|---|---|---|---|---|
| MAIN | 23 | 3 | 0 | 20 |
| SUB | 16 | 15 | 1 | 1 |
| **Total** | **39** | **18** | **1** | **21** |

Question 19 says 43. The other four were GUI labels in MAIN (three scratch cells and `g_band_lut_byte_ofs`), which were settled before this job. `g_menu_edit_mode` appears only in an inactive `#dup-resolved` line of `main_rF.tsv` and is not counted.

## 1. Which RX group each CPU is

**Verdict:** the register maps are those of the RX65N/RX651 Group (MAIN) and of the RX64M or RX71M Group (SUB), **C**. The exact part numbers stay **I**.

| Document | Used for |
|---|---|
| RX65N Group, RX651 Group User's Manual: Hardware, R01UH0590EJ0240 Rev.2.40, <https://www.renesas.com/en/document/mah/rx65n-group-rx651-group-users-manual-hardware> | MAIN |
| RX64M Group User's Manual: Hardware, R01UH0377EJ0120 Rev.1.20, <https://www.renesas.com/en/document/mah/rx64m-group-users-manual-hardware> | SUB |
| RX71M Group User's Manual: Hardware, Rev.1.20, <https://www.renesas.com/en/document/mah/rx71m-group-users-manual-hardware> | SUB, second candidate |
| RX72N Group User's Manual: Hardware, <https://www.renesas.com/en/document/mah/rx72n-group-users-manual-hardware> | comparison only |
| `iodefine.h` for `rx64m`, `rx71m` and `rx65n` in <https://github.com/renesas/rx-driver-package> (`r_bsp`, `register_access/ccrx`) | cross-check of the names |

The register list (List of I/O Registers) of each manual was compared by script with the address and access width of the instructions in the bundle, without the ICU block at 0x87000, which the manuals list as ranges.

- **SUB is not an RX65N.** `adc_init` writes the unit 0 sampling registers at 0x89060 and 0x89073–0x89079 (ffe6e2b0–ffe6e2ef) and the unit 1 register at 0x89161 (ffe6e399). That is the RX64M/RX71M layout; on RX65N they are at 0x890E0 and up. It accesses ADCMPCR (0x89090, 0x89190) as a byte, which is 8 bits wide on RX64M/RX71M and 16 on RX65N. The block at 0xD0040 is accessed as 16-bit SMR, SCR, FSR and LSR, the SCIFA10 unit of RX64M/RX71M; on RX65N the same addresses are SCI10 with 8-bit registers.
- **MAIN is not an RX64M or RX71M.** `adc_init` writes the sampling registers at 0x890E1–0x890E7, 0x891E0 and 0x891E3 (fff9633c–fff96384), and ADSAMPR and ADSAM (0x89163, 0x8916E) do not exist on RX64M/RX71M.
- **Name check of the C rows.** Outside the ICU block, all 185 MAIN names and all 332 SUB names in the tables agree with the manual of their group in address, name and width. This includes `S12AD_ADSSTR1` to `ADSSTR7`, which `open_QSV.md` left open.
- **Still open:** RX64M or RX71M. Every register SUB uses has the same name, address and width in both. RX65N against RX72N also cannot be decided by this comparison; that conclusion rests on `open_OE.md`.

## 2. Registers settled

Page numbers are those printed in the manual.

| Address | Name | Manual | Access |
|---|---|---|---|
| MAIN 80000 | `SYSTEM_MDMONR` | RX65N 3.2.1, p. 181 | word read at fff8fdba; waits for bit0, the MD pin level, to be 1 |
| MAIN 89163 | `S12AD1_ADSAMPR` | RX65N 53.2.41, p. 2452 | bytes 3 and 2: write enable, write disable |
| MAIN 8916E | `S12AD1_ADSAM` | RX65N 53.2.40, p. 2451 | word 0x20: SAM = 1, which the manual requires for unit 1 |
| SUB 8907A, 8917A | `S12AD_ADDISCR`, `S12AD1_ADDISCR` | RX64M 57.2.17, p. 2661 | byte 0 |
| SUB 89090, 89190 | `S12AD_ADCMPCR`, `S12AD1_ADCMPCR` | RX64M 57.2.19, p. 2663 | byte; bit7 is the compare interrupt enable |
| SUB 89094 | `S12AD_ADCMPANSR0` | RX64M 57.2.20, p. 2664 | word 0 |
| SUB 89196 | `S12AD1_ADCMPANSR1` | RX64M 57.2.21, p. 2664 | word 0 |
| SUB 89098 | `S12AD_ADCMPLR0` | RX64M 57.2.23, p. 2666 | word 0 |
| SUB 8919A | `S12AD1_ADCMPLR1` | RX64M 57.2.24, p. 2667 | word 0 |
| SUB 8909C, 8919E | `S12AD_ADCMPDR0`, `S12AD1_ADCMPDR1` | RX64M 57.2.26, p. 2669 | word 0 |
| SUB 89161 | `S12AD1_ADSSTRL` | RX64M 57.2.14, p. 2658 | byte 0xB0; covers AN108–AN120, not AN116–AN120 as the old comment said |
| SUB D0054 | `SCIFA10_SEMR` | RX64M 41.2.15, p. 2140 | byte 0 |

## 3. Functions and RAM settled

| Address | Name | Evidence |
|---|---|---|
| SUB ffe70cf1 | `isr_usb0_resume` → `isr_usb0_usbr` | Vector 90 is USB0 USBR0 (RX64M p. 454). Table 38.14 (p. 1809) gives it four sources: VBUS, resume, overcurrent and bus change. The handler acts on VBUS (ffe70d01, ffe70d16) and on BRDY, never on resume, so "resume" was misleading. |
| SUB ffe441ec | `fs_dev_lock_delete` | Two of the uncalled functions call it. ffe53966 is the teardown of the file system: it runs this stub for each volume (ffe539f7), then six more stubs. Each of the six lies directly behind the create stub of one lock that `fs_init` makes. ffe53c77 detaches one volume and runs the stub first (ffe53cb0). |
| SUB 5A238 | `g_errno` | The uncalled stdio open code uses it as errno: 0x16 (EINVAL) for a bad mode string (ffe8d40d), 9 (EBADF) for closing a stream that is not open (ffe8d22c), and a save and restore around the close after a failed open (ffe8d461, ffe8d469). That 0x58 in `rt_wctomb` is EILSEQ stays **I**. |

The teardown gives the names of six more stubs. `sub_gG1.tsv` names them the same way (`fs_lock_delete` and so on):

| Delete stub | errno | Create stub |
|---|---|---|
| ffe44344 | -0x30 | `fs_lock_create` ffe4433b |
| ffe4419a | -0x32 | `fs_cache_lock_create` ffe44191 |
| ffe441c2 | -0x31 | `fs_fat_lock_create` ffe441b9 |
| ffe44218 | -0x33 | `fs_filetab_lock_create` ffe4420d |
| ffe44242 | -0x34 | `fs_dirtab_lock_create` ffe44237 |
| ffe44290 | -0x41 | `fs_journal_lock_create` ffe44287 |

## 4. Rows that stay I

None of the 47 new MAIN functions refers to, or calls, any of the MAIN items below (checked by reference in `disasm.asm`).

| Rows | Reason |
|---|---|
| `data_busy_set_a_tx`, `_set_b_tx`, `_set_a`, `_set_b`, `_clear_a`, `_clear_b` | The code shows how PE3 is driven, not what it is wired to. Needs a schematic or a measurement at the DATA jack. |
| `fan_on`, `fan_off`, `g_fan_hold` | The load behind PORTA.3 is not shown by code. Same need. |
| `dial_evt_393fd_handler` | No direct setter of 0x393FD.7 and no writer of 0x39743. |
| `bt_evt6_set_vox_latch` | Event 0x40 has no sender in SUB V01.02. |
| `g_bk_req_aux1` to `aux4`, `g_bk_req_flags` | Only cleared; no reader and no setter. |
| `g_menu_fvs_aux0`, `g_menu_fvs_aux1` | Only zeroed at fffb8ba2 and fffb8ba7. |
| `g_scope_aux_tmr_a`, `g_scope_aux_tmr_b` | Counted down in `timers_countdown_20hz`, never loaded or tested. |
| SUB 80000 `SYSTEM_MDMONR` | The manual confirms the name of the address, but SUB never reads it. The only reference is the initial stack pointer (ffe00000). The row could be dropped. |

## Proposed edits elsewhere

- `annotations/sub/sub_rS2.tsv`, row ffe710b8 (C, so not edited here), old: `isr_usb0_resume (ffe70d16)`, new: `isr_usb0_usbr (ffe70d16)`.
- `docs/notes/sub_core.md`, old: `| 90 | USB0 USBR0 | isr_usb0_resume (S2) |`, new: `| 90 | USB0 USBR0 | isr_usb0_usbr (S2) |`.
- `docs/notes/sub_rS2.md` line 21, old: `isr_usb0_resume`, new: `isr_usb0_usbr`.
- `docs/notes/main_core.md` line 45, old: `(a SYSTEM mode register, probably MDMONR; left unnamed)`, new: `(SYSTEM.MDMONR, the MD pin level; see open_H3.md)`.
- `docs/writeup/06-sub-platform.md` §6.1, SCIFA row, old tag: `**I**`, new: `**C**`. In the row `SDHI, USB0, TPU, MTU3a, dual S12AD, an external bus`, drop `dual S12AD`. New row: `S12AD sampling registers at 0x89060, 0x89073–0x89079 and 0x89161, and byte-wide ADCMPCR | the RX64M/RX71M register layout; RX65N has them elsewhere or wider | **C**`. The conclusion can read: `the RX64M/RX71M register map (**C**); which of the two is not known`.
- `docs/writeup/02-main-platform.md` §2.1, the register-address row: ADSAM, ADSAMPR and the sampling registers at 0x890E1 and up rule out RX64M/RX71M; all named registers outside the ICU agree with the RX65N/RX651 manual (**C**).
- `docs/open-questions.md` §19: 21 rows are left from this list, 20 in MAIN and 1 in SUB (`SYSTEM_MDMONR`). The `gG*` tables may add more. Drop the hardware manual from "Approach"; what remains needs the board (question 20) or another firmware version.
- `annotations/sub/functions.tsv` holds the old name `isr_usb0_resume`. It is generated and follows at the next rebuild.
