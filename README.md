# ftm150-firmware

Reverse engineering of the firmware in the **Yaesu FTM-150** mobile transceiver: MAIN V01.03 and SUB V01.02 (the `FTM-150_EXP_Firmware_Update_202504` package).

The radio has two Renesas RX CPUs. MAIN (big-endian) runs the radio: VFO, PLLs, tones, menus, settings. SUB (little-endian) runs the front panel, LCD, SD card, Bluetooth and USB. This repo holds what is known about both, as text:

- a **write-up** for humans ([`docs/writeup/`](docs/writeup/00-overview.md)), with every claim tagged **C** (confirmed
  in code or data) or **I** (inferred) and cited by address (`MAIN fffad8d2`, `SUB ffe6796e`);
- **annotations** ([`annotations/`](annotations/)): names, prototypes, comments and data types for every function in both images (MAIN 1,762 functions, SUB 1,595; about 1,050 globals and peripheral registers), as TSV tables and type specs;
- **Ghidra scripts** ([`ghidra_scripts/`](ghidra_scripts/)) and **tools** ([`tools/`](tools/)) that rebuild named, typed Ghidra projects from the firmware you download from Yaesu, with one command.

No firmware, decoded image or Ghidra project is in this repo. You download the firmware yourself and rebuild locally.

## The two headline findings

**Where the settings live.** Everything is stored in **one external I2C EEPROM** on MAIN, bit-banged on SCL = P7.7 and SDA = PC2, with two 64 KiB spaces selected by control byte `0xA0`/`0xA2` (**C**; probably one 1 Mbit AT24CM01-like part, **I**). Neither CPU stores settings in on-chip or data flash (**C**: no flash-controller access anywhere). Menu handlers write the 128-byte settings block at EE `0x280` through on every change (`menu_commit_settings`, `MAIN fffb4d84`). Only the operating-state block EE `0x80`–`0xFF` is written back later: on power fail, power-off or reset (`ee_write_resume_block`, `MAIN fff981e3`). At boot, magic byte EE `0xFF` decides between a valid state (`0xAA`), a soft reset (`0x55`) and a full init. Details: [04 Settings storage](docs/writeup/04-settings-storage.md).

**How a backup reaches the SD card.** MAIN owns the EEPROM but SUB owns the SD card. For an SD backup, MAIN streams the EEPROM in groups of 4 × 128-byte blocks (`bk_stream_next_group`, `MAIN fffad8d2`) over SCI6 at 500 kbit/s to SUB, as hex-ASCII frames (op 5 create, op 6 append, op 0x11 close). SUB writes them with its own proprietary FAT12/16/32 file system through the on-chip SDHI host. The backup file is a raw EEPROM image with an `AH086$` header (**C**). Details: [07 SD card and backup](docs/writeup/07-sd-and-backup.md). The byte-level backup format is documented in the [ftm150-backup](https://github.com/aaronjbrown/ftm150-backup) repo.

## Map of the firmware

| Chapter | What it covers |
|---|---|
| [00 Overview](docs/writeup/00-overview.md) | The radio, the two CPUs, how they talk, the subsystem map |
| [01 Firmware files](docs/writeup/01-firmware-files.md) | The `.SFL` update format, MAIN's byte-swapped code, the big-endian Ghidra language |
| [02 MAIN platform](docs/writeup/02-main-platform.md) | RXv3 core, clocks, timers, the cooperative scheduler |
| [03 MAIN subsystems](docs/writeup/03-main-subsystems.md) | VFO and band limits, PLLs and RF switching, keys and menus, tones, FVS-2, CTCSS/DCS |
| [04 Settings storage](docs/writeup/04-settings-storage.md) | The EEPROM, write-through and write-back, boot magic |
| [05 MAIN–SUB link](docs/writeup/05-main-sub-link.md) | The SCI6 frame protocol, the PC command set, cable clone |
| [06 SUB platform](docs/writeup/06-sub-platform.md) | RX64M/RX71M-class core, boot chain, LCD, Bluetooth, USB |
| [07 SD card and backup](docs/writeup/07-sd-and-backup.md) | The backup stream, SUB's file system, the SDHI driver |
| [08 Tooling and history](docs/writeup/08-tooling-history.md) | How the RE was done: decoder, Ghidra extension fixes, parallel naming, lessons |

The per-range evidence the write-up cites is in [`docs/notes/`](docs/notes/). What is still unknown is in
[`docs/open-questions.md`](docs/open-questions.md).

## Quick start

You need Python ≥ 3.11 and Ghidra; the pipeline was developed on Linux. Full details and troubleshooting are in [`docs/setup.md`](docs/setup.md). Run the commands from the root of your clone, and keep the clone under your home directory if you use the Flatpak (see setup).

1. **Install Ghidra 12.1.3**, native or Flatpak (`org.ghidra_sre.Ghidra`).
2. **Build and install the RX extension**: clone [rx-proc-ghidra](https://github.com/aaronjbrown/rx-proc-ghidra), run its `tools/build_release.sh --with-jar` to build a `-local` zip that includes the loader jar, and add it in Ghidra with *File → Install Extensions → +*, then restart Ghidra. The rebuild needs the 0.5.0 release and checks for it. (No prebuilt zip is published until upstream states a licence; see [setup §3](docs/setup.md#3-the-rx-extension).)
3. **Install the decoder** (in a virtual environment, see setup):
   ```bash
   python3 -m pip install git+https://github.com/aaronjbrown/yaesu-sfl
   ```
4. **Download the firmware** from Yaesu's FTM-150 product page (*Files/Downloads*, "FTM-150 EXP Firmware Update"; the page is recorded in [`firmware.lock`](firmware.lock)). Unzip it and copy the two `.SFL` files into `work/firmware/`.
5. **Rebuild** (Ghidra closed):
   ```bash
   # Flatpak Ghidra:
   python3 -I tools/rebuild.py --work work --flatpak
   
   # Native Ghidra:
   python3 -I tools/rebuild.py --work work --ghidra "$GHIDRA_INSTALL_DIR"
   ```
   This checks the firmware hashes, decodes both files, analyses both images headless, creates the function list, applies types and names, checks them, and exports a text bundle to `work/bundle/{main,sub}`. It takes a few minutes (about 2 on a desktop). `work/` is git-ignored.
1. **Open** `work/ghidra/ftm150_main.gpr` or `work/ghidra/ftm150_sub.gpr` in Ghidra, or grep `work/bundle/`.

## Contributing

Pull requests that add or correct names, types and findings are welcome. In short:

- Change `annotations/` and/or `docs/`. Put new work in a new topic table (`annotations/main/main_<topic>.tsv`) rather than editing the range tables.
- Tag every name **C** or **I** honestly, and give the evidence (callers, constants, addresses) in the comment. Promoting `I` to `C` needs that evidence.
- Never commit firmware, decoded images, Ghidra projects, bundles or long decompiler output. CI runs the name checker and a privacy scan on every PR.

Read [`docs/contributing.md`](docs/contributing.md) and [`docs/workflow.md`](docs/workflow.md) before your first PR.
If you use AI agents for naming work, see [`AGENTS.md`](AGENTS.md) and [`agents/`](agents/).

## Related repos

| Repo                                                            | What it is                                                                                        |
| --------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| [yaesu-sfl](https://github.com/aaronjbrown/yaesu-sfl)           | Decoder for Yaesu `.SFL` firmware update files (`yaesu-sfl decode`, `yaesu-sfl info`)             |
| [rx-proc-ghidra](https://github.com/aaronjbrown/rx-proc-ghidra) | Fork of the Ghidra RX processor module tracking upstream (RXv3, big-endian images loaded as stored), with semantic fixes, a raw-binary loader and a platform-setup analyzer |
| [ftm150-backup](https://github.com/aaronjbrown/ftm150-backup)   | The FTM-150 SD backup file format and a Python tool to read and edit it                           |

## Legal

- **No firmware is distributed here.** The repo contains no firmware bytes, decoded images, Ghidra projects or decompiler exports. Readers download the firmware from Yaesu themselves, under Yaesu's terms. The tools refuse any file whose SHA-256 differs from [`firmware.lock`](firmware.lock).
- This is independent **interoperability research** (understanding the radio's settings storage and backup files so that third-party tools can read them). It is not affiliated with or endorsed by Yaesu. "Yaesu" and "FTM-150" are trademarks of their owners. Renesas register names are taken from the public datasheets.
- Short code snippets (at most 15 lines) appear in the write-up to illustrate a point.
- **Licences:** code (`tools/`, `ghidra_scripts/`, `tests/`) is MIT, see [`LICENSE`](LICENSE). Documentation and annotations (`docs/`, `annotations/`) are CC BY 4.0, see [`LICENSE-docs`](LICENSE-docs).
