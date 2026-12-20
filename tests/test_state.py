"""Tests for tools/state.py on small hand-written FTM150ExportState dumps."""

import importlib.util
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("state", REPO / "tools" / "state.py")
state = importlib.util.module_from_spec(_spec)
sys.modules["state"] = state
_spec.loader.exec_module(state)

HEADER = "kind\taddress\tname\tsource\ttype_or_signature\textra\n"

BASE = HEADER + "".join(
    "\t".join(r) + "\n"
    for r in [
        ("func", "fff80000", "reset_entry", "IMPORTED|ANALYSIS", "void reset_entry(void)", "fff80000-fff80038"),
        ("func", "fff90000", "do_thing", "USER_DEFINED|USER_DEFINED", "int do_thing(uchar * p)",
         "fff90000-fff9000f,fff91000-fff91003"),
        ("func", "fff86718", "FUN_fff86718", "DEFAULT|DEFAULT", "undefined FUN_fff86718(void)",
         "fff86718-fff8671b"),
        ("label", "00030188", "g_band_ofs", "IMPORTED", "", "primary"),
        ("label", "000393d4", "g_gui_flag", "USER_DEFINED", "", "primary"),
        ("data", "00030188", "g_band_ofs", "", "dword", "4"),
        ("data", "000393d4", "g_gui_flag", "", "byte", "1"),
        ("plate", "fff80000", "", "", "", "[C] reset {names/main_core.tsv}\\nsecond\\tline"),
        ("type", "", "/vfo_record_t", "", "Structure 1a2b3c4d", "32"),
    ]
)


def _write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text)
    return p


def test_load_state(tmp_path):
    s = state.load_state(_write(tmp_path, "s.tsv", BASE))
    assert set(s) == {"func", "label", "data", "plate", "comment", "type", "layout"}
    assert s["func"]["fff90000"].name == "do_thing"
    assert s["label"]["393d4 g_gui_flag"].source == "USER_DEFINED"
    assert s["plate"]["fff80000"].extra == "[C] reset {names/main_core.tsv}\nsecond\tline"
    assert "/vfo_record_t" in s["type"]


def test_functions_tsv(tmp_path):
    s = state.load_state(_write(tmp_path, "s.tsv", BASE))
    assert state.functions_tsv(s) == (
        "entry\tname\tsize\tbody\n"
        "fff80000\treset_entry\t57\tfff80000-fff80038\n"
        "fff86718\tFUN_fff86718\t4\tfff86718-fff8671b\n"
        "fff90000\tdo_thing\t20\tfff90000-fff9000f,fff91000-fff91003\n"
    )


def test_harvest_excludes_annotated_and_includes_new_user_label(tmp_path):
    s = state.load_state(_write(tmp_path, "s.tsv", BASE))
    ann = [
        # do_thing is already in a table, with the same prototype (spacing differs)
        state.AnnRow("main", 0xFFF90000, "func", "do_thing", "int do_thing(uchar *p)", "I", "x", "main_rA.tsv:3"),
        state.AnnRow("main", 0x30188, "global", "g_band_ofs", "dword", "C", "x", "main_core.tsv:9"),
    ]
    rows = state.harvest(s, ann, "main", date="2026-11-15")
    assert rows == ["main\t393d4\tglobal\tg_gui_flag\tbyte\tI\tharvested from GUI 2026-11-15"]


def test_harvest_includes_user_signature_differing_from_table(tmp_path):
    s = state.load_state(_write(tmp_path, "s.tsv", BASE))
    ann = [state.AnnRow("main", 0xFFF90000, "func", "do_thing", "void do_thing(void)", "I", "x", "t:1")]
    rows = state.harvest(s, ann, "main", date="2026-11-15")
    assert "main\tfff90000\tfunc\tdo_thing\tint do_thing(uchar * p)\tI\tharvested from GUI 2026-11-15" in rows


def test_compare_identical_is_ok(tmp_path):
    a = state.load_state(_write(tmp_path, "a.tsv", BASE))
    b = state.load_state(_write(tmp_path, "b.tsv", BASE))
    r = state.compare(a, b)
    assert r.ok and r.differences == []


def test_compare_reports_rename_body_and_missing_type(tmp_path):
    changed = (BASE.replace("reset_entry", "reset_start")
               .replace("fff90000-fff9000f,fff91000-fff91003", "fff90000-fff9000f")
               .replace("type\t\t/vfo_record_t\t\tStructure 1a2b3c4d\t32\n", ""))
    a = state.load_state(_write(tmp_path, "a.tsv", BASE))
    b = state.load_state(_write(tmp_path, "b.tsv", changed))
    r = state.compare(a, b)
    assert not r.ok
    text = "\n".join(r.differences)
    assert "fff80000" in text and "reset_entry" in text and "reset_start" in text
    assert any(d.startswith("func fff90000 body") for d in r.differences)
    assert any("vfo_record_t" in d and "missing" in d for d in r.differences)


def test_compare_ignores_source_type(tmp_path):
    a = state.load_state(_write(tmp_path, "a.tsv", BASE))
    b = state.load_state(_write(tmp_path, "b.tsv", BASE.replace("USER_DEFINED", "IMPORTED")))
    assert state.compare(a, b).ok


def test_load_annotations(tmp_path):
    t = _write(tmp_path, "main_x.tsv",
               "program\taddress\tkind\tname\ttype\tconfidence\tcomment\n"
               "# a comment\n"
               "main\tfff90000\tfunc\tdo_thing\t\tI\tdoes\n")
    rows = state.load_annotations([t])
    assert rows == [state.AnnRow("main", 0xFFF90000, "func", "do_thing", "", "I", "does", "main_x.tsv:3")]


EXTRA = "".join(
    "\t".join(r) + "\n"
    for r in [
        ("label", "ffe3d96c", "int_vect_000", "ANALYSIS", "", "primary"),
        ("label", "ffe3d970", "int_vect_001", "USER_DEFINED", "", "primary"),
        ("label", "fff83000", "ptr_table_FFF83000", "ANALYSIS", "", "primary"),
        ("label", "ffff9f7c", "exc_vect_01", "ANALYSIS", "", "primary"),
        ("label", "00030238", "g_wx_rec_a", "USER_DEFINED", "", "primary"),
        ("label", "fff86b00", "freq_bcd_cmp::loop", "USER_DEFINED", "", "primary"),
    ]
)


def test_harvest_skips_tool_and_relabel_names(tmp_path):
    s = state.load_state(_write(tmp_path, "s.tsv", BASE + EXTRA))
    spec = _write(tmp_path, "main_types.spec", "relabel 00030238 g_special_rec_a g_wx_rec_a\n")
    rows = state.harvest(s, [], "main", date="d", relabels=state.spec_relabels([spec]))
    names = [r.split("\t")[3] for r in rows]
    assert "g_gui_flag" in names
    assert "int_vect_001" in names  # a USER_DEFINED name is GUI work, whatever it looks like
    assert not {"int_vect_000", "exc_vect_01", "ptr_table_FFF83000", "g_wx_rec_a"} & set(names)


def test_harvest_writes_function_local_labels_as_local_rows(tmp_path):
    s = state.load_state(_write(tmp_path, "s.tsv", BASE + EXTRA))
    rows = state.harvest(s, [], "main", date="d")
    assert "main\tfff86b00\tlocal\tloop\t\tI\tharvested from GUI d (in freq_bcd_cmp)" in rows
    ann = [state.AnnRow("main", 0xFFF86B00, "local", "loop", "", "I", "x", "t:1")]
    assert not any("\tlocal\t" in r for r in state.harvest(s, ann, "main", date="d"))


def test_harvest_baseline_excludes_what_the_rebuild_reproduces(tmp_path):
    s = state.load_state(_write(tmp_path, "s.tsv", BASE))
    base = state.load_state(_write(tmp_path, "b.tsv", BASE.replace("USER_DEFINED", "IMPORTED")))
    assert state.harvest(s, [], "main", date="d", baseline=base) == []


def test_compare_ignores_plate_lines_from_the_harvest_table(tmp_path):
    a = state.load_state(_write(tmp_path, "a.tsv", BASE))
    rebuilt = BASE + "plate\t000393d4\t\t\t\t[I] harvested from GUI 2026-11-15 {names/main_gui_harvest.tsv}\n"
    rebuilt = rebuilt.replace("second\\tline", "second\\tline\\n[I] harvested from GUI d {names/main_gui_harvest.tsv}")
    b = state.load_state(_write(tmp_path, "b.tsv", rebuilt))
    r = state.compare(a, b)
    assert r.ok, r.differences
    assert r.ignored == 2


def test_harvest_keeps_type_of_relabel_target(tmp_path):
    extra = "data\t00030238\tg_wx_rec_a\t\tvfo_record_t\t16\n"
    s = state.load_state(_write(tmp_path, "s.tsv", BASE + EXTRA + extra))
    spec = _write(tmp_path, "main_types.spec", "relabel 00030238 g_special_rec_a g_wx_rec_a\n")
    rows = state.harvest(s, [], "main", date="d", relabels=state.spec_relabels([spec]))
    assert "main\t30238\tglobal\tg_wx_rec_a\tvfo_record_t\tI\tharvested from GUI d" in rows


def test_load_state_comment_rows(tmp_path):
    s = state.load_state(_write(tmp_path, "s.tsv", HEADER + "comment\tfff80010\t\t\teol\tsets ISP\\nto 0x4410\n"))
    assert s["comment"]["fff80010/eol"].extra == "sets ISP\nto 0x4410"


def test_harvest_comments_need_baseline(tmp_path):
    s = state.load_state(_write(tmp_path, "s.tsv", HEADER + "comment\tfff80010\t\t\teol\tsets ISP\n"))
    skipped = []
    rows = state.harvest(s, [], "main", date="d", skipped=skipped)
    assert not [r for r in rows if "\tcomment\t" in r]
    assert len(skipped) == 1 and "--baseline" in skipped[0]


def test_harvest_comments_against_baseline(tmp_path):
    analyzer = "comment\tffff9fc8\t\t\teol\tPrivileged instruction exception\n"
    base = state.load_state(_write(tmp_path, "b.tsv", HEADER + analyzer +
                                   "plate\tfff80000\t\t\t\t[C] reset {names/main_core.tsv}\n"))
    s = state.load_state(_write(tmp_path, "s.tsv", HEADER + analyzer +
                                "comment\tfff80010\t\t\teol\tsets ISP\n"
                                "plate\tfff80000\t\t\t\t[C] reset {names/main_core.tsv}\\ncheck stack size\n"))
    rows = [r for r in state.harvest(s, [], "main", date="d", baseline=base) if "\tcomment\t" in r]
    assert rows == ["main\tfff80000\tcomment\t\tplate\tI\tcheck stack size",
                    "main\tfff80010\tcomment\t\teol\tI\tsets ISP"]


# --- harvest-types -----------------------------------------------------------------------------------------------

import json  # noqa: E402


def _layout(path, cls, size, members=(), values=(), desc=""):
    lay = {"class": cls, "size": size, "pack": False, "desc": desc,
           "members": [{"off": o, "len": n, "type": t, "dname": d, "name": f, "cmt": c, "bits": None}
                       for o, n, t, d, f, c in members],
           "values": [{"name": n, "value": v, "cmt": c} for n, v, c in values]}
    return f"layout\t\t{path}\t\t\t{json.dumps(lay)}\n"


PMG = _layout("/pmg_entry_t", "Structure", 4, [(0, 2, "/word", "word", "mem_idx", ""),
                                                (2, 2, "/word", "word", "flags", "link flags")])


def test_harvest_types_new_struct(tmp_path):
    s = state.load_state(_write(tmp_path, "s.tsv", HEADER + PMG))
    b = state.load_state(_write(tmp_path, "b.tsv", HEADER))
    out = state.harvest_types(s, b, "main", date="d")
    i = out.index("struct pmg_entry_t 4  harvested from GUI d")
    assert out[i + 1].split() == ["0x00", "word", "mem_idx", "I", "harvested", "from", "GUI", "d"]
    assert out[i + 2].split() == ["0x02", "word", "flags", "I", "link", "flags"]


def test_harvest_types_dependency_order(tmp_path):
    rec = _layout("/rec_t", "Structure", 1, [(0, 1, "/mode_t", "mode_t", "mode", "")])
    mode = _layout("/mode_t", "Enum", 1, values=[("MODE_A", 1, "a")])
    s = state.load_state(_write(tmp_path, "s.tsv", HEADER + rec + mode))
    out = state.harvest_types(s, state.load_state(_write(tmp_path, "b.tsv", HEADER)), "main", date="d")
    assert out.index("enum mode_t 1  harvested from GUI d") < out.index("struct rec_t 1  harvested from GUI d")
    assert "  MODE_A 0x01 I  a" in out


def test_harvest_types_retype_unlabelled(tmp_path):
    s = state.load_state(_write(tmp_path, "s.tsv", HEADER + PMG + "data\t0003a000\t\t\tpmg_entry_t\t4\n"))
    b = state.load_state(_write(tmp_path, "b.tsv", HEADER + "data\t0003a000\t\t\tundefined4\t4\n"))
    out = state.harvest_types(s, b, "main", date="d")
    i = out.index("retype 0003a000 pmg_entry_t 4")
    assert out[i - 1].startswith("#") and "undefined4" in out[i - 1]


def test_harvest_types_removed(tmp_path):
    s = state.load_state(_write(tmp_path, "s.tsv", HEADER))
    b = state.load_state(_write(tmp_path, "b.tsv", HEADER + PMG))
    out = state.harvest_types(s, b, "main", date="d")
    assert [x for x in out if "pmg_entry_t" in x] == ["# removed in the GUI: /pmg_entry_t"]


def test_harvest_types_changed_is_reported(tmp_path):
    s = state.load_state(_write(tmp_path, "s.tsv", HEADER + PMG.replace('"flags"', '"link"')))
    b = state.load_state(_write(tmp_path, "b.tsv", HEADER + PMG))
    skipped = []
    out = state.harvest_types(s, b, "main", date="d", skipped=skipped)
    assert any(x.startswith("# changed: /pmg_entry_t") for x in out)
    assert not any(x.startswith("struct ") for x in out)
    assert len(skipped) == 1 and "/pmg_entry_t" in skipped[0]


# --- harvest-types --rewrite (option C: rewrite the defining block in place) ------------------------------------

VMB = """# header comment kept
struct mb_bandplan_ent_t 4  AUTO-step band-plan entry (g_bandplan_step_tbl, vfo_auto_step_lookup)
  0x00 bcd_freq_t  edge  C  upper edge of the segment
  0x03 tune_step_t step  C  step used below/at the edge

struct mb_ars_ent_t 6  ARS repeater sub-band edge (g_ars_shift_tbl, ars_auto_shift_lookup), used in lo/hi pairs
  0x00 bcd_freq_t      edge        C
  0x03 mb_ars_flags_t  flags       C
  0x04 ushort          offset_50k  C  BE repeater offset in 50 kHz units, copied to record +0xC
"""
VMC = """struct mc_dtmf_pair_t 4  DTMF tone pair in Hz (g_dtmf_freq_tbl, snd_dtmf_tone_on)
  0x00 ushort col_hz C  1209/1336/1477/1633
  0x02 ushort row_hz C  697/770/852/941

struct mc_pr_win_t 8  PR FREQ / pager decoder window (g_pr_freq_win_tbl, tone_setup_band)
  0x00 ushort win_lo      C  -> g_tone_dec_a.win_lo
  0x02 ushort win_hi      C  -> win_hi
"""
TYP = """enum work_hold_flags_t 1  vfo_working_t +0xC
  WK_HOLD           0x01 I  dual-watch/scan hold (scan_evt_end_*, txrx_ptt_home_transition)
  WORK_HOLD_FLAGS_NONE    0x00 C  no bit set
"""


def _m(off, n, t, f, c):
    return (off, n, "/" + t, t, f, c)


BANDPLAN = [_m(0, 3, "bcd_freq_t", "edge", "[C] upper edge of the segment"),
            _m(3, 1, "tune_step_t", "step", "[C] step used below/at the edge")]
ARS = [_m(0, 3, "bcd_freq_t", "edge", "[C]"), _m(3, 1, "mb_ars_flags_t", "flags", "[C]"),
       _m(4, 2, "ushort", "offset_50k", "[C] BE repeater offset in 50 kHz units, copied to record +0xC")]
DTMF = [_m(0, 2, "ushort", "col_hz", "[C] 1209/1336/1477/1633"), _m(2, 2, "ushort", "row_hz", "[C] 697/770/852/941")]
PRWIN = [_m(0, 2, "ushort", "win_lo", "[C] -> g_tone_dec_a.win_lo"), _m(2, 2, "ushort", "win_hi", "[C] -> win_hi")]
HOLD = [("WK_HOLD", 1, "[I] dual-watch/scan hold (scan_evt_end_*, txrx_ptt_home_transition)"),
        ("WORK_HOLD_FLAGS_NONE", 0, "[C] no bit set")]
DESC = {"/mb_bandplan_ent_t": "AUTO-step band-plan entry (g_bandplan_step_tbl, vfo_auto_step_lookup)",
        "/mb_ars_ent_t": "ARS repeater sub-band edge (g_ars_shift_tbl, ars_auto_shift_lookup), used in lo/hi pairs",
        "/mc_dtmf_pair_t": "DTMF tone pair in Hz (g_dtmf_freq_tbl, snd_dtmf_tone_on)",
        "/mc_pr_win_t": "PR FREQ / pager decoder window (g_pr_freq_win_tbl, tone_setup_band)",
        "/work_hold_flags_t": "vfo_working_t +0xC"}


def _types(bandplan=BANDPLAN, ars=ARS, ars_size=6, dtmf=DTMF, prwin=PRWIN, prwin_size=8, hold=HOLD, extra=""):
    return HEADER + extra + "".join([
        _layout("/mb_bandplan_ent_t", "Structure", 4, bandplan, desc=DESC["/mb_bandplan_ent_t"]),
        _layout("/mb_ars_ent_t", "Structure", ars_size, ars, desc=DESC["/mb_ars_ent_t"]),
        _layout("/mc_dtmf_pair_t", "Structure", 4, dtmf, desc=DESC["/mc_dtmf_pair_t"]),
        _layout("/mc_pr_win_t", "Structure", prwin_size, prwin, desc=DESC["/mc_pr_win_t"]),
        _layout("/work_hold_flags_t", "Enum", 1, values=hold, desc=DESC["/work_hold_flags_t"])])


def _specs(tmp_path):
    d = tmp_path / "ann"
    d.mkdir(exist_ok=True)
    return [_write(d, "main_types.spec", TYP), _write(d, "main_vMB.spec", VMB), _write(d, "main_vMC.spec", VMC)]


def _rewrite(tmp_path, **edits):
    specs = _specs(tmp_path)
    base = state.load_state(_write(tmp_path, "b.tsv", _types()))
    s = state.load_state(_write(tmp_path, "s.tsv", _types(**edits)))
    notes = []
    files = state.rewrite_types(s, base, specs, date="d", notes=notes)
    return {p.name: txt for p, txt in files.items()}, notes


def test_rewrite_unchanged_touches_nothing(tmp_path):
    files, notes = _rewrite(tmp_path)
    assert files == {} and notes == []


def test_rewrite_renamed_member_changes_only_its_line(tmp_path):
    files, _ = _rewrite(tmp_path, bandplan=[BANDPLAN[0], _m(3, 1, "tune_step_t", "step_code",
                                                              "[C] step used below/at the edge")])
    new = files["main_vMB.spec"].splitlines()
    old = VMB.splitlines()
    assert [i for i, (a, b) in enumerate(zip(old, new)) if a != b] == [3]
    assert new[3].split() == ["0x03", "tune_step_t", "step_code", "C", "step", "used", "below/at", "the", "edge"]


def test_rewrite_retyped_member(tmp_path):
    files, _ = _rewrite(tmp_path, dtmf=[_m(0, 2, "short", "col_hz", "[C] 1209/1336/1477/1633"), DTMF[1]])
    new = files["main_vMC.spec"].splitlines()
    assert new[1].split()[:4] == ["0x00", "short", "col_hz", "C"]
    assert new[2] == "  0x02 ushort row_hz C  697/770/852/941"


def test_rewrite_inserted_member_shifts_and_resizes(tmp_path):
    ars = [ARS[0], _m(3, 1, "byte", "region", "inserted in the GUI"), _m(4, 1, "mb_ars_flags_t", "flags", "[C]"),
           _m(5, 2, "ushort", "offset_50k", ARS[2][5])]
    files, notes = _rewrite(tmp_path, ars=ars, ars_size=7,
                            extra="data\t000fff00\tg_ars_shift_tbl\t\tmb_ars_ent_t[4]\t28\n")
    new = files["main_vMB.spec"].splitlines()
    i = new.index(next(x for x in new if x.startswith("struct mb_ars_ent_t")))
    assert new[i].startswith("struct mb_ars_ent_t 7  ARS repeater")
    assert [x.split()[:4] for x in new[i + 1:i + 5]] == [["0x00", "bcd_freq_t", "edge", "C"],
                                                         ["0x03", "byte", "region", "I"],
                                                         ["0x04", "mb_ars_flags_t", "flags", "C"],
                                                         ["0x05", "ushort", "offset_50k", "C"]]
    assert new[i + 1] == VMB.splitlines()[6]  # unchanged member kept byte for byte
    assert new[i + 2].split(None, 4)[4] == "inserted in the GUI"
    assert any("FTM150RangeAudit" in n and "fff00" in n for n in notes)


def test_rewrite_resized_struct_keeps_members(tmp_path):
    files, _ = _rewrite(tmp_path, prwin_size=12)
    new = files["main_vMC.spec"].splitlines()
    assert new[4] == "struct mc_pr_win_t 12  PR FREQ / pager decoder window (g_pr_freq_win_tbl, tone_setup_band)"
    assert new[5:] == VMC.splitlines()[5:]


def test_rewrite_enum_value_added(tmp_path):
    files, _ = _rewrite(tmp_path, hold=HOLD + [("WK_HOLD_TEST", 0x40, "added in the GUI")])
    new = files["main_types.spec"].splitlines()
    assert new[:3] == TYP.splitlines()
    assert new[3].split() == ["WK_HOLD_TEST", "0x40", "I", "added", "in", "the", "GUI"]


def test_rewrite_uses_last_definition_and_reports_setfield(tmp_path):
    specs = _specs(tmp_path)
    late = _write(tmp_path / "ann", "main_gui_types.spec", "struct mc_dtmf_pair_t 4  late copy\n"
                  "  0x00 ushort col_hz C  1209/1336/1477/1633\n  0x02 ushort row_hz C  697/770/852/941\n"
                  "setfield mc_dtmf_pair_t 0x02 ushort row_hz C  x\n")
    base = state.load_state(_write(tmp_path, "b.tsv", _types()))
    s = state.load_state(_write(tmp_path, "s.tsv", _types(dtmf=[_m(0, 2, "short", "col_hz", DTMF[0][5]), DTMF[1]])))
    notes = []
    files = state.rewrite_types(s, base, specs + [late], date="d", notes=notes)
    assert [p.name for p in files] == ["main_gui_types.spec"]
    assert any("setfield" in n and "mc_dtmf_pair_t" in n for n in notes)


def test_rewrite_aligns_new_lines_with_the_block(tmp_path):
    ars = [ARS[0], _m(3, 1, "byte", "region", "inserted in the GUI"), _m(4, 1, "mb_ars_flags_t", "flags", "[C]"),
           _m(5, 2, "ushort", "offset_50k", ARS[2][5])]
    files, _ = _rewrite(tmp_path, ars=ars, ars_size=7)
    new = files["main_vMB.spec"].splitlines()
    kept = new.index(VMB.splitlines()[6])
    cols = lambda ln: [m.start() for m in re.finditer(r"\S+", ln)][1:4]  # noqa: E731
    for ln in new[kept + 1:kept + 4]:
        assert cols(ln) == cols(new[kept]), (ln, new[kept])


def test_rewrite_block_with_blank_line_between_members(tmp_path):
    """FTM150ApplyTypes keeps a type open across blank and `#` lines, so the rewrite must see the whole block."""
    spec = _write(tmp_path, "x.spec", "struct foo_t 8  foo\n  0x00 uint a C  first\n\n# note\n  0x04 uint b C  second\n"
                                       "\nstruct bar_t 1  bar\n  0x00 byte z C  z\n")
    mem = lambda b: [_m(0, 4, "uint", "a", "[C] first"), _m(4, 4, "uint", b, "[C] second")]  # noqa: E731
    base = state.load_state(_write(tmp_path, "b.tsv", HEADER + _layout("/foo_t", "Structure", 8, mem("b"), desc="foo")))
    s = state.load_state(_write(tmp_path, "s.tsv", HEADER + _layout("/foo_t", "Structure", 8, mem("b2"), desc="foo")))
    new = state.rewrite_types(s, base, [spec], date="d")[spec]
    members = [ln.split()[2] for ln in new.splitlines() if ln.startswith("  0x")]
    assert members == ["a", "b2", "z"]
    assert "struct bar_t 1  bar" in new and "# note" in new


def test_rewrite_block_without_confidence_columns(tmp_path):
    """main_gui_types.spec writes members as `<off> <type> <field>` and enum values as `<NAME> <value>`."""
    spec = _write(tmp_path, "g.spec", "struct vreg_words_t 4  GUI type: two words\n  0x00 ushort hi16\n  0x02 ushort lo16\n\n"
                                       "enum sql_mode_word_t 2  GUI type: squelch\n  SQL_WORD_OFF          0x0\n"
                                       "  SQL_WORD_DCS_ENC      0x20\n")
    words = lambda lo: [_m(0, 2, "ushort", "hi16", ""), _m(2, 2, "ushort", lo, "")]  # noqa: E731
    sql = [("SQL_WORD_OFF", 0, ""), ("SQL_WORD_DCS_ENC", 0x20, "")]
    def st(lo, vals):
        return HEADER + _layout("/vreg_words_t", "Structure", 4, words(lo), desc="GUI type: two words") + \
            _layout("/sql_mode_word_t", "Enum", 2, values=vals, desc="GUI type: squelch")
    base = state.load_state(_write(tmp_path, "b.tsv", st("lo16", sql)))
    s = state.load_state(_write(tmp_path, "s.tsv", st("low", sql + [("SQL_WORD_NEW", 0x40, "")])))
    new = state.rewrite_types(s, base, [spec], date="d")[spec].splitlines()
    assert new[1] == "  0x00 ushort hi16"
    assert new[2].split() == ["0x02", "ushort", "low"]
    assert new[5:7] == ["  SQL_WORD_OFF          0x0", "  SQL_WORD_DCS_ENC      0x20"]
    assert new[7].split() == ["SQL_WORD_NEW", "0x0040"]
