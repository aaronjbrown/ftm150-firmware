#!/usr/bin/env python3
"""Decompiler-quality metrics for FTM150ExportBundle output (decomp.c / disasm.asm / functions.tsv).

usage: python3 -I tools/regress/bundle_metrics.py BUNDLE_A [BUNDLE_B]
With two bundles, also lists addresses present in both disasm.asm files whose instruction text differs.
"""
import argparse
import re
from collections import Counter
from pathlib import Path

FUNC_C = re.compile(r'^//@@ FUNC (\S+)')
FUNC_A = re.compile(r'^;@@ FUNC (\S+)')
INSN = re.compile(r'^\s+([0-9a-f]{8})\s+(.*?)(?: ; ref .*)?$')


def per_function(path, header):
    funcs, cur = {}, None
    for line in path.read_text(errors='replace').splitlines():
        m = header.match(line)
        if m:
            cur = m.group(1)
            funcs[cur] = []
        elif cur:
            funcs[cur].append(line)
    return funcs


def metrics(bundle):
    b = Path(bundle)
    dec = per_function(b / 'decomp.c', FUNC_C)
    asm = per_function(b / 'disasm.asm', FUNC_A)
    text = (b / 'decomp.c').read_text(errors='replace')
    sc_funcs = {f for f, lines in asm.items() if any(re.search(r'\sSC[A-Z]+\.L\s+R\d+', ln) for ln in lines)}
    sc_store = sum(1 for f in sc_funcs if f in dec and any(re.search(r'\*in_R1\d\s*=', ln) for ln in dec[f]))
    m = Counter()
    m['functions'] = len(dec)
    m['in_R15'] = len(re.findall(r'\bin_R15\b', text))
    m['in_stack_* functions'] = sum(1 for lines in dec.values() if any('in_stack_' in ln for ln in lines))
    m['unaff_retaddr*'] = len(re.findall(r'\bunaff_retaddr\w*', text))
    m['in_*/unaff_* total'] = len(re.findall(r'\b(?:in|unaff)_[A-Za-z0-9_]+', text))
    m['Removing unreachable block'] = text.count('Removing unreachable block')
    m['unreachable-block functions'] = sum(
        1 for lines in dec.values() if any('Removing unreachable block' in ln for ln in lines))
    m['halt_* calls'] = len(re.findall(r'\bhalt_\w+\(', text))
    m['SCcnd.L functions storing via in_R1x'] = sc_store
    m['FUN_fff8671c compare'] = next((ln.strip() for ln in dec.get('fff8671c', []) if ' < ' in ln or '<=' in ln), '-')
    return m, asm


def disasm_map(asm):
    out = {}
    for lines in asm.values():
        for ln in lines:
            m = INSN.match(ln)
            if m:
                out[m.group(1)] = m.group(2).strip()
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0],
                                 epilog='With two bundles, also lists addresses whose disassembly differs.')
    ap.add_argument('bundle_a', help='bundle dir (decomp.c, disasm.asm)')
    ap.add_argument('bundle_b', nargs='?', help='second bundle dir to compare against')
    a = ap.parse_args()
    bundles = [b for b in (a.bundle_a, a.bundle_b) if b]
    results = [metrics(x) for x in bundles]
    keys = list(results[0][0].keys())
    print('| metric | ' + ' | '.join(bundles) + ' |')
    print('|---|' + '---|' * len(bundles))
    for k in keys:
        print(f'| {k} | ' + ' | '.join(str(r[0][k]) for r in results) + ' |')
    if len(results) == 2:
        a, b = disasm_map(results[0][1]), disasm_map(results[1][1])
        common = sorted(set(a) & set(b))
        diff = [(x, a[x], b[x]) for x in common if a[x] != b[x]]
        print(f'\ndisasm: {len(common)} common addresses, {len(diff)} differ')
        for x, p, q in diff[:200]:
            print(f'  {x}  {p}  ->  {q}')
        kinds = Counter((p.split()[0], q.split()[0]) for _, p, q in diff)
        print('  by mnemonic:', dict(kinds.most_common(20)))


if __name__ == '__main__':
    main()
