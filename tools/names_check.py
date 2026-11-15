#!/usr/bin/env python3
"""Validate names/*.tsv (format: main_output/analysis/names/SPEC.md) before applying them with FTM150ApplyNames.java.

usage: python3 -I tools/names_check.py [--bundle main_output/analysis/bundle_v3] [TSV ...]
       (default: every main_output/analysis/names/*.tsv)

Reports: malformed rows, func rows that are not function entries in the bundle, prototypes whose name differs,
the same address named differently in two rows, the same name used at two addresses, names that collide with an
existing (non-default) symbol name in the bundle at another address, and remaining FUN_ counts per 4 KiB.
Exit status 1 if any error was found.
"""
import argparse, collections, glob, os, re, sys

IDENT = re.compile(r'[A-Za-z_][A-Za-z0-9_]*$')
DEFAULT = re.compile(r'^(FUN|DAT|LAB|SUB|PTR|s|u)_')


def load_bundle(d):
    funcs = {}
    p = os.path.join(d, 'functions.tsv')
    if os.path.exists(p):
        for l in open(p, encoding='utf-8').read().splitlines()[1:]:
            c = l.split('\t')
            funcs[c[0].lower().lstrip('0')] = c[1]
    return funcs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bundle', default='main_output/analysis/bundle_v3')
    ap.add_argument('tsv', nargs='*')
    a = ap.parse_args()
    files = a.tsv or sorted(glob.glob('main_output/analysis/names/*.tsv'))
    bundles = {p: load_bundle(os.path.join(a.bundle, p)) for p in ('main', 'sub')}
    errs = warns = 0
    byaddr = collections.defaultdict(list)
    byname = collections.defaultdict(list)
    covered = collections.defaultdict(set)
    for f in files:
        fn = os.path.basename(f)
        for i, l in enumerate(open(f, encoding='utf-8').read().splitlines(), 1):
            if not l.strip() or l.startswith('#') or l.startswith('program\t'):
                continue
            c = l.split('\t')
            where = f'{fn}:{i}'
            if len(c) != 7:
                print(f'ERROR {where}: {len(c)} columns'); errs += 1; continue
            prog, addr, kind, name, typ, conf, _ = (x.strip() for x in c)
            addr = addr.lower().replace('0x', '').lstrip('0') or '0'
            if prog not in ('main', 'sub') or kind not in ('func', 'global', 'comment') or conf not in ('C', 'I', ''):
                print(f'ERROR {where}: bad program/kind/confidence {prog}/{kind}/{conf}'); errs += 1; continue
            if name and not IDENT.match(name):
                print(f'ERROR {where}: bad identifier {name!r}'); errs += 1; continue
            if kind == 'func':
                cur = bundles[prog].get(addr)
                if bundles[prog] and cur is None:
                    print(f'ERROR {where}: {addr} is not a function entry'); errs += 1
                covered[prog].add(addr)
                if typ and not re.search(r'\b' + re.escape(name) + r'\s*\(', typ):
                    print(f'ERROR {where}: prototype does not contain {name}('); errs += 1
            if name:
                byaddr[(prog, addr)].append((name, where))
                byname[(prog, name)].append((addr, where))
    for (prog, addr), v in sorted(byaddr.items()):
        if len({n for n, _ in v}) > 1:
            print(f'CLASH addr {prog}:{addr}: ' + ', '.join(f'{n} ({w})' for n, w in v)); errs += 1
    for (prog, name), v in sorted(byname.items()):
        if len({x for x, _ in v}) > 1:
            print(f'CLASH name {prog}:{name}: ' + ', '.join(f'{x} ({w})' for x, w in v)); errs += 1
    for prog, b in bundles.items():
        existing = {n: x for x, n in b.items() if not DEFAULT.match(n)}
        for (p, name), v in byname.items():
            if p == prog and name in existing and existing[name] not in {x for x, _ in v}:
                print(f'WARN name {prog}:{name} already used in bundle at {existing[name]} ({v[0][1]})'); warns += 1
        left = collections.Counter(x[:5] for x, n in b.items() if n.startswith('FUN_') and x not in covered[prog])
        if b:
            print(f'{prog}: FUN_ left after these tables: {sum(left.values())} ' +
                  ' '.join(f'{k}xxx:{v}' for k, v in sorted(left.items())))
    print(f'{len(files)} files, {sum(len(v) for v in byaddr.values())} named rows, {errs} errors, {warns} warnings')
    sys.exit(1 if errs else 0)


if __name__ == '__main__':
    main()
