"""Split an FTM150Unlabelled report into real variables and spurious immediate-offset references.
usage: python3 -I tools/unlabelled_classify.py <report.tsv> <disasm.asm> <out.tsv> [main|sub]
Input: reports/*_unlabelled.tsv from ghidra_scripts/FTM150Unlabelled.java.
A var is 'offset-imm' when every disassembly line that references it is an ADD/SUB/CMP #imm form."""
import re
import sys
from collections import defaultdict

rep, asm, out = sys.argv[1:4]
prog = sys.argv[4] if len(sys.argv) > 4 else "main"
kinds = defaultdict(set)
with open(asm, encoding="utf-8", errors="replace") as fh:
    asm_lines = fh.readlines()
for ln in asm_lines:
    m = re.match(r"\s+([0-9a-f]{8})\s+(\S+)\s+([^;]*)(;.*)?$", ln)
    if not m or not m.group(4):
        continue
    mn, ops = m.group(2).upper(), m.group(3)
    for a in re.findall(r"ref ([0-9a-f]{8})", m.group(4)):
        imm = "#0x" + a.lstrip("0") in ops.lower() or ("#0x" in ops.lower() and int(a, 16) < 0x30000)
        kinds[a].add("imm" if (mn.startswith(("ADD", "SUB", "CMP", "MUL", "AND", "OR")) and imm) else mn)
with open(rep, encoding="utf-8") as fh:
    rows = [ln.rstrip("\n").split("\t") for ln in fh]
hdr, rows = rows[0], rows[1:]
with open(out, "w", encoding="utf-8") as f:
    f.write("\t".join(hdr + ["class"]) + "\n")
    for r in rows:
        k = kinds.get(r[1].lower(), set())
        if r[0] == "func":
            c = "func"
        elif r[7]:
            c = "inside-labelled"
        elif k and k <= {"imm"}:
            c = "offset-imm (spurious)"
        elif r[4] == "0" and r[5] not in ("RAM", "PERIPH"):
            c = "rom data-referenced only (pointer targets, e.g. glyph bitmaps)"
        elif prog == "main" and r[5] == "RAM" and int(r[1], 16) < 0x30000 and not 0x400 <= int(r[1], 16) < 0x410:
            c = "low-RAM constant (likely spurious)"
        else:
            c = "real"
        f.write("\t".join(r + [c]) + "\n")
