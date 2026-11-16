# 1. The firmware files and how to load them

Yaesu ships the firmware as two `.SFL` files in its update package:

| File                         | Version                  | CPU  | Byte order    |
| ---------------------------- | ------------------------ | ---- | ------------- |
| `FTM-150_MAIN_EXP_V0103.SFL` | V01.03, dated 2025-03-13 | MAIN | big-endian    |
| `FTM-150_SUB_V0102.SFL`      | V01.02                   | SUB  | little-endian |

No firmware is distributed in this repo. Download the package from Yaesu; [`../setup.md`](../setup.md) explains how, and `firmware.lock` holds the expected SHA-256 of each file.

## 1.1 The `.SFL` container

The full format, and the decoder, are in the **`yaesu-sfl`** repo (its `FORMAT.md`). In short:

| Offset | Contents |
|---|---|
| `0x000`–`0x23F` | Plain-text header: banner, product name, version, date, then a type tag, the total size and a checksum (`MA1 … 1499832 CC1A069D` for MAIN) |
| `0x240`–end | Encrypted **Motorola S-record text**: S3 records with 32-bit addresses, CRLF line ends, and no S0/S5/S7/S9 records |

- The encryption is a **43-byte repeating additive key**: `plain = cipher − key[i mod 43] (mod 256)`. The same key decrypts both files. **C** The key, in hex (a permutation of 1..43):

  ```
  24111d1c1305101f19210f0a2a180b0704142301260903080d1e060e2902151a271b2822120c252017162b
  ```
- The key does not have to be known in advance. Each key column must decode into the small S-record alphabet, and that leaves only one possible shift per column, so the decoder recovers the key from the file itself. **C**
- The header checksum algorithm is unknown and is not verified. **C** (that it is unverified)
- The first S-record line carries a model prefix: `AH086MAIN\x01\x03` followed by spaces for MAIN and `AH086MSUB\x01\x02` for SUB. The two bytes after the name are the version. **C**
- There is no termination record, so a truncated download would decode into a short image without an error. The decoder therefore refuses a file whose size does not match the header. **C**

## 1.2 Why MAIN must be un-swapped

MAIN runs the RX core in **big-endian** mode. In that mode data is big-endian, but the CPU fetches instructions as **little-endian 32-bit words**. In flash, MAIN's code is therefore byte-reversed within each 32-bit word, while its strings, tables and vector tables are plain big-endian. **C**

The decoder writes two images for MAIN:

| Output | Use |
|---|---|
| `FTM-150_MAIN_EXP_V0103.SFL.FFF80000.flash.bin` | the exact flash contents. Read **data** values from this file, big-endian. |
| `FTM-150_MAIN_EXP_V0103.SFL.FFF80000.ghidra.bin` | code words un-swapped into fetch order; everything else unchanged. **Import this one into Ghidra.** |

To build the Ghidra image, the decoder classifies every 32-bit word as code or data. It uses the vector tables, runs of big-endian pointers, a byte-pair model of RX code, readable text, and Viterbi smoothing of the section boundaries. For V01.03, every instruction Ghidra finds lies inside a code block, and no flash reference lands in the middle of an instruction. **C** For any other build, repeat that check after the first analysis.

SUB is little-endian, so its `FTM-150_SUB_V0102.SFL.FFE00000.flash.bin` is imported as is. **C**

## 1.3 The Ghidra language

Stock Ghidra has no RX processor. This work uses the community module `rx-proc-ghidra` (Tim--- fork) with fixes described in [chapter 8](08-tooling-history.md). That branch adds a language **`rx62t:BE:32:default`**: big-endian data with little-endian instruction tokens, which is exactly how a big-endian RX fetches code. Under it, MAIN's constant tables, vector tables and mixed-width RAM accesses all read correctly without any per-datum endian overrides. **C**

| Image              | Language              | Base         | Seed script                                       |
| ------------------ | --------------------- | ------------ | ------------------------------------------------- |
| MAIN `…ghidra.bin` | `rx62t:BE:32:default` | `0xFFF80000` | `FTM150SeedEntries.java`                          |
| SUB `…flash.bin`   | `rx62t:LE:32:default` | `0xFFE00000` | `FTM150SubSeed.java`, then `FTM150SubFixups.java` |

The seed script for MAIN refuses a little-endian language and refuses an image whose vector tables look word-swapped. Both mistakes otherwise produce a project that looks plausible and is wrong. **C** The whole pipeline is one command, `tools/rebuild.py`; see [`../setup.md`](../setup.md) and [`../workflow.md`](../workflow.md).

## 1.4 MAIN memory map

| Range | Ghidra block | Contents |
|---|---|---|
| `FFF80000`–`FFF800FF` | `reset` | reset stub: sets USP/ISP, `EXTB = FFFF9F78`, `INTB = FFF86318`, calls `startup_init_sections` (MAIN fffba41e) and `main` (MAIN fff8fda9) |
| `FFF80100`–`FFF86317` | `const_BE` | big-endian strings, menu text, tables, four code-pointer tables; the linker section table is at `FFF858C8` |
| `FFF86318`–`FFF86717` | `intvect` | interrupt vector table (INTB), 256 × 4 bytes |
| `FFF86718`–`FFFF9F77` | `code` | code up to about `FFFBA647`, then `FF` padding |
| `FFFF9F78`–`FFFF9FFB` | `extvect` | exception vector table (EXTB), then the reset pointer and an image checksum word |
| `00000000`–`0007FFFF` | `RAM` | stacks at `0x1410`/`0x4410`; application globals at `0x30000`–`0x3FFFF` |
| `00080000`–`000FFFFF` | `PERIPH` | peripheral I/O registers, used at `0x80000`–`0x8CFFF` and `0xC1000` |

The update does not contain `FFFFA000`–`FFFFFFFF` (bootloader and fixed vectors). **C** The `RAM` and `PERIPH` blocks are added by the seed script so that references to globals and I/O registers become cross-references.

SUB's vector tables are at `INTB = FFE3D96C` and `EXTB = FFFD7F78`; its map is in [chapter 6](06-sub-platform.md).

## 1.5 Practical tips for reading the images

- MAIN text on the LCD is sometimes stored as ASCII − 0x1D. For example `203/(7('` is `OMPLETED`. To search for such a string, subtract 0x1D from each character first. **C**
- Menu strings such as `BACKUP` are drawn by index from fixed-width tables, so they usually have no cross-references. Search for file names and magic values (`AH086$`, `$Index`) instead; the code does reference those. **C**
- MAIN RAM `0x3017C`–`0x30187` holds the compiler's working "virtual registers". `_DAT_0003017e` and similar in a decompile are temporaries, not globals. **C** (see [chapter 2](02-main-platform.md))

Evidence: [../notes/main_core.md](../notes/main_core.md), [../notes/rx-extension/regression.md](../notes/rx-extension/regression.md) ·
Open questions: [../open-questions.md](../open-questions.md)
