#!/usr/bin/env python3
"""Work with FTM150ExportState.java dumps: function lists, the GUI harvest and the equivalence comparison.

    state.py functions STATE.tsv [-o OUT]                      annotations/<prog>/functions.tsv from a dump
    state.py harvest STATE.tsv --program P [--date D] [--baseline REBUILT.tsv] [--skipped OUT] [-o OUT] [TSV ...]
                                                              SPEC.md rows for USER_DEFINED items the tables lack
                                                              (default tables: annotations/<prog>/*.tsv)
    state.py harvest-types STATE.tsv --baseline REBUILT.tsv --program P [--date D] [--skipped OUT] [-o OUT]
                                                              type-spec blocks for types made in the GUI
    state.py compare REF.tsv OTHER.tsv                         differences between two dumps; exit 1 if any

A dump has the header `kind address name source type_or_signature extra` and one row per item:
  func   entry, name, "<name source>|<signature source>", prototype, body "start-end[,start-end...]"
  label  address, name, source, "", "primary" or ""
  data   address, primary name, "", data type, length
  plate  address, "", "", "", comment text with \\t \\n \\\\ escaped
  comment address, "", "", eol|pre|post, comment text escaped as for plate
  type   "", category path + name, "", "<class> <layout hash>", size
  layout "", category path + name, "", "", the layout as JSON (class, size, pack, desc, members, values)
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parent.parent
KINDS = ("func", "label", "data", "plate", "comment", "type", "layout")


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
    if r.kind in ("type", "layout"):
        return r.name
    if r.kind == "label":
        return f"{r.address} {r.name}"
    if r.kind == "comment":
        return f"{r.address}/{r.type}"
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
            if kind in ("plate", "comment"):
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

    Names the seed scripts and the extension's analyzer make are ANALYSIS, so they never count. Also left out:
    names the type specs' `relabel` lines produce, and with `baseline` (the state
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
        same_name = any(a.name == r.name for a in rows) or (b is not None and b.name == r.name)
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
    out += harvest_comments(state, program, baseline, skipped)
    return out


# Plate lines FTM150ApplyNames writes: "[C|I|?] text {names/<table>}".
APPLIED_PLATE_LINE = re.compile(r"^\[[CI?]\] .*\{names/[^}]*\}$")


def _cell(text: str) -> str:
    """Comment text as one TSV cell: line breaks as \\n (FTM150ApplyNames unescapes them), tabs as spaces."""
    return text.replace("\r", "").replace("\n", "\\n").replace("\t", " ")


def harvest_comments(state, program: str, baseline, skipped: list[str]) -> list[str]:
    """`comment` rows for EOL/pre/post comments and plate lines the user added (needs the baseline)."""
    comments, plates = state.get("comment", {}), state.get("plate", {})
    if baseline is None:
        if comments or plates:
            skipped.append("comments\tnot harvested: comments need --baseline (a clean rebuild's state)")
        return []
    rows = []
    for k, r in plates.items():
        old = set(baseline.get("plate", {}).get(k, Row("plate", "", "", "", "", "")).extra.split("\n"))
        for line in r.extra.split("\n"):
            if line.strip() and line not in old and not APPLIED_PLATE_LINE.match(line):
                cells = [program, r.address, "comment", "", "plate", "I", _cell(line)]
                rows.append((int(r.address, 16), 0, "\t".join(cells)))
    order = {"pre": 1, "eol": 2, "post": 3}
    for k, r in comments.items():
        b = baseline.get("comment", {}).get(k)
        if b is None or b.extra != r.extra:
            rows.append((int(r.address, 16), order.get(r.type, 4),
                         "\t".join([program, r.address, "comment", "", r.type, "I", _cell(r.extra)])))
    return [x for _, _, x in sorted(rows)]


# --- harvest-types ---------------------------------------------------------------------------------------------

SPEC_KEYWORD = {"Structure": "struct", "Union": "union", "Enum": "enum"}


def _type_name(path: str) -> str:
    return path.rsplit("/", 1)[-1]


def _spec_type(dname: str) -> str:
    return dname.replace(" ", "")  # spec member types are written without spaces (`void*`)


def _block(lay: dict, path: str, cmt: str, skipped: list[str]) -> list[str] | None:
    kw = SPEC_KEYWORD.get(lay["class"])
    if kw is None:
        skipped.append(f"{path}\t{lay['class']} cannot be written in a type spec")
        return None
    out = [f"{kw} {_type_name(path)} {lay['size']}  {lay.get('desc') or cmt}"]
    if kw == "enum":
        width = 2 * max(1, lay["size"])
        for v in lay["values"]:
            out.append(f"  {v['name']} 0x{v['value'] & ((1 << (8 * lay['size'])) - 1):0{width}X} I  {v['cmt'] or cmt}")
        return out
    for m in lay["members"]:
        if m.get("bits"):
            skipped.append(f"{path}\tbit-field member {m['name']} at +0x{m['off']:X} cannot be written in a type spec")
            return None
        name = m["name"] or f"field_0x{m['off']:x}"
        out.append(f"  0x{m['off']:02X} {_spec_type(m['dname'])} {name} I  {m['cmt'] or cmt}")
    return out


def harvest_types(state, baseline, program: str = "main", date: str | None = None, *,
                  skipped: list[str] | None = None) -> list[str]:
    """Type-spec lines for program types made in the GUI: new enums/structs/unions (dependencies first), `retype`
    lines for unlabelled data that uses them, and `#` lines for removed and changed types. Changed types are only
    reported here; `rewrite_types` (`--rewrite`) edits them in place (docs/workflow.md §5)."""
    date = date or datetime.date.today().isoformat()
    cmt = f"harvested from GUI {date}"
    skipped = skipped if skipped is not None else []
    now = {k: json.loads(r.extra) for k, r in state.get("layout", {}).items()}
    old = {k: json.loads(r.extra) for k, r in baseline.get("layout", {}).items()}
    new = [k for k in sorted(now) if k not in old]
    out = [f"# {program}: types harvested from GUI {date} (tools/state.py harvest-types); review before use"]

    done: set[str] = set()
    def emit(k: str, stack: tuple[str, ...] = ()) -> None:
        if k in done or k in stack:
            return
        for m in now[k].get("members", []):
            dep = m["type"].split("[")[0].rstrip("*").rstrip()
            if dep in now and dep in new:
                emit(dep, stack + (k,))
        done.add(k)
        block = _block(now[k], k, cmt, skipped)
        if block:
            out.extend(block + [""])
    for k in new:
        emit(k)

    names = {_type_name(k) for k in new}
    labelled = {r.address for r in state.get("label", {}).values() if r.source == "USER_DEFINED"}
    for k, d in sorted(state.get("data", {}).items(), key=lambda kv: int(kv[0], 16)):
        if d.type.split("[")[0] not in names or d.address in labelled:
            continue
        b = baseline.get("data", {}).get(k)
        if b is not None and b.type == d.type:
            continue
        out.append(f"# baseline had {b.type if b else 'no data'} at {d.address}")
        out.append(f"retype {int(d.address, 16):08x} {_spec_type(d.type)} {d.extra}")

    for k in sorted(old):
        if k not in now:
            out.append(f"# removed in the GUI: {k}")
    for k in sorted(now):
        if k in old and now[k] != old[k]:
            out.append(f"# changed: {k} (run with --rewrite to edit it where it is defined)")
            skipped.append(f"{k}\tchanged type, not harvested")
    return out


# --- harvest-types --rewrite: changed types, edited where they are defined (docs/workflow.md §5) ---------

HEADER_LINE = re.compile(r"^(enum|struct|union)\s+(\S+)\s+(\S+)\s*(.*)$")
CONF_CMT = re.compile(r"^\[([CI?])\]\s?(.*)$", re.S)


def _norm(s: str) -> str:
    return " ".join(s.split())


def _conf(cmt: str) -> tuple[str, str]:
    """Confidence and text from a Ghidra comment, which FTM150ApplyTypes writes as `[C|I|?] text` (no comment for a
    spec line without a confidence column). Text typed in the GUI without the prefix is `I`."""
    if not (cmt or "").strip():
        return "", ""
    m = CONF_CMT.match(cmt)
    if m:
        return m.group(1), _norm(m.group(2))
    return "I", _norm(cmt)


def spec_files(program: str) -> list[Path]:
    """The type specs of a program, in apply order (annotations/apply-order.toml)."""
    import tomllib
    order = tomllib.loads((REPO / "annotations" / "apply-order.toml").read_text(encoding="utf-8"))
    out: list[Path] = []
    for pat in order[program]["types"]:
        out += sorted((REPO / "annotations").glob(pat))
    return out


def _find_block(lines: list[str], name: str) -> tuple[int, int] | None:
    for i, ln in enumerate(lines):
        m = HEADER_LINE.match(ln)
        if m and m.group(2) == name:
            # Like FTM150ApplyTypes: blank and `#` lines do not close a type; the next top-level line does.
            j = i + 1
            while j < len(lines) and (not lines[j].strip() or lines[j][0].isspace() or lines[j].startswith("#")):
                j += 1
            return i, j
    return None


def _is_member(ln: str) -> bool:
    return bool(ln.strip()) and ln[0].isspace() and not ln.strip().startswith("#")


def _member_key(ln: str):
    t = ln.split(None, 4)
    if len(t) < 3:
        return None
    return (int(t[0], 0), t[1], t[2], t[3] if len(t) > 3 else "", _norm(t[4]) if len(t) > 4 else "")


def _value_key(ln: str):
    t = ln.split(None, 3)
    if len(t) < 2:
        return None
    return (t[0], int(t[1], 0), t[2] if len(t) > 2 else "", _norm(t[3]) if len(t) > 3 else "")


def _columns(body: list[str]) -> list[int]:
    """Start positions of the columns of the block's first member line (to align new lines with it)."""
    for ln in body:
        if ln.strip() and not ln.strip().startswith("#"):
            return [m.start() for m in re.finditer(r"\S+", ln)]
    return []


def _line(*cols: str, comment: str, at: list[int] | None = None) -> str:
    s = ""
    for i, c in enumerate(cols):
        start = at[i] if at and i < len(at) else (2 if i == 0 else len(s) + 1)
        s = s.ljust(max(start, len(s) + 1 if s else start)) + c
    return s + ("  " + comment if comment else "")


def _rewrite_block(lines: list[str], lay: dict, date: str) -> list[str]:
    """The block with its member (or value) lines replaced: unchanged ones verbatim, the rest regenerated. Lines that
    are not members (blank, `#`) keep their order after the members."""
    head, body = lines[0], lines[1:]
    kw, name, size, desc = HEADER_LINE.match(head).groups()
    if int(size, 0) != lay["size"] or _norm(desc) != _norm(lay.get("desc") or desc):
        head = f"{kw} {name} {lay['size']}  {lay.get('desc') or desc}"
    members = [ln for ln in body if _is_member(ln)]
    rest = [ln for ln in body if not _is_member(ln)]
    at = _columns(members)
    keyf = _value_key if kw == "enum" else _member_key
    has_conf = any((k := keyf(ln)) is not None and k[-2] for ln in members)

    def gen(cols: list[str], conf: str, text: str) -> str:
        if not conf and has_conf:  # a new member without a comment, in a block that writes confidences
            conf, text = "I", f"harvested from GUI {date}"
        return _line(*cols, *([conf] if conf else []), comment=text, at=at)

    out = [head]
    if kw == "enum":
        width = 2 * max(1, lay["size"])
        mask = (1 << (8 * lay["size"])) - 1
        now = {v["name"]: (v["name"], v["value"] & mask) + _conf(v["cmt"]) for v in lay["values"]}
        seen = set()
        for ln in members:
            k = _value_key(ln)
            if k is None or k[0] not in now or k[0] in seen:
                continue
            seen.add(k[0])
            n = now[k[0]]
            out.append(ln if (k[0], k[1] & mask, k[2], k[3]) == n else gen([n[0], f"0x{n[1]:0{width}X}"], n[2], n[3]))
        for v in lay["values"]:
            if v["name"] not in seen:
                n = now[v["name"]]
                out.append(gen([n[0], f"0x{n[1]:0{width}X}"], n[2], n[3]))
    else:
        old = {}
        for ln in members:
            k = _member_key(ln)
            if k is not None:
                old.setdefault(k, ln)
        for m in sorted(lay["members"], key=lambda m: m["off"]):
            conf, text = _conf(m["cmt"])
            k = (m["off"], _spec_type(m["dname"]), m["name"] or f"field_0x{m['off']:x}", conf, text)
            out.append(old.get(k) or gen([f"0x{k[0]:02X}", k[1], k[2]], conf, text))
    return out + rest


def rewrite_types(state, baseline, spec_paths, date: str | None = None, *,
                  notes: list[str] | None = None) -> dict[Path, str]:
    """New text of each spec file whose type definitions the GUI changed, keyed by path. Each changed type is edited
    in the last spec (in apply order) that defines it; unchanged member and value lines are kept byte for byte."""
    date = date or datetime.date.today().isoformat()
    notes = notes if notes is not None else []
    now = {k: json.loads(r.extra) for k, r in state.get("layout", {}).items()}
    old = {k: json.loads(r.extra) for k, r in baseline.get("layout", {}).items()}
    texts = {Path(p): Path(p).read_text(encoding="utf-8") for p in spec_paths}
    lines = {p: t.splitlines() for p, t in texts.items()}
    for k in sorted(x for x in now if x in old and now[x] != old[x]):
        name, lay = _type_name(k), now[k]
        if any(m.get("bits") for m in lay.get("members", [])) or lay["class"] not in SPEC_KEYWORD:
            notes.append(f"{k}: not rewritten (bit-field or {lay['class']} has no type-spec form)")
            continue
        where = [p for p in lines if _find_block(lines[p], name)]
        if not where:
            notes.append(f"{k}: changed, but no type spec defines it")
            continue
        p = where[-1]
        i, j = _find_block(lines[p], name)
        lines[p][i:j] = _rewrite_block(lines[p][i:j], lay, date)
        for q in lines:
            for ln in lines[q]:
                if ln.startswith(f"setfield {name} "):
                    notes.append(f"{k}: {q.name} has `{ln.strip()}`, which overrides the rewritten block; check it")
        if lay["size"] != old[k]["size"]:
            for d in state.get("data", {}).values():
                if d.type.split("[")[0] == name:
                    notes.append(f"{k}: size {old[k]['size']} -> {lay['size']}; check {d.address} {d.type} "
                                 "with FTM150RangeAudit before rebuilding")
    out = {}
    for p, ls in lines.items():
        new = "\n".join(ls) + ("\n" if texts[p].endswith("\n") else "")
        if new != texts[p]:
            out[p] = new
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
          "comment": ("extra",), "type": ("type", "extra"), "layout": ("extra",)}


def _field_label(kind: str, f: str) -> str:
    if kind == "func":
        return {"name": "name", "type": "signature", "extra": "body"}[f]
    if kind == "data":
        return {"type": "type", "extra": "length"}[f]
    if kind in ("plate", "comment"):
        return "text"
    if kind == "layout":
        return "layout text"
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
    ht = sub.add_parser("harvest-types")
    ht.add_argument("state")
    ht.add_argument("--baseline", required=True, help="state of a clean rebuild")
    ht.add_argument("--program", required=True, choices=("main", "sub"))
    ht.add_argument("--date")
    ht.add_argument("--skipped")
    ht.add_argument("-o", "--out")
    ht.add_argument("--rewrite", action="store_true",
                    help="edit changed types in the spec files that define them (review with git diff)")
    c = sub.add_parser("compare")
    c.add_argument("ref")
    c.add_argument("other")
    a = ap.parse_args(argv)
    if a.cmd == "functions":
        _write(functions_tsv(load_state(a.state)), a.out)
        return 0
    if a.cmd == "harvest-types":
        skipped_t: list[str] = []
        st, base = load_state(a.state), load_state(a.baseline)
        lines = harvest_types(st, base, a.program, a.date, skipped=skipped_t)
        if a.rewrite:
            notes: list[str] = []
            files = rewrite_types(st, base, spec_files(a.program), a.date, notes=notes)
            for path, text in files.items():
                path.write_text(text, encoding="utf-8")
                print(f"harvest-types: rewrote {path.relative_to(REPO) if path.is_relative_to(REPO) else path}",
                      file=sys.stderr)
            lines = [x for x in lines if not x.startswith("# changed:")] + [f"# {n}" for n in notes]
            skipped_t = [x for x in skipped_t if not x.endswith("changed type, not harvested")]
        _write("\n".join(lines) + "\n", a.out)
        if a.skipped:
            Path(a.skipped).write_text("".join(x + "\n" for x in skipped_t), encoding="utf-8")
        print(f"harvest-types {a.program}: {sum(1 for x in lines if x.split(' ')[0] in ('enum', 'struct', 'union'))} "
              f"types, {sum(1 for x in lines if x.startswith('retype'))} retypes, {len(skipped_t)} skipped",
              file=sys.stderr)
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
