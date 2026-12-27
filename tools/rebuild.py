#!/usr/bin/env python3
"""Rebuild the annotated FTM-150 Ghidra projects from the downloaded firmware, headless.

    rebuild.py --work DIR [--firmware DIR] (--flatpak | --ghidra GHIDRA_INSTALL_DIR) [--settings-dir DIR]
               [--programs main,sub] [--steps STEP,...] [--force] [--dry-run]
    rebuild.py --apply-to PROJECT_DIR PROJECT_NAME --program {main,sub}
               (--flatpak | --ghidra DIR) [--work DIR] [--steps ...] [--dry-run]
    rebuild.py --compare REF_DIR --work DIR

Steps, in order:
  verify     check the SHA-256 of each .SFL in --firmware against firmware.lock
  decode     decode each .SFL into <work>/images with yaesu-sfl (skipped when the image is already there and verified)
  import     pass 1: import (RX Raw Binary loader, with its RAM/PERIPH blocks), seed scripts, auto-analysis
             (including RX Platform Setup), RxFixSignatures
  analyse2   pass 2: RxOrphanFunctions, RxFixSignatures (both from the extension)
  functions  fix-up scripts from firmware.lock, then FTM150ApplyFunctions with annotations/<prog>/functions.tsv
  types      FTM150ApplyTypes, once per type spec, in annotations/apply-order.toml order
  names      FTM150ApplyNames with every name table, in apply-order.toml order
             then FTM150SetVolatile on the interrupt-driven wait variables listed in firmware.lock
  check      FTM150CheckTypes (read-only) against annotations/<prog>/
  export     FTM150ExportBundle into <work>/bundle/<prog> and FTM150ExportState into <work>/state/<prog>_state.tsv
             (both read-only)

--apply-to runs a subset (functions, types, names, check, export) on an existing project, for example the
maintainer's own; it never imports or analyses, and it refuses while Ghidra runs or the project has a .lock file.
Before import or analyse2, the installed RX62T extension must be the rx-proc-ghidra 0.5.0 release: it is found in
Ghidra's user settings directory (Flatpak or ~/.config) or, for a native Ghidra, in <install>/Ghidra/Extensions.
--settings-dir DIR makes Ghidra use DIR as its user settings directory (-Dapplication.settingsdir), for example a
staged extension (tools/regress/regress.sh).
Logs go to <work>/logs/<prog>-<step>.log. Stdlib only.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tomllib
import zipfile
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ANNOTATIONS = REPO / "annotations"
SCRIPTS = REPO / "ghidra_scripts"

STEPS = ("verify", "decode", "import", "analyse2", "functions", "types", "names", "check", "export")
APPLY_STEPS = ("functions", "types", "names", "check", "export")
APPLY_DEFAULT = ("functions", "types", "names", "check")
PROGRAMS = ("main", "sub")
FLATPAK_ID = "org.ghidra_sre.Ghidra"
JAVA_OPTS = "-XX:-UsePerfData"
FLATPAK_CMD = ["flatpak", "run", f"--env=JAVA_TOOL_OPTIONS={JAVA_OPTS}",
               "--command=/app/lib/ghidra/support/analyzeHeadless", FLATPAK_ID]
FLATPAK_GHIDRA_VERSION = "12.1.3"
# An installed extension records no fork version. Files only the 0.4.0 release and later install together:
EXT_MARKERS = ("lib/RX62T.jar", "ghidra_scripts/RxUnlockSignatures.java")
# 0.5.0 keeps the jar, the scripts and the loader class but renames the languages (rx62t:BE:32:default became
# RX:BE:32:RXv2/RXv3), so the language IDs firmware.lock asks for must be in the extension's .ldefs files.
EXT_RELEASE = "0.5.0"
LDEFS_ID = re.compile(r'<language\b[^>]*?\bid="([^"]+)"')
# The loader (0.4.0 release and later) turns Scalar Operand References on when its RAM block puts the minimum
# address at 0 (Ghidra then defaults that analyzer off); a jar without it loses about 10% of the references.
EXT_LOADER_CLASS = "rx62t/RX62TLoader.class"
EXT_LOADER_FIX = b"Scalar Operand References"


def _jar_has_fix(jar: Path) -> bool:
    try:
        with zipfile.ZipFile(jar) as z:
            return EXT_LOADER_FIX in z.read(EXT_LOADER_CLASS)
    except (OSError, KeyError, zipfile.BadZipFile):
        return False
CREATED_MARKER = "rebuild-created.txt"


def fail(msg: str, code: int = 2):
    print(f"rebuild: {msg}", file=sys.stderr)
    raise SystemExit(code)


@dataclass(frozen=True)
class Launcher:
    """How to start analyzeHeadless."""

    argv: tuple[str, ...]
    in_flatpak: bool
    settings_dir: Path | None = None
    install_dir: Path | None = None

    @classmethod
    def flatpak(cls, settings_dir: Path | None = None) -> Launcher:
        argv = list(FLATPAK_CMD)
        if settings_dir is not None:
            argv[2] = f"--env=JAVA_TOOL_OPTIONS={JAVA_OPTS} -Dapplication.settingsdir={home_spelled(settings_dir)}"
        return cls(tuple(argv), True, settings_dir)

    @classmethod
    def native(cls, install_dir: Path, settings_dir: Path | None = None) -> Launcher:
        exe = Path(install_dir) / "support" / "analyzeHeadless"
        if not exe.exists():
            fail(f"{exe} not found; give --ghidra GHIDRA_INSTALL_DIR or set GHIDRA_INSTALL_DIR")
        pre = () if settings_dir is None else (
            "env", f"JAVA_TOOL_OPTIONS={JAVA_OPTS} -Dapplication.settingsdir={settings_dir}")
        return cls((*pre, str(exe)), False, settings_dir, Path(install_dir))


def _app_properties(install_dir: Path) -> dict[str, str]:
    f = install_dir / "Ghidra" / "application.properties"
    out = {}
    if f.is_file():
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            k, sep, v = line.partition("=")
            if sep and not k.lstrip().startswith("#"):
                out[k.strip()] = v.strip()
    return out


def extension_dirs(gh: Launcher) -> list[Path]:
    """Where an installed RX62T extension can be, for this launcher."""
    if gh.in_flatpak:
        root = gh.settings_dir or Path.home() / ".var" / "app" / FLATPAK_ID / "config"
        return [Path(root) / "ghidra" / f"ghidra_{FLATPAK_GHIDRA_VERSION}_FLATPAK" / "Extensions" / "RX62T"]
    props = _app_properties(gh.install_dir)
    ver = props.get("application.version", FLATPAK_GHIDRA_VERSION)
    rel = props.get("application.release.name", "PUBLIC")
    root = gh.settings_dir or Path.home() / ".config"
    return [Path(root) / "ghidra" / f"ghidra_{ver}_{rel}" / "Extensions" / "RX62T",
            gh.install_dir / "Ghidra" / "Extensions" / "RX62T"]


def ldefs_languages(ext_dir: Path) -> set[str]:
    """Language IDs defined by the .ldefs files of an installed extension."""
    out: set[str] = set()
    for f in sorted((ext_dir / "data" / "languages").glob("*.ldefs")):
        out.update(LDEFS_ID.findall(f.read_text(encoding="utf-8", errors="replace")))
    return out


def check_extension(gh: Launcher, languages=()) -> None:
    """Refuse to run Ghidra's import or analysis unless the rx-proc-ghidra 0.5.0 release is installed: the marker
    files, the loader's Scalar Operand References fix, and every language in `languages` (from firmware.lock)."""
    dirs = extension_dirs(gh)
    missing = {}
    for d in dirs:
        lack = [m for m in EXT_MARKERS if not (d / m).is_file()]
        if not lack and not _jar_has_fix(d / "lib" / "RX62T.jar"):
            lack = ["the loader fix for Scalar Operand References in lib/RX62T.jar"]
        if not lack:
            have = ldefs_languages(d)
            lack = [f"language {lang}" for lang in languages if lang not in have]
        if not lack:
            return
        missing[d] = lack
    detail = "; ".join(f"{d}: missing {', '.join(m)}" for d, m in missing.items())
    fail(f"the installed RX62T extension is missing or is not the rx-proc-ghidra {EXT_RELEASE} release; "
         f"the rx-proc-ghidra {EXT_RELEASE} release is needed (see docs/setup.md §3). Searched: {detail}")


# --- configuration ---------------------------------------------------------------------------------------------


def _expand(patterns: list[str]) -> list[Path]:
    out: list[Path] = []
    for pat in patterns:
        for p in sorted(ANNOTATIONS.glob(pat)):
            if p not in out:
                out.append(p)
    return out


def load_config(repo: Path = REPO) -> dict:
    """firmware.lock merged with annotations/apply-order.toml, per program; globs expanded to absolute paths."""
    lock = tomllib.loads((repo / "firmware.lock").read_text())
    order = tomllib.loads((repo / "annotations" / "apply-order.toml").read_text())
    cfg: dict = {"download_page": lock.get("download_page", "")}
    for prog in PROGRAMS:
        c = dict(lock[prog])
        o = order[prog]
        c["types"] = _expand(o["types"])
        c["names"] = [p for p in _expand(o["names"]) if p.name != "functions.tsv"]
        c["functions"] = ANNOTATIONS / o["functions"]
        c["project"] = f"ftm150_{prog}"
        cfg[prog] = c
    return cfg


# --- guards ----------------------------------------------------------------------------------------------------


def check_paths(work: Path, flatpak: bool) -> None:
    """Under Flatpak, Ghidra sees only $HOME and dislikes dot-prefixed path elements: refuse anything else."""
    if not flatpak:
        return
    home = Path.home().resolve()
    p = Path(os.path.abspath(Path(work).expanduser()))
    try:
        rp = p.resolve()
    except OSError:
        rp = p
    try:
        rel = rp.relative_to(home)
    except ValueError:
        fail(f"{work}: with --flatpak every path given to Ghidra must be under $HOME ({home}); /tmp is invisible")
    dots = [part for part in rel.parts if part.startswith(".")]
    if dots:
        fail(f"{work}: with --flatpak paths must not contain dot-prefixed elements ({', '.join(dots)})")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_hash(path: Path, expected: str) -> None:
    if not Path(path).is_file():
        fail(f"{path}: not found")
    actual = sha256(path)
    if actual != expected.lower():
        fail(f"{path}: SHA-256 mismatch: expected {expected}, got {actual}. "
             "This repo supports exactly the firmware listed in firmware.lock.")


def ghidra_running() -> bool:
    """True when a Ghidra GUI (ghidraRun) is running. `pgrep -f ghidra` would match its own command line."""
    try:
        out = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return True  # cannot tell: assume it runs
    return any("ghidraRun" in line for line in out.splitlines())


def lock_files(project_dir: Path) -> list[Path]:
    return sorted(Path(project_dir).glob("*.lock")) if Path(project_dir).is_dir() else []


def run_command(cmd: list[str], log: Path) -> int:
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "w") as f:
        f.write("$ " + " ".join(cmd) + "\n")
        f.flush()
        return subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode


def log_path(work: Path, prog: str, step: str) -> Path:
    return Path(work) / "logs" / f"{prog}-{step}.log"


# --- commands --------------------------------------------------------------------------------------------------


def home_spelled(p: Path | str) -> str:
    """Spell a path under $HOME the way $HOME spells it (not via a symlinked mount point), as the Flatpak sees it."""
    p = Path(p)
    home = Path.home()
    try:
        return str(home / p.resolve().relative_to(home.resolve()))
    except (ValueError, OSError):
        return str(p)


def _post(script: str, *args) -> list[str]:
    return ["-postScript", script, *(home_spelled(a) if isinstance(a, Path) else str(a) for a in args)]


def step_command(cfg: dict, work: Path, prog: str, step: str, ghidra: Launcher,
                 project: tuple[Path, str] | None = None) -> list[str] | None:
    """The analyzeHeadless command line for one Ghidra step, or None for a Python-only step."""
    c = cfg[prog]
    work = Path(work)
    pdir, pname = project or (work / "ghidra", c["project"])
    head = [*ghidra.argv, home_spelled(pdir), pname]
    sp = ["-scriptPath", home_spelled(SCRIPTS)]
    proc = ["-process", c["image"], "-noanalysis", *sp]
    if step in ("verify", "decode"):
        return None
    if step == "import":
        cmd = head + ["-import", home_spelled(work / "images" / c["image"]), "-loader", c.get("loader", "BinaryLoader"),
                      "-loader-baseAddr", c["base"], *c.get("loader_args", []), "-processor", c["language"], *sp]
        for s in c["seed"]:
            cmd += ["-preScript", s]
        if c.get("seed_entries"):
            cmd += ["-preScript", "FTM150SeedCode.java", home_spelled(REPO / c["seed_entries"])]
        return cmd + _post("RxFixSignatures.java")
    if step == "analyse2":
        return head + proc + _post("RxOrphanFunctions.java") + _post("RxFixSignatures.java")
    if step == "functions":
        cmd = head + proc
        for s in c["fixups"]:
            cmd += _post(s)
        return cmd + _post("FTM150ApplyFunctions.java", c["functions"])
    if step == "types":
        cmd = head + proc
        for spec in c["types"]:
            cmd += _post("FTM150ApplyTypes.java", spec)
        return cmd
    if step == "names":
        return (head + proc + _post("FTM150ApplyNames.java", *c["names"])
                + _post("FTM150SetVolatile.java", *c["volatile"]))
    if step == "check":
        return head + proc + ["-readOnly"] + _post("FTM150CheckTypes.java", ANNOTATIONS / prog)
    if step == "export":
        return (head + proc + ["-readOnly"] + _post("FTM150ExportBundle.java", work / "bundle" / prog)
                + _post("FTM150ExportState.java", work / "state" / f"{prog}_state.tsv"))
    raise ValueError(f"unknown step {step}")


def build_commands(cfg: dict, work: Path, program: str, steps: list[str], ghidra: Launcher,
                   project: tuple[Path, str] | None = None) -> list[list[str]]:
    cmds = []
    for s in STEPS:
        if s in steps:
            cmd = step_command(cfg, work, program, s, ghidra, project)
            if cmd is not None:
                cmds.append(cmd)
    return cmds


# --- Python steps ----------------------------------------------------------------------------------------------


def do_verify(cfg: dict, firmware: Path, prog: str) -> None:
    c = cfg[prog]
    verify_hash(firmware / c["sfl"], c["sfl_sha256"])
    print(f"verify {prog}: {c['sfl']} OK")


def do_decode(cfg: dict, firmware: Path, work: Path, prog: str) -> None:
    c = cfg[prog]
    img = work / "images" / c["image"]
    if img.is_file() and sha256(img) == c["image_sha256"]:
        print(f"decode {prog}: {img.name} already present and verified")
        return
    try:
        from yaesu_sfl.decode import decode_file
    except ImportError:
        fail(
            "the yaesu-sfl decoder is not installed: "
            "pip install git+https://github.com/aaronjbrown/yaesu-sfl"
        )
    img.parent.mkdir(parents=True, exist_ok=True)
    decode_file(firmware / c["sfl"], out_dir=img.parent)
    verify_hash(img, c["image_sha256"])
    print(f"decode {prog}: {img.name} OK")


# --- CLI -------------------------------------------------------------------------------------------------------


def _parse_steps(s: str | None, allowed: tuple[str, ...], default: tuple[str, ...]) -> list[str]:
    if not s:
        return list(default)
    steps = [x.strip() for x in s.split(",") if x.strip()]
    bad = [x for x in steps if x not in allowed]
    if bad:
        fail(f"step(s) {', '.join(bad)} not allowed here; choose from {', '.join(allowed)}")
    return [x for x in STEPS if x in steps]


def _launcher(args) -> Launcher:
    sdir = getattr(args, "settings_dir", None)
    sdir = Path(sdir).expanduser().absolute() if sdir else None
    if args.flatpak:
        return Launcher.flatpak(sdir)
    gdir = args.ghidra or os.environ.get("GHIDRA_INSTALL_DIR")
    if not gdir:
        fail("give --flatpak or --ghidra GHIDRA_INSTALL_DIR (or set GHIDRA_INSTALL_DIR)")
    return Launcher.native(Path(gdir), sdir)


def _run(cmds: list[tuple[list[str], Path]], dry: bool) -> int:
    for cmd, log in cmds:
        print("$ " + " ".join(cmd) + f"   > {log}")
        if dry:
            continue
        rc = run_command(cmd, log)
        if rc != 0:
            print(f"rebuild: Ghidra exited with {rc}; see {log}", file=sys.stderr)
            return 1
    return 0


def _created(work: Path) -> set[str]:
    f = work / CREATED_MARKER
    return set(f.read_text().split()) if f.is_file() else set()


def cmd_rebuild(args, cfg) -> int:
    work = Path(args.work).expanduser().absolute()
    gh = _launcher(args)
    check_paths(work, gh.in_flatpak)
    check_paths(REPO, gh.in_flatpak)
    if gh.settings_dir is not None:
        check_paths(gh.settings_dir, gh.in_flatpak)
    firmware = Path(args.firmware).expanduser().absolute() if args.firmware else work / "firmware"
    progs = [p.strip() for p in args.programs.split(",") if p.strip()]
    if any(p not in PROGRAMS for p in progs):
        fail(f"--programs takes {','.join(PROGRAMS)}")
    steps = _parse_steps(args.steps, STEPS, STEPS)
    gdir = work / "ghidra"

    # Guards first: nothing is written or run until every program passes them.
    locks = lock_files(gdir)
    if locks and not args.dry_run:
        fail(f"project lock file(s) present, is Ghidra open on {gdir}? {', '.join(map(str, locks))}")
    for prog in progs:
        gpr = gdir / f"{cfg[prog]['project']}.gpr"
        if "import" in steps and gpr.exists():
            if not args.force:
                fail(f"{gpr} exists; pass --force to rebuild it, or --steps to run later steps on it")
            if cfg[prog]["project"] not in _created(work):
                fail(f"{gpr} was not created by rebuild.py; refusing to delete it even with --force")
    if args.dry_run:
        for prog in progs:
            for s in steps:
                if s in ("verify", "decode"):
                    print(f"# {s} {prog}: {firmware / cfg[prog]['sfl']} -> {work / 'images' / cfg[prog]['image']}")
            for cmd in build_commands(cfg, work, prog, steps, gh):
                print("$ " + " ".join(cmd))
        return 0
    if "verify" in steps:
        for prog in progs:
            do_verify(cfg, firmware, prog)
    if {"import", "analyse2"} & set(steps):
        check_extension(gh, sorted({cfg[p]["language"] for p in progs}))
    for prog in progs:
        if "decode" in steps:
            do_decode(cfg, firmware, work, prog)
        if "import" in steps:
            img = work / "images" / cfg[prog]["image"]
            verify_hash(img, cfg[prog]["image_sha256"])
            name = cfg[prog]["project"]
            for p in (gdir / f"{name}.gpr", gdir / f"{name}.rep"):
                if p.is_dir():
                    shutil.rmtree(p)
                elif p.exists():
                    p.unlink()
            gdir.mkdir(parents=True, exist_ok=True)
            with open(work / CREATED_MARKER, "a") as f:
                f.write(name + "\n")
        if "export" in steps:
            (work / "state").mkdir(parents=True, exist_ok=True)
        cmds = []
        for s in steps:
            cmd = step_command(cfg, work, prog, s, gh)
            if cmd is not None:
                cmds.append((cmd, log_path(work, prog, s)))
        rc = _run(cmds, False)
        if rc:
            return rc
    print("rebuild: done")
    return 0


def cmd_apply_to(args, cfg) -> int:
    pdir = Path(args.apply_to[0]).expanduser().absolute()
    pname = args.apply_to[1]
    prog = args.program
    if prog not in PROGRAMS:
        fail("--apply-to needs --program main or --program sub")
    steps = _parse_steps(args.steps, APPLY_STEPS, APPLY_DEFAULT)
    gh = _launcher(args)
    work = Path(args.work).expanduser().absolute() if args.work else Path.home() / "ftm150-apply"
    for p in (pdir, work, REPO):
        check_paths(p, gh.in_flatpak)
    if not (pdir / f"{pname}.gpr").exists():
        fail(f"{pdir / (pname + '.gpr')} not found")
    if ghidra_running():
        fail("a Ghidra GUI (ghidraRun) is running; close it before writing to a project")
    locks = lock_files(pdir)
    if locks:
        fail(f"project lock file(s) present: {', '.join(map(str, locks))}")
    cmds = [(cmd, log_path(work, prog, s))
            for s, cmd in ((s, step_command(cfg, work, prog, s, gh, (pdir, pname))) for s in steps)]
    if "export" in steps and not args.dry_run:
        (work / "state").mkdir(parents=True, exist_ok=True)
    rc = _run(cmds, args.dry_run)
    if rc == 0 and not args.dry_run:
        print("rebuild: done")
    return rc


def cmd_compare(args) -> int:
    sys.path.insert(0, str(REPO / "tools"))
    import state  # noqa: PLC0415  (tools/state.py, imported lazily)

    ref = Path(args.compare).expanduser()
    work = Path(args.work).expanduser()
    lines, ok = [], True
    for prog in PROGRAMS:
        a, b = ref / f"{prog}_state.tsv", work / "state" / f"{prog}_state.tsv"
        if not a.exists() or not b.exists():
            lines.append(f"## {prog}: missing {a if not a.exists() else b}")
            ok = False
            continue
        rep = state.compare(state.load_state(a), state.load_state(b))
        ok &= rep.ok
        lines.append(f"## {prog}: {'ok' if rep.ok else f'{len(rep.differences)} differences'}")
        lines.extend(rep.summary())
        lines.extend(rep.differences)
    text = "\n".join(lines) + "\n"
    out = work / "compare-report.txt"
    out.write_text(text)
    for line in lines:
        if line.startswith("##") or line.startswith("#"):
            print(line)
    print("ok" if ok else f"differences: see {out}")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work")
    ap.add_argument("--firmware")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--flatpak", action="store_true")
    g.add_argument("--ghidra")
    ap.add_argument("--settings-dir", help="Ghidra user settings directory to use (-Dapplication.settingsdir)")
    ap.add_argument("--programs", default="main,sub")
    ap.add_argument("--steps")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--apply-to", nargs=2, metavar=("PROJECT_DIR", "PROJECT_NAME"))
    ap.add_argument("--program")
    ap.add_argument("--compare", metavar="REF_DIR")
    try:
        args = ap.parse_args(argv)
        if args.compare:
            if not args.work:
                fail("--compare needs --work")
            return cmd_compare(args)
        cfg = load_config()
        if args.apply_to:
            return cmd_apply_to(args, cfg)
        if not args.work:
            fail("give --work DIR (or --apply-to / --compare)")
        return cmd_rebuild(args, cfg)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2


if __name__ == "__main__":
    sys.exit(main())
