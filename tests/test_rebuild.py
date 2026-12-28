"""Tests for tools/rebuild.py: configuration, guards and the generated Ghidra command lines (no Ghidra needed)."""

import hashlib
import importlib.util
import sys
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("rebuild", REPO / "tools" / "rebuild.py")
rebuild = importlib.util.module_from_spec(_spec)
sys.modules["rebuild"] = rebuild
_spec.loader.exec_module(rebuild)

FLATPAK = rebuild.Launcher.flatpak()


@pytest.fixture
def cfg():
    return rebuild.load_config()


@pytest.fixture
def calls(monkeypatch):
    """Record Ghidra runs instead of running them."""
    seen = []

    def fake_run(cmd, log):
        seen.append(cmd)
        return 0

    monkeypatch.setattr(rebuild, "run_command", fake_run)
    monkeypatch.setattr(rebuild, "ghidra_running", lambda: False)
    return seen


def _fake_ghidra(tmp_path):
    g = tmp_path / "ghidra_install"
    (g / "support").mkdir(parents=True)
    (g / "support" / "analyzeHeadless").write_text("#!/bin/sh\n")
    return g


# --- path guards -----------------------------------------------------------------------------------------------


def test_flatpak_rejects_dot_path():
    with pytest.raises(SystemExit) as e:
        rebuild.check_paths(Path.home() / ".cache" / "x", flatpak=True)
    assert e.value.code == 2


def test_flatpak_rejects_outside_home():
    with pytest.raises(SystemExit) as e:
        rebuild.check_paths(Path("/tmp/ftm150-work"), flatpak=True)
    assert e.value.code == 2


def test_native_allows_outside_home():
    rebuild.check_paths(Path("/tmp/ftm150-work"), flatpak=False)


def test_flatpak_allows_plain_home_path():
    rebuild.check_paths(Path.home() / "ftm150-rebuild", flatpak=True)


# --- firmware hashes -------------------------------------------------------------------------------------------


def test_wrong_hash_refused(tmp_path, capsys):
    f = tmp_path / "FTM-150_MAIN_EXP_V0103.SFL"
    f.write_bytes(b"another firmware version")
    actual = hashlib.sha256(b"another firmware version").hexdigest()
    expected = "f49ebcb002e3922cabd71e39bba5a85c34288176e2d53f436cc44d19bc98f0d7"
    with pytest.raises(SystemExit) as e:
        rebuild.verify_hash(f, expected)
    assert e.value.code == 2
    err = capsys.readouterr().err
    assert expected in err and actual in err


def test_right_hash_accepted(tmp_path):
    f = tmp_path / "x.bin"
    f.write_bytes(b"abc")
    rebuild.verify_hash(f, hashlib.sha256(b"abc").hexdigest())


def test_wrong_firmware_refused_before_ghidra(tmp_path, calls, capsys):
    work = tmp_path / "work"
    fw = work / "firmware"
    fw.mkdir(parents=True)
    (fw / "FTM-150_MAIN_EXP_V0103.SFL").write_bytes(b"V01.04 or something else")
    rc = rebuild.main(["--work", str(work), "--ghidra", str(_fake_ghidra(tmp_path)), "--programs", "main"])
    assert rc == 2
    assert calls == []
    assert "f49ebcb002e3922cabd71e39bba5a85c34288176e2d53f436cc44d19bc98f0d7" in capsys.readouterr().err


# --- existing work dir ----------------------------------------------------------------------------------------


def test_existing_work_requires_force(tmp_path, calls, capsys):
    work = tmp_path / "work"
    (work / "ghidra").mkdir(parents=True)
    (work / "ghidra" / "ftm150_main.gpr").write_text("")
    rc = rebuild.main(["--work", str(work), "--ghidra", str(_fake_ghidra(tmp_path)), "--programs", "main"])
    assert rc == 2
    assert calls == []
    assert "--force" in capsys.readouterr().err


def test_existing_work_names_step_runs_only_names(tmp_path, calls):
    work = tmp_path / "work"
    (work / "ghidra").mkdir(parents=True)
    (work / "ghidra" / "ftm150_main.gpr").write_text("")
    rc = rebuild.main(["--work", str(work), "--ghidra", str(_fake_ghidra(tmp_path)), "--programs", "main",
                       "--steps", "names"])
    assert rc == 0
    assert len(calls) == 1
    assert "FTM150ApplyNames.java" in calls[0]
    assert "-import" not in calls[0]


def test_force_refuses_project_it_did_not_create(tmp_path, calls, capsys):
    work = tmp_path / "work"
    (work / "ghidra").mkdir(parents=True)
    (work / "ghidra" / "ftm150_main.gpr").write_text("")
    rc = rebuild.main(["--work", str(work), "--ghidra", str(_fake_ghidra(tmp_path)), "--programs", "main",
                       "--steps", "import", "--force"])
    assert rc == 2
    assert calls == []
    assert (work / "ghidra" / "ftm150_main.gpr").exists()


# --- --apply-to guards ----------------------------------------------------------------------------------------


def _user_project(tmp_path):
    p = tmp_path / "ghidra_v2"
    p.mkdir()
    (p / "ftm150_be.gpr").write_text("")
    return p


def test_apply_to_refuses_when_ghidra_running(tmp_path, calls, monkeypatch, capsys):
    proj = _user_project(tmp_path)
    monkeypatch.setattr(rebuild, "ghidra_running", lambda: True)
    before = sorted(proj.iterdir())
    rc = rebuild.main(["--apply-to", str(proj), "ftm150_be", "--program", "main",
                       "--ghidra", str(_fake_ghidra(tmp_path)), "--work", str(tmp_path / "w")])
    assert rc == 2
    assert calls == []
    assert sorted(proj.iterdir()) == before
    assert "ghidraRun" in capsys.readouterr().err


def test_apply_to_refuses_with_lock_file(tmp_path, calls, capsys):
    proj = _user_project(tmp_path)
    (proj / "ftm150_be.lock").write_text("")
    before = sorted(proj.iterdir())
    rc = rebuild.main(["--apply-to", str(proj), "ftm150_be", "--program", "main",
                       "--ghidra", str(_fake_ghidra(tmp_path)), "--work", str(tmp_path / "w")])
    assert rc == 2
    assert calls == []
    assert sorted(proj.iterdir()) == before
    assert ".lock" in capsys.readouterr().err


def test_apply_to_rejects_import_step(tmp_path, calls):
    proj = _user_project(tmp_path)
    rc = rebuild.main(["--apply-to", str(proj), "ftm150_be", "--program", "main",
                       "--ghidra", str(_fake_ghidra(tmp_path)), "--steps", "import"])
    assert rc == 2
    assert calls == []


def test_apply_to_runs_on_named_project(tmp_path, calls):
    proj = _user_project(tmp_path)
    rc = rebuild.main(["--apply-to", str(proj), "ftm150_be", "--program", "main",
                       "--ghidra", str(_fake_ghidra(tmp_path)), "--steps", "names", "--work", str(tmp_path / "w")])
    assert rc == 0
    assert len(calls) == 1
    cmd = calls[0]
    assert cmd[1:3] == [str(proj), "ftm150_be"]
    assert "-noanalysis" in cmd and "-import" not in cmd


# --- generated commands ---------------------------------------------------------------------------------------


def test_dry_run_main_commands(cfg):
    work = Path.home() / "ftm150-rebuild"
    cmds = rebuild.build_commands(cfg, work, "main", ["import"], FLATPAK)
    assert len(cmds) == 1
    c = " ".join(cmds[0])
    assert c.startswith("flatpak run --env=JAVA_TOOL_OPTIONS=-XX:-UsePerfData "
                        "--command=/app/lib/ghidra/support/analyzeHeadless org.ghidra_sre.Ghidra")
    assert "-processor RX:BE:32:RXv3" in c
    assert "-loader-baseAddr 0xFFF80000" in c
    assert "EnableParamId" not in c
    assert "-preScript FTM150SeedEntries.java" in c
    entries = rebuild.home_spelled(REPO / "annotations" / "main" / "seed_entries.txt")
    assert f"-preScript FTM150SeedEntries.java -preScript FTM150SeedCode.java {entries} -postScript" in c
    assert "-loader RX62TLoader -loader-baseAddr 0xFFF80000 -processor RX:BE:32:RXv3" in c
    assert "rxMemoryMap" not in c  # the loader adds RAM/PERIPH (with Scalar Operand References on)
    assert "FFF80000.flash.bin" in c and "ghidra.bin" not in c
    assert "DisableRxPlatformSetup" not in c   # rx-proc-ghidra 0.4.0+: the platform analyzer stays on
    assert "-postScript RxFixSignatures.java" in c and "FTM150FixSignatures" not in c
    assert f"-scriptPath {rebuild.home_spelled(REPO / 'ghidra_scripts')}" in c


def test_dry_run_sub_commands(cfg):
    work = Path.home() / "ftm150-rebuild"
    cmds = rebuild.build_commands(cfg, work, "sub", ["import", "functions"], FLATPAK)
    c = " ".join(cmds[0])
    assert "-processor RX:LE:32:RXv2" in c and "-loader-baseAddr 0xFFE00000" in c
    assert "-preScript FTM150SubSeed.java" in c
    entries = rebuild.home_spelled(REPO / "annotations" / "sub" / "seed_entries.txt")
    assert f"-preScript FTM150SubSeed.java -preScript FTM150SeedCode.java {entries} -postScript" in c
    assert "-loader RX62TLoader" in c and "rxMemoryMap" not in c
    assert "DisableRxPlatformSetup" not in c
    f = " ".join(cmds[1])
    assert f.index("FTM150SubFixups.java") < f.index("FTM150ApplyFunctions.java")


def test_analyse2_uses_fork_scripts(cfg):
    (cmd,) = rebuild.build_commands(cfg, Path.home() / "w", "main", ["analyse2"], FLATPAK)
    c = " ".join(cmd)
    assert "-postScript RxOrphanFunctions.java -postScript RxFixSignatures.java" in c
    assert "-postScript FTM150" not in c


# --- --settings-dir and the extension check -------------------------------------------------------------------


def test_flatpak_settings_dir_in_java_options():
    s = Path.home() / "rs"
    gh = rebuild.Launcher.flatpak(settings_dir=s)
    assert f"--env=JAVA_TOOL_OPTIONS=-XX:-UsePerfData -Dapplication.settingsdir={rebuild.home_spelled(s)}" in gh.argv


def test_native_settings_dir_via_env(tmp_path):
    gh = rebuild.Launcher.native(_fake_ghidra(tmp_path), settings_dir=tmp_path / "rs")
    assert gh.argv[:2] == ("env", f"JAVA_TOOL_OPTIONS=-XX:-UsePerfData -Dapplication.settingsdir={tmp_path / 'rs'}")
    assert gh.argv[2].endswith("support/analyzeHeadless")


LANGS_050 = ("RX:LE:32:RXv2", "RX:LE:32:RXv3", "RX:BE:32:RXv2", "RX:BE:32:RXv3")
LANGS_040 = ("rx62t:LE:32:default", "rx62t:BE:32:default")
NEEDED = ("RX:BE:32:RXv3", "RX:LE:32:RXv2")   # firmware.lock's languages


def _ldefs(ext_dir, ids):
    f = ext_dir / "data" / "languages" / "rx62t.ldefs"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("<language_definitions>\n" + "".join(
        f'  <language processor="RX" id="{i}">\n    <compiler name="default" spec="rx62t.cspec" id="default"/>\n'
        "  </language>\n" for i in ids) + "</language_definitions>\n")


def _marker(f, fixed=True):
    """A marker file; the jar is a real zip whose loader class has (or lacks) the memory-map fix."""
    f.parent.mkdir(parents=True, exist_ok=True)
    if f.name != "RX62T.jar":
        f.write_text("")
        return
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("rx62t/RX62TLoader.class", b"\xca\xfe" + (b"Scalar Operand References" if fixed else b"Decompiler"))


def _ext(root, *markers, fixed=True, langs=LANGS_050):
    d = root / "ghidra" / "ghidra_12.1.3_FLATPAK" / "Extensions" / "RX62T"
    for m in markers:
        _marker(d / m, fixed)
    _ldefs(d, langs)


def test_extension_check_passes_with_both_markers(tmp_path):
    _ext(tmp_path, *rebuild.EXT_MARKERS)
    rebuild.check_extension(rebuild.Launcher.flatpak(settings_dir=tmp_path), NEEDED)


def test_extension_check_refuses_040_languages(tmp_path, capsys):
    """0.4.0 has the same jar, scripts and loader class as 0.5.0; only its language IDs tell them apart."""
    _ext(tmp_path, *rebuild.EXT_MARKERS, langs=LANGS_040)
    with pytest.raises(SystemExit) as e:
        rebuild.check_extension(rebuild.Launcher.flatpak(settings_dir=tmp_path), NEEDED)
    err = capsys.readouterr().err
    assert e.value.code == 2 and "RX:BE:32:RXv3" in err and "0.5.0" in err and "setup" in err


def test_extension_check_refuses_prerelease(tmp_path, capsys):  # jar but no RxUnlockSignatures
    _ext(tmp_path, "lib/RX62T.jar")
    with pytest.raises(SystemExit) as e:
        rebuild.check_extension(rebuild.Launcher.flatpak(settings_dir=tmp_path), NEEDED)
    err = capsys.readouterr().err
    assert e.value.code == 2 and "setup" in err and "RxUnlockSignatures.java" in err


def test_extension_check_refuses_jar_without_memory_map_fix(tmp_path, capsys):
    """A 0.4.0 jar from before the fix loses about 10% of references with the loader's RAM block at 0."""
    _ext(tmp_path, *rebuild.EXT_MARKERS, fixed=False)
    with pytest.raises(SystemExit) as e:
        rebuild.check_extension(rebuild.Launcher.flatpak(settings_dir=tmp_path), NEEDED)
    err = capsys.readouterr().err
    assert e.value.code == 2 and "Scalar Operand References" in err and "setup" in err


def test_extension_check_accepts_native_system_install(tmp_path):
    g = _fake_ghidra(tmp_path)
    (g / "Ghidra").mkdir()
    (g / "Ghidra" / "application.properties").write_text(
        "application.version=12.1.3\napplication.release.name=PUBLIC\n")
    for m in rebuild.EXT_MARKERS:
        _marker(g / "Ghidra" / "Extensions" / "RX62T" / m)
    _ldefs(g / "Ghidra" / "Extensions" / "RX62T", LANGS_050)
    rebuild.check_extension(rebuild.Launcher.native(g, settings_dir=tmp_path / "empty"), NEEDED)


def test_extension_dirs_native_user_settings(tmp_path):
    g = _fake_ghidra(tmp_path)
    (g / "Ghidra").mkdir()
    (g / "Ghidra" / "application.properties").write_text("application.version=12.0.4\n")
    dirs = rebuild.extension_dirs(rebuild.Launcher.native(g, settings_dir=tmp_path / "s"))
    assert dirs == [tmp_path / "s" / "ghidra" / "ghidra_12.0.4_PUBLIC" / "Extensions" / "RX62T",
                    g / "Ghidra" / "Extensions" / "RX62T"]


def test_rebuild_import_refused_without_extension(tmp_path, calls, monkeypatch, capsys):
    monkeypatch.setattr(rebuild, "do_verify", lambda *a: None)
    monkeypatch.setattr(rebuild, "check_paths", lambda *a, **k: None)
    rc = rebuild.main(["--work", str(tmp_path / "w"), "--flatpak", "--settings-dir", str(tmp_path / "none"),
                       "--programs", "main", "--steps", "verify,import"])
    assert rc == 2 and calls == []
    assert "0.5.0 release" in capsys.readouterr().err


def test_types_before_names(cfg):
    cmds = rebuild.build_commands(cfg, Path.home() / "w", "main", list(rebuild.STEPS), FLATPAK)
    flat = [" ".join(c) for c in cmds]
    t = [i for i, c in enumerate(flat) if "FTM150ApplyTypes.java" in c]
    n = [i for i, c in enumerate(flat) if "FTM150ApplyNames.java" in c]
    assert t and n and max(t) < min(n)
    tcmd = cmds[t[0]]
    specs = [tcmd[i + 2] for i, a in enumerate(tcmd) if a == "-postScript" and tcmd[i + 1] == "FTM150ApplyTypes.java"]
    assert [Path(s).name for s in specs] == ["main_types.spec", "main_vMA.spec", "main_vMB.spec", "main_vMC.spec",
                                            "main_merge.spec", "main_gui_types.spec"]


def test_names_order_main(cfg):
    (cmd,) = rebuild.build_commands(cfg, Path.home() / "w", "main", ["names"], FLATPAK)
    i = cmd.index("FTM150ApplyNames.java")
    tsvs = [a for a in cmd[i + 1:] if a.endswith(".tsv")]
    rel = [str(Path(t).resolve().relative_to(REPO / "annotations")) for t in tsvs]
    assert rel[0] == "main/main_core.tsv"
    r = [k for k, t in enumerate(rel) if Path(t).name.startswith("main_r")]
    v = [k for k, t in enumerate(rel) if Path(t).name.startswith("main_v")]
    assert r and v and max(r) < min(v)
    assert "main/functions.tsv" not in rel


def test_steps_order_and_logs(cfg):
    work = Path.home() / "w"
    cmds = rebuild.build_commands(cfg, work, "main", list(rebuild.STEPS), FLATPAK)
    joined = [" ".join(c) for c in cmds]
    assert any("-readOnly" in c and "FTM150CheckTypes.java" in c for c in joined)
    assert any(f"FTM150ExportBundle.java {work / 'bundle' / 'main'}" in c for c in joined)
    assert rebuild.log_path(work, "main", "names") == work / "logs" / "main-names.log"


def test_dry_run_prints_and_runs_nothing(tmp_path, calls, capsys):
    rc = rebuild.main(["--work", str(tmp_path / "w"), "--ghidra", str(_fake_ghidra(tmp_path)), "--dry-run"])
    assert rc == 0
    assert calls == []
    out = capsys.readouterr().out
    assert "FTM150ApplyNames.java" in out and "RX:LE:32:RXv2" in out
    assert not (tmp_path / "w").exists()


def test_paths_spelled_as_home(cfg):
    (cmd,) = rebuild.build_commands(cfg, Path.home() / "w", "main", ["names"], FLATPAK)
    i = cmd.index("-scriptPath")
    assert cmd[i + 1].startswith(str(Path.home()) + "/")


@pytest.mark.parametrize("prog", ["main", "sub"])
def test_volatile_runs_after_names(cfg, prog):
    (cmd,) = rebuild.build_commands(cfg, Path.home() / "w", prog, ["names"], FLATPAK)
    i = cmd.index("FTM150SetVolatile.java")
    assert cmd.index("FTM150ApplyNames.java") < i
    assert cmd[i + 1:] == cfg[prog]["volatile"] != []
