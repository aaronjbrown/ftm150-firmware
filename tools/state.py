#!/usr/bin/env python3
"""Work with FTM150ExportState.java dumps: function lists, the GUI harvest and the equivalence comparison.

    state.py functions STATE.tsv [-o OUT]                      annotations/<prog>/functions.tsv from a dump
    state.py harvest STATE.tsv --program P [--date D] [--baseline REBUILT.tsv] [--skipped OUT] [-o OUT] [TSV ...]
                                                              SPEC.md rows for USER_DEFINED items the tables lack
                                                              (default tables: annotations/<prog>/*.tsv)
    state.py compare REF.tsv OTHER.tsv                         differences between two dumps; exit 1 if any

A dump has the header `kind address name source type_or_signature extra` and one row per item:
  func   entry, name, "<name source>|<signature source>", prototype, body "start-end[,start-end...]"
  label  address, name, source, "", "primary" or ""
  data   address, primary name, "", data type, length
  plate  address, "", "", "", comment text with \\t \\n \\\\ escaped
  type   "", category path + name, "", "<class> <layout hash>", size
"""

from __future__ import annotations

import argparse
import datetime
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parent.parent
KINDS = ("func", "label", "data", "plate", "type")


class Row(NamedTuple):
    kind: str
    address: str
    name: str
    source: str
    type: str
    extra: str


class AnnRow(NamedTuple):
    program: str
    address: int
    kind: str
    name: str
    type: str
    confidence: str
    comment: str
    where: str


def _unescape(s: str) -> str:
    out, i = [], 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s):
            nxt = s[i + 1]
            out.append({"t": "\t", "n": "\n", "\\": "\\", "r": "\r"}.get(nxt, "\\" + nxt))
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _addr(s: str) -> str:
    """Normalise an address to lowercase hex without 0x or leading zeros (the names-table spelling)."""
    s = s.strip().lower()
    if ":" in s:
        s = s.split(":", 1)[1]
    return format(int(s.removeprefix("0x"), 16), "x") if s else ""


def key_of(r: Row) -> str:
    if r.kind == "type":
        return r.name
    if r.kind == "label":
        return f"{r.address} {r.name}"
    return r.address


def load_state(path) -> dict[str, dict[str, Row]]:
    out: dict[str, dict[str, Row]] = {k: {} for k in KINDS}
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f):
            line = line.rstrip("\n")
            if n == 0 and line.startswith("kind\t") or not line:
                continue
            c = line.split("\t")
            if len(c) != 6:
                raise ValueError(f"{path}:{n + 1}: expected 6 columns, got {len(c)}")
            kind, addr, name, source, typ, extra = c
            if kind == "plate":
                extra = _unescape(extra)
            r = Row(kind, _addr(addr) if addr else "", name, source, typ, extra)
            out.setdefault(kind, {})[key_of(r)] = r
    return out


def _ranges(body: str) -> list[tuple[int, int]]:
    out = []
    for part in body.split(","):
        if part:
            a, b = part.split("-")
            out.append((int(a, 16), int(b, 16)))
    return out


def functions_tsv(state) -> str:
    lines = ["entry\tname\tsize\tbody"]
    for r in sorted(state["func"].values(), key=lambda r: int(r.address, 16)):
        size = sum(b - a + 1 for a, b in _ranges(r.extra))
        lines.append(f"{r.address}\t{r.name}\t{size}\t{r.extra}")
    return "\n".join(lines) + "\n"


# --- annotations and harvest -----------------------------------------------------------------------------------


def load_annotations(paths) -> list[AnnRow]:
    rows = []
    for p in paths:
        p = Path(p)
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip() or line.startswith("#") or line.startswith("program\t"):
                continue
            c = line.split("\t")
            if len(c) < 7:
                continue
            try:
                a = int(c[1].strip().removeprefix("0x"), 16)
            except ValueError:
                continue
            rows.append(AnnRow(c[0].strip(), a, c[2].strip(), c[3].strip(), c[4].strip(), c[5].strip(),
                               c[6].strip(), f"{p.name}:{n}"))
    return rows


def norm_proto(s: str) -> str:
    """Prototype text for comparison: whitespace around * , ( ) removed, runs of spaces collapsed, no `;`."""
    s = s.strip().removesuffix(";").strip()
    s = re.sub(r"\s*([*,()])\s*", r"\1", s)
    return re.sub(r"\s+", " ", s)


def _sources(r: Row) -> tuple[str, str]:
    name_src, _, sig_src = r.source.partition("|")
    return name_src, sig_src


IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

# Names the seed scripts create themselves (as USER_DEFINED labels): a clean rebuild reproduces them.
SEED_NAMES = re.compile(r"^(int_vect_\d{3}|exc_vect_\d{2,3}|ptr_table_[0-9A-F]{8}|reset_entry|image_reset_ptr"
                        r"|image_checksum)$")


def spec_relabels(paths) -> set[tuple[int, str]]:
    """(address, new name) of every `relabel ADDR OLD NEW` line in the type specs (FTM150ApplyTypes writes these)."""
    out = set()
    for p in paths:
        for line in Path(p).read_text(encoding="utf-8").splitlines():
            t = line.split()
            if len(t) >= 4 and t[0] == "relabel":
                out.add((int(t[1].removeprefix("0x"), 16), t[3]))
    return out


def harvest(state, annotation_rows, program: str = "main", date: str | None = None, *,
            relabels: set[tuple[int, str]] | None = None, baseline=None, skipped: list[str] | None = None) -> list[str]:
    """SPEC.md rows for USER_DEFINED items (GUI work) not already equal to an annotation row.

    Also left out: names the seed scripts or the type specs' `relabel` lines produce, and with `baseline` (the state
    of a clean rebuild without any harvest table) everything that rebuild already reproduces. A function-local
    label (`function::label`) becomes a `local` row; anything that cannot be a row is appended to `skipped`.
    """
    date = date or datetime.date.today().isoformat()
    cmt = f"harvested from GUI {date}"
    relabels = relabels or set()
    skipped = skipped if skipped is not None else []
    ann = [r for r in annotation_rows if r.program == program and not r.name.startswith("#")]
    by_addr: dict[tuple[int, str], list[AnnRow]] = {}
    for r in ann:
        by_addr.setdefault((r.address, r.kind), []).append(r)
    out = []
    for r in sorted(state["func"].values(), key=lambda r: int(r.address, 16)):
        name_src, sig_src = _sources(r)
        if "USER_DEFINED" not in (name_src, sig_src):
            continue
        rows = by_addr.get((int(r.address, 16), "func"), [])
        b = baseline["func"].get(r.address) if baseline else None
        same_name = (any(a.name == r.name for a in rows) or SEED_NAMES.match(r.name) is not None
                     or (b is not None and b.name == r.name))
        sig = r.type if sig_src == "USER_DEFINED" else ""
        same_sig = (not sig or any(a.type and norm_proto(a.type) == norm_proto(sig) for a in rows)
                    or (b is not None and norm_proto(b.type) == norm_proto(sig)))
        if (name_src != "USER_DEFINED" or same_name) and same_sig:
            continue
        out.append("\t".join([program, r.address, "func", r.name, sig, "I", cmt]))
    for r in sorted(state["label"].values(), key=lambda r: (int(r.address, 16), r.name)):
        if r.source != "USER_DEFINED" or r.address in state["func"]:
            continue
        a_int = int(r.address, 16)
        rows = by_addr.get((a_int, "global"), [])
        if SEED_NAMES.match(r.name):
            continue
        if "::" in r.name:
            func, _, label = r.name.rpartition("::")
            local_rows = by_addr.get((a_int, "local"), [])
            if any(a.name == label for a in local_rows) or (baseline and key_of(r) in baseline["label"]):
                continue
            if "::" in func or not IDENT.match(label):
                skipped.append(f"{r.address}\t{r.name}\tnested or unusual namespace")
                continue
            out.append("\t".join([program, r.address, "local", label, "", "I", f"{cmt} (in {func})"]))
            continue
        name_needed = not (any(a.name == r.name for a in rows) or (a_int, r.name) in relabels
                           or (baseline and key_of(r) in baseline["label"]))
        d = state["data"].get(r.address)
        typ = d.type if d is not None and not any(a.type for a in rows) else ""
        if typ and baseline and baseline["data"].get(r.address) is not None and baseline["data"][r.address].type == typ:
            typ = ""
        if typ and not name_needed and any(a.name == r.name for a in rows):
            typ = ""  # the table row owns this item; it chose to leave the type out
        if name_needed or typ:
            out.append("\t".join([program, r.address, "global", r.name, typ, "I", cmt]))
    return out


# --- compare ---------------------------------------------------------------------------------------------------


@dataclass
class Report:
    differences: list[str] = field(default_factory=list)
    counts: dict[str, int] = field(default_factory=dict)
    ignored: int = 0  # plate lines written from a GUI harvest table (the reference holds that item without a plate)

    @property
    def ok(self) -> bool:
        return not self.differences

    def add(self, category: str, text: str) -> None:
        self.differences.append(text)
        self.counts[category] = self.counts.get(category, 0) + 1

    def summary(self) -> list[str]:
        out = [f"# {k}: {v}" for k, v in sorted(self.counts.items())]
        if self.ignored:
            out.append(f"# ignored: {self.ignored} plate lines from *_gui_* harvest tables")
        return out


HARVEST_TAG = re.compile(r"\{names/[a-z]+_gui_[^}]*\}$")


def _strip_harvest(plates: dict[str, Row]) -> tuple[dict[str, Row], int]:
    """Drop plate-comment lines that FTM150ApplyNames wrote from a GUI harvest table; drop plates left empty."""
    out, n = {}, 0
    for k, r in plates.items():
        lines = r.extra.split("\n")
        keep = [x for x in lines if not HARVEST_TAG.search(x)]
        n += len(lines) - len(keep)
        if keep:
            out[k] = r._replace(extra="\n".join(keep))
    return out, n


# Fields compared per kind (source types are not compared: rebuilt names are IMPORTED, GUI names USER_DEFINED).
FIELDS = {"func": ("name", "type", "extra"), "label": (), "data": ("type", "extra"), "plate": ("extra",),
          "type": ("type", "extra")}


def _field_label(kind: str, f: str) -> str:
    if kind == "func":
        return {"name": "name", "type": "signature", "extra": "body"}[f]
    if kind == "data":
        return {"type": "type", "extra": "length"}[f]
    if kind == "plate":
        return "text"
    return {"type": "layout", "extra": "size"}[f]


def compare(a_state, b_state) -> Report:
    """Differences of b (e.g. a rebuild) against a (the reference)."""
    rep = Report()
    for kind in KINDS:
        a, b = a_state.get(kind, {}), b_state.get(kind, {})
        if kind == "plate":
            b, rep.ignored = _strip_harvest(b)
        for k in sorted(a.keys() - b.keys()):
            r = a[k]
            rep.add(f"{kind} missing", f"{kind} {k} missing in rebuild ({_desc(r)})")
        for k in sorted(b.keys() - a.keys()):
            r = b[k]
            rep.add(f"{kind} extra", f"{kind} {k} extra in rebuild ({_desc(r)})")
        for k in sorted(a.keys() & b.keys()):
            ra, rb = a[k], b[k]
            for f in FIELDS[kind]:
                va, vb = getattr(ra, f), getattr(rb, f)
                if kind == "func" and f == "type":
                    va, vb = norm_proto(va), norm_proto(vb)
                if va != vb:
                    lab = _field_label(kind, f)
                    rep.add(f"{kind} {lab}", f"{kind} {k} {lab}: {_short(va)} -> {_short(vb)}")
    return rep


def _short(s: str, n: int = 160) -> str:
    s = s.replace("\n", "\\n").replace("\t", "\\t")
    return s if len(s) <= n else s[: n - 3] + "..."


def _desc(r: Row) -> str:
    if r.kind == "plate":
        return _short(r.extra, 80)
    return " ".join(x for x in (r.name, r.type, r.extra) if x)[:160]


# --- CLI -------------------------------------------------------------------------------------------------------


def _write(text: str, out: str | None) -> None:
    if out:
        Path(out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("functions")
    f.add_argument("state")
    f.add_argument("-o", "--out")
    h = sub.add_parser("harvest")
    h.add_argument("state")
    h.add_argument("--program", required=True, choices=("main", "sub"))
    h.add_argument("--date")
    h.add_argument("-o", "--out")
    h.add_argument("--baseline", help="state of a clean rebuild without the harvest table")
    h.add_argument("--skipped", help="write the items that cannot become table rows here")
    h.add_argument("tables", nargs="*")
    c = sub.add_parser("compare")
    c.add_argument("ref")
    c.add_argument("other")
    a = ap.parse_args(argv)
    if a.cmd == "functions":
        _write(functions_tsv(load_state(a.state)), a.out)
        return 0
    if a.cmd == "harvest":
        tables = a.tables or sorted(p for p in (REPO / "annotations" / a.program).glob("*.tsv")
                                    if p.name != "functions.tsv" and "_gui_" not in p.name)
        specs = sorted((REPO / "annotations" / a.program).glob("*.spec"))
        skipped: list[str] = []
        rows = harvest(load_state(a.state), load_annotations(tables), a.program, a.date,
                       relabels=spec_relabels(specs), baseline=load_state(a.baseline) if a.baseline else None,
                       skipped=skipped)
        _write("program\taddress\tkind\tname\ttype\tconfidence\tcomment\n" + "".join(r + "\n" for r in rows), a.out)
        if a.skipped:
            Path(a.skipped).write_text("".join(x + "\n" for x in skipped), encoding="utf-8")
        print(f"harvest {a.program}: {len(rows)} rows, {len(skipped)} skipped", file=sys.stderr)
        return 0
    rep = compare(load_state(a.ref), load_state(a.other))
    for line in rep.summary() + rep.differences:
        print(line)
    print("ok" if rep.ok else f"{len(rep.differences)} differences")
    return 0 if rep.ok else 1


if __name__ == "__main__":
    sys.exit(main())
