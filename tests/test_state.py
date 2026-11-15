"""Tests for tools/state.py on small hand-written FTM150ExportState dumps."""

import importlib.util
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
    assert set(s) == {"func", "label", "data", "plate", "type"}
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
        ("label", "ffe3d96c", "int_vect_000", "USER_DEFINED", "", "primary"),
        ("label", "fff83000", "ptr_table_FFF83000", "USER_DEFINED", "", "primary"),
        ("label", "ffff9f7c", "exc_vect_01", "USER_DEFINED", "", "primary"),
        ("label", "00030238", "g_wx_rec_a", "USER_DEFINED", "", "primary"),
        ("label", "fff86b00", "freq_bcd_cmp::loop", "USER_DEFINED", "", "primary"),
    ]
)


def test_harvest_skips_seed_and_relabel_names(tmp_path):
    s = state.load_state(_write(tmp_path, "s.tsv", BASE + EXTRA))
    spec = _write(tmp_path, "main_types.spec", "relabel 00030238 g_special_rec_a g_wx_rec_a\n")
    rows = state.harvest(s, [], "main", date="d", relabels=state.spec_relabels([spec]))
    names = [r.split("\t")[3] for r in rows]
    assert "g_gui_flag" in names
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
