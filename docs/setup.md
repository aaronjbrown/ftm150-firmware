# Setting up and rebuilding the Ghidra projects

This guide takes you from a fresh clone to the two named, typed Ghidra projects (MAIN and SUB) that the annotations describe. The rebuild runs headless and takes a few minutes (about 2 minutes for both images on a desktop). After that, the inner loop (edit a table, re-apply, check) takes a few minutes too.

The commands are written to run from the root of your clone, but they work just as well with absolute paths instead of a `cd` (e.g. `python3 -I ~/ftm150-firmware/tools/rebuild.py --work ~/ftm150-work …`). Example paths use `~/ftm150-work` and similar; pick your own.

## 1. What you need

| Component    | Version                       | Where from                                                                     |
| ------------ | ----------------------------- | ------------------------------------------------------------------------------ |
| Python       | ≥ 3.11 (stdlib `tomllib`)     | your distribution                                                              |
| Ghidra       | **12.1.3**, native or Flatpak | [ghidra-sre.org](https://ghidra-sre.org/) or Flathub (`org.ghidra_sre.Ghidra`) |
| RX extension | 0.5.0, built locally (§3)     | [rx-proc-ghidra](https://github.com/aaronjbrown/rx-proc-ghidra)                |
| SFL decoder  | `yaesu-sfl`                   | [yaesu-sfl](https://github.com/aaronjbrown/yaesu-sfl)                          |
| Firmware     | MAIN V01.03, SUB V01.02 (EXP) | Yaesu, see §4                                                                  |

Other Ghidra versions may work but are not tested; the extension is built and tested for 12.1.3.

## 2. Ghidra

**Native.** Unpack the Ghidra 12.1.3 release and set `GHIDRA_INSTALL_DIR` to its directory, for example in your shell profile:

```bash
export GHIDRA_INSTALL_DIR=~/ghidra_12.1.3_PUBLIC
```

`rebuild.py` then runs `$GHIDRA_INSTALL_DIR/support/analyzeHeadless`.

**Flatpak.**

```bash
flatpak install flathub org.ghidra_sre.Ghidra
```

`rebuild.py --flatpak` runs headless Ghidra as

```bash
flatpak run --env=JAVA_TOOL_OPTIONS=-XX:-UsePerfData \
  --command=/app/lib/ghidra/support/analyzeHeadless org.ghidra_sre.Ghidra …
```

The Flatpak sandbox imposes path rules on everything passed to Ghidra (§9). In short: keep the clone and the work dir under your home directory, with no `.`-prefixed directory anywhere in the path.

## 3. The RX extension

The rebuild needs the RX processor module from the `rx-proc-ghidra` fork. Since 0.5.0 it tracks upstream (redballoonsecurity/rx-proc-ghidra) and uses its language IDs: `RX:LE:32:RXv2` for SUB and `RX:BE:32:RXv3` for MAIN (big-endian data; instructions are always little-endian on RX, so these languages fetch each instruction word byte-reversed from the image, as the CPU does). It fixes semantic bugs that changed the decompiler output of hundreds of functions (truncated register compares, `SCcnd.L`, a phantom fifth argument). The numbers are in
[`docs/notes/rx-extension/`](notes/rx-extension/) and [08 Tooling and history](writeup/08-tooling-history.md).

The fork also has a Java loader, **RX Raw Binary**, which imports a raw image at its base address and adds the `RAM` and `PERIPH` blocks, and it holds the byte-reversed fetch for the `RX:BE` languages (see [01 Firmware files](writeup/01-firmware-files.md#12-mains-byte-swapped-code)). The rebuild imports both images with it, so it needs the loader jar (`lib/RX62T.jar`).

No prebuilt zip is published: the upstream project states no licence, so the fork shares source only. You build a zip yourself, which takes a few seconds. With `--with-jar` it includes the loader jar, so you can install everything from the GUI. That `-local` zip is for your own machine only: it contains the jar, so do not share or publish it.

1. Clone the fork and build the zip (it uses your Ghidra's `support/sleigh` and jars, native if `GHIDRA_INSTALL_DIR` is set, otherwise the Flatpak):
   ```bash
   git clone https://github.com/aaronjbrown/rx-proc-ghidra ~/rx-proc-ghidra
   ~/rx-proc-ghidra/tools/build_release.sh --with-jar
   ```
   The zip is written to `~/rx-proc-ghidra/dist/ghidra_12.1.3_PUBLIC_<date>_RX62T-local.zip`.
2. Start Ghidra. If an RX62T extension is already listed in *File → Install Extensions*, uninstall it there, restart Ghidra, and open the dialog again.
3. In *File → Install Extensions*, click **+**, and pick the `-local` zip.
4. Restart Ghidra.
5. Check: choose *File → Import File…* on any file. *Format* must offer **RX Raw Binary**, and *Language* → search `RX:` must show `RX:BE:32:RXv2`, `RX:BE:32:RXv3`, `RX:LE:32:RXv2` and `RX:LE:32:RXv3` once each, and no `rx62t:` language. Cancel the import.

**Updating from a checkout.** If you edit the fork, install its current state into an installed extension with Ghidra closed (it backs up the previous files to `~/ghidra_extension_backups` and puts them back if the build fails):
```bash
~/rx-proc-ghidra/tools/install_extension.sh --flatpak                              # Flatpak Ghidra
GHIDRA_INSTALL_DIR=<ghidra install> ~/rx-proc-ghidra/tools/install_extension.sh    # native Ghidra
```

Headless Ghidra uses the same user settings directory as the GUI, so the extension installed this way is also used by `rebuild.py`, for both native and Flatpak Ghidra.

**Use the 0.5.0 release (2026-12-20).** The jar also has an *RX Platform Setup* analyzer, on by default, which the rebuild uses. It lays the reset entry, INTB as `pointer[256]` and EXTB as `pointer[31]` (the size the RXv2 and RXv3 manuals give), finds those tables across the blocks the seed script splits the image into, labels their slots `int_vect_NNN` and `exc_vect_NN`, marks other runs of pointers one `pointer` per slot, and makes functions at the code targets of pointer tables in the non-executable blocks. `rebuild.py` checks for the release before it imports, by its marker files and its language IDs (§9). Version 0.3.0 laid those runs as arrays instead, and an annotation that types the first entry of such a run then cleared the rest: a test rebuild lost 52 MAIN and 13 SUB references. With 0.4.0 a clean rebuild keeps every reference ([`notes/equivalence.md`](notes/equivalence.md#rebuild-with-extension-040)), and 0.5.0 gives the same functions, names and types ([`notes/equivalence.md`](notes/equivalence.md#rebuild-with-extension-050)). Projects made with 0.4.0 or older use the `rx62t:` languages, which 0.5.0 cannot open: rebuild them.

## 4. The firmware

The firmware is not in this repo. Download it from Yaesu:

1. Go to Yaesu's site (`download_page` in [`firmware.lock`](../firmware.lock) records only the home page), then the FTM-150 product page, then **Files/Downloads**.
2. Download the **FTM-150 EXP firmware update** (`FTM-150_EXP_Firmware_Update_202504.zip`). Read Yaesu's notes; the files are for personal use.
3. Unzip it. It contains `FTM-150_MAIN_EXP_V0103.SFL` and `FTM-150_SUB_V0102.SFL`.
4. Copy the two `.SFL` files into `<work>/firmware/`, e.g. `work/firmware/` in your clone, or point `rebuild.py` at the unzipped folder with `--firmware DIR`.

Only these exact files are supported. `rebuild.py` refuses anything else before running Ghidra, and prints the expected and actual hash. You can check by hand:

```bash
sha256sum work/firmware/*.SFL
```

| File | SHA-256 |
|---|---|
| `FTM-150_MAIN_EXP_V0103.SFL` | `f49ebcb002e3922cabd71e39bba5a85c34288176e2d53f436cc44d19bc98f0d7` |
| `FTM-150_SUB_V0102.SFL` | `2c524ffc82ccd83dbbbd536ec49d331dc455af66f664789318783033f1aff1ae` |

Other regional variants or versions would need their own annotations; the addresses in this repo apply only to these two images.

## 5. The decoder

`rebuild.py` imports the `yaesu_sfl` package, so install it into the Python that runs `rebuild.py`. A virtual environment is the simplest way, since the docs always run Python as `python3 -I`, which ignores `pip install --user` packages:

```bash
python3 -m venv ~/ftm150-venv
source ~/ftm150-venv/bin/activate
python3 -m pip install git+https://github.com/aaronjbrown/yaesu-sfl
```

Activate the venv in every shell you use for the rebuild. If the package is missing, `rebuild.py` stops at the `decode` step and prints `pip install git+https://github.com/aaronjbrown/yaesu-sfl`.

The decoder also works on its own:

```bash
yaesu-sfl info work/firmware/FTM-150_MAIN_EXP_V0103.SFL            # header, key, byte order, blocks
yaesu-sfl decode work/firmware/FTM-150_MAIN_EXP_V0103.SFL -o work/images
```

For MAIN it writes `…FFF80000.flash.bin` (the exact flash, code byte-swapped per 32-bit word) and `…FFF80000.ghidra.bin` (code words un-swapped into fetch order). For SUB it writes `…FFE00000.flash.bin`. The rebuild imports both `flash.bin` files with the extension's *RX Raw Binary* loader (§3), which loads them as stored: MAIN's `RX:BE` language fetches each instruction word byte-reversed, as the CPU does. `…ghidra.bin` is not used: it was for the old `rx62t:BE:32:default` language, which read code in fetch order, and under `RX:BE` its code decodes as garbage. See [01 Firmware files](writeup/01-firmware-files.md) for why MAIN's code is stored swapped.

For contributing, and for the checks in §8, install the test tools into the same venv now:

```bash
python3 -m pip install pytest ruff
```

Decoding into `<work>/images/` beforehand with the commands above is fine: `rebuild.py` re-verifies the image hashes against `firmware.lock` and skips the `decode` step for an image that is already there and matches.

## 6. The rebuild

Close Ghidra (or at least make sure it has no project open under the work dir), then:

```bash
python3 -I tools/rebuild.py --work work --flatpak                       # Flatpak
python3 -I tools/rebuild.py --work work --ghidra "$GHIDRA_INSTALL_DIR"  # native
```

`--ghidra` falls back to `$GHIDRA_INSTALL_DIR` when it is not given. Add `--dry-run` to print the Ghidra command lines without running anything.

`--work` may be any directory, including an absolute path outside the clone, e.g. `--work ~/ftm150-work`. The examples use `work`, which is `work/` in your clone.

The full command line:

```text
rebuild.py --work DIR [--firmware DIR] (--flatpak | --ghidra GHIDRA_INSTALL_DIR)
           [--programs main,sub] [--steps STEP,…] [--force] [--dry-run]
rebuild.py --apply-to PROJECT_DIR PROJECT_NAME --program {main,sub}
           (--flatpak | --ghidra DIR) [--work DIR] [--steps …] [--dry-run]
rebuild.py --compare REF_DIR --work DIR
```

The steps run in this order (the default is all of them):

| Step | What it does |
|---|---|
| `verify` | Checks the SHA-256 of each `.SFL` against `firmware.lock` |
| `decode` | Decodes each `.SFL` into `<work>/images/` with `yaesu_sfl` |
| `import` | Pass 1: imports the image (loader, language and base address from `firmware.lock`: *RX Raw Binary*, which also adds the `RAM` and `PERIPH` blocks), runs the seed script (`FTM150SeedEntries.java` for MAIN, `FTM150SubSeed.java` for SUB), auto-analysis, then `RxFixSignatures.java` (from the extension) |
| `analyse2` | Pass 2: `RxOrphanFunctions.java` and `RxFixSignatures.java` (from the extension) |
| `functions` | Fixups (`FTM150SubFixups.java` for SUB), then `FTM150ApplyFunctions.java annotations/<prog>/functions.tsv`: creates missing function entries and re-bounds bodies so they match the reference projects |
| `types` | One `FTM150ApplyTypes.java <spec>` per type spec, in `annotations/apply-order.toml` order |
| `names` | One `FTM150ApplyNames.java <tsv…>` with every names table, in `apply-order.toml` order, then `FTM150SetVolatile.java` on the interrupt-driven wait variables in `firmware.lock` |
| `check` | `FTM150CheckTypes.java` (read-only): every typed row against the project |
| `export` | `FTM150ExportBundle.java <work>/bundle/<prog>`: the grep-friendly text bundle; then `FTM150ExportState.java <work>/state/<prog>_state.tsv`: the project state that `--compare` reads |

`--steps` runs a subset, e.g. `--steps names,check,export` after editing a TSV, or `--steps types,names,check` after editing a type spec. `--programs sub` restricts the run to one image.

Re-running on an existing work dir without `--force` is refused, so a project you have worked on is never re-imported by accident. `--force` replaces only projects that `rebuild.py` created itself. With `--steps` limited to the apply steps (`functions`, `types`, `names`, `check`, `export`), the existing projects are updated in place.

`--apply-to` applies the annotations to an existing project of your own (for example one you built by hand in the GUI) without importing or analysing; it accepts only `functions types names check export` (default: all but `export`). It refuses if a Ghidra process is running or a `.lock` file exists in the project dir. Its `--work DIR` holds only the logs and the export output; it defaults to `~/ftm150-apply`, so the logs go to `~/ftm150-apply/logs/<prog>-<step>.log`.

### The work dir

| Path | Contents |
|---|---|
| `<work>/firmware/` | the two `.SFL` files (default for `--firmware`) |
| `<work>/images/` | decoded images, plus `NAME.blocks.json` per file (header, key, block map; written by the decoder) |
| `<work>/ghidra/` | the projects `ftm150_main` and `ftm150_sub` (`.gpr` + `.rep/`) |
| `<work>/bundle/{main,sub}/` | `functions.tsv`, `decomp.c`, `disasm.asm`, `strings.tsv`, `globals.tsv` |
| `<work>/state/<prog>_state.tsv` | the project state written by the `export` step (`FTM150ExportState.java`) |
| `<work>/logs/<prog>-<step>.log` | one Ghidra log per program and step |
| `<work>/rebuild-created.txt` | the projects `rebuild.py` created in this work dir; `--force` replaces only those |

Everything under `work/` is git-ignored. None of it may be committed or published: it is derived from Yaesu's firmware.

### How long it takes

A few minutes: about 2 minutes for both images on a desktop (MAIN about 35 s, SUB about 40 s of Ghidra, plus decoding), most of it auto-analysis in the `import` step. The apply steps alone take less. If a step fails, read its log in `<work>/logs/`; Ghidra script output appears there as `INFO  <Script>.java> …`.

## 7. Opening the projects in the GUI

*File → Open Project…* → `work/ghidra/ftm150_main.gpr` (MAIN) or `ftm150_sub.gpr` (SUB), then double-click the program. Functions carry plate comments starting with `[C]` or `[I]` and a tag naming the table they came from.

Close the project before running `rebuild.py` again: a Ghidra project has one writer at a time. Names you type in the GUI survive a re-apply (§ "IMPORTED vs USER_DEFINED" in [`workflow.md`](workflow.md)), but they stay local until you harvest them into a table.

Without Ghidra you can still search the bundle:

```bash
grep -n '^//@@ FUNC fffad8d2' work/bundle/main/decomp.c
```

### Import by hand, without annotations

For a firmware version this repo does not cover (`rebuild.py` refuses it by hash, and the annotations would not apply), you can set up a project in the GUI alone. Names and types are not applied.

1. *File → Import File…* the decoder's `flash.bin`, with *Format* **RX Raw Binary**, the language (`RX:BE:32:RXv3` for MAIN, `RX:LE:32:RXv2` for SUB) and the base address (`FFF80000` for MAIN, `FFE00000` for SUB). When Ghidra offers to analyse the program, decline.
2. In the Script Manager, add this repo's `ghidra_scripts/` (*Manage Script Directories*) and run the seed script: `FTM150SeedEntries` for MAIN, `FTM150SubSeed` for SUB.
3. Run *Analysis → Auto Analyze* and wait for it to finish.
4. Run `RxFixSignatures`, then `RxOrphanFunctions`, then `RxFixSignatures` again (all from the extension). If the first `RxFixSignatures` ran before *Decompiler Parameter ID* had finished, run `RxUnlockSignatures`, *Analysis → One Shot → Decompiler Parameter ID*, and `RxFixSignatures` again.
5. For SUB, run `FTM150SubFixups`.

Step 2 must come before the first Auto Analyze: the analyzer makes functions at the code targets of pointer tables only once the seed has split the image into code and data blocks. If analysis already ran, run the seed script and then *Analysis → One Shot → RX Platform Setup*.

There is no GUI version of the full rebuild. Decoding the `.SFL` files and building the extension zip need a terminal anyway. The annotations take about 20 ordered script runs per program, each with arguments, and a mistake in the order fails quietly, while `rebuild.py` does them in about 2 minutes and checks the result. And every equivalence result in [`notes/equivalence.md`](notes/equivalence.md) is for the scripted pipeline, which a hand-run one could not match by construction.

## 8. Checking your setup

```bash
python3 -I -m pytest tests -q
python3 -I tools/names_check.py
python3 -I tools/privacy_scan.py
```

All three need no firmware and are what CI runs. Run them in the venv from §5, which has pytest. On success, pytest reports every test passed, `names_check.py` prints its summary (`… files, … named rows, 0 errors, 0 warnings`) and exits 0, and `privacy_scan.py` prints nothing and exits 0.

## 9. Troubleshooting

**Flatpak: "file not found" for a path under `/tmp`.** The Flatpak cannot see `/tmp`. Everything passed to Ghidra (work dir, firmware, scripts, bundle output) must be under `$HOME`.

**Flatpak: the project does not open or is not created.** Project directories must not contain a `.`-prefixed element (`~/.cache/…`, `~/.local/…`, a clone under a dot-dir). `rebuild.py --flatpak` refuses such a work dir up front.

**A JVM warning about `hsperfdata` on stdout.** Headless Ghidra needs `JAVA_TOOL_OPTIONS=-XX:-UsePerfData` while the GUI runs. `rebuild.py --flatpak` sets it. If you run `analyzeHeadless` by hand, pass `--env=JAVA_TOOL_OPTIONS=-XX:-UsePerfData`.

**`rebuild.py` refuses because Ghidra is running or a lock file exists.** Only one process may write a project. Close Ghidra, then check:

```bash
ps -eo args | grep '[g]hidraRun'
ls work/ghidra/*.lock
```

Both must print nothing. Do not use `pgrep -f ghidra`: it matches its own command line. A `.lock` left over after a crash can be removed once no Ghidra process is running.

**"Language … previously defined" in a log, or decompiler output that looks like the unfixed extension.** Ghidra loads **every** `.ldefs` file under an extension's `data/` directory. A backup copy of `data/languages` kept inside the extension (an older source-install script did this) redefines a language, and the old, unfixed definition can win. Keep backups outside the `Extensions/` tree, remove stray copies, and reinstall the zip you built. After the fix, the import language list shows each `RX:` language once.

**`Invalid loader name specified: RX62TLoader` in `<work>/logs/<prog>-import.log`.** The extension's loader jar is not installed: a zip built without `--with-jar` has only the language files and scripts. Uninstall it and install the `-local` zip (§3).

**`rebuild: the installed RX62T extension is missing or is not the rx-proc-ghidra 0.5.0 release`.** `rebuild.py` looks in the installed extension before it imports, and the message lists the directories it searched and what each lacks: `lib/RX62T.jar` and `ghidra_scripts/RxUnlockSignatures.java` (missing before the 0.4.0 release), the loader fix that keeps *Scalar Operand References* on with the loader's `RAM` block (missing in jars built before 2026-11-25), and the languages `firmware.lock` asks for, `RX:BE:32:RXv3` and `RX:LE:32:RXv2` (missing before 0.5.0, which renamed the `rx62t:` languages). Reinstall from the `-local` zip (§3), or run `install_extension.sh` from a current checkout.

**Testing a different extension build without touching your install.** Point Ghidra at a scratch settings directory:
add `-Dapplication.settingsdir=$HOME/rx-test/config` to `JAVA_TOOL_OPTIONS`, and put the extension under `rx-test/config/ghidra/ghidra_12.1.3_FLATPAK/Extensions/` (the version directory name differs for native Ghidra). `--env=XDG_CONFIG_HOME=…` does **not** work under the Flatpak, because the Flatpak overrides it. `rebuild.py --settings-dir DIR` does this for you, and [`tools/regress/regress.sh`](../tools/regress/regress.sh) uses it to run the rebuild's import and analysis with a fork revision's `-local` zip staged there.

**A `venv/` directory in a clone.** It is a contributor's local virtual environment, not part of the repo, and is git-ignored. Create your own (§5); it can live inside the clone or anywhere else.

**Wrong hash.** You have a different firmware version or region. The annotations do not apply to it. Check the file names and the hashes in §4.

**`FTM150ApplyNames` reports `Could not create Data` at MAIN fff86318 or ffff9f78, and `FTM150CheckTypes` shows mismatches there.** The installed extension is older than 0.4.0: it does not lay MAIN's INTB/EXTB arrays, so the annotations' `pointer[256]`/`pointer[31]` cannot replace the seed script's single pointers. Install 0.5.0 (§3) and rebuild with `--force`.

**`Requested project program file(s) not found: FTM-150_MAIN_EXP_V0103.SFL.FFF80000.flash.bin`.** The MAIN project was built before the rebuild switched to the extension's loader, when it imported `…ghidra.bin`; Ghidra names a program after its file, so the old project has no `…flash.bin` program. Rebuild it with `--force`.

**`rebuild.py` refuses because the work dir exists.** Add `--force` to rebuild from scratch, or use `--steps` with apply steps only to update the existing projects.
