#!/usr/bin/env python3
"""Validate the annotation name tables (format: annotations/SPEC.md) before applying them with FTM150ApplyNames.java.

usage: python3 -I tools/names_check.py [--annotations DIR] [--bundle DIR] [TSV ...]
       (default: every annotations/*/*.tsv except functions.tsv; DIR defaults to annotations/ in this repo)

Function entries come from annotations/<prog>/functions.tsv (committed; header entry, name, size, body).
If a program has no functions.tsv, they come from <bundle>/<prog>/functions.tsv when --bundle is given;
otherwise entry validation is skipped for that program with a WARN.

Reports: malformed rows, func rows that are not function entries, local rows outside every function body,
prototypes whose name differs, the same address named differently in two rows, the same name used at two addresses
(local labels: twice in one function), names that collide with an existing (non-default) symbol name in the function
list at another address, and remaining FUN_ counts per 4 KiB.
Exit status 1 if any error was found.
"""
import argparse
import collections
import glob
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDENT = re.compile(r'[A-Za-z_][A-Za-z0-9_]*$')
DEFAULT = re.compile(r'^(FUN|DAT|LAB|SUB|PTR|s|u)_')


COMMENT_TYPES = ('', 'plate', 'pre', 'eol', 'post')  # a `comment` row's type column

def load_functions(p):
    funcs = {}
    with open(p, encoding='utf-8') as fh:
        lines = fh.read().splitlines()[1:]
    for line in lines:
        if not line.strip():
            continue
        c = line.split('\t')
        funcs[c[0].lower().replace('0x', '').lstrip('0') or '0'] = c[1] if len(c) > 1 else ''
    return funcs


def load_bodies(p):
    """[(start, end, entry)] of every function body range in a functions.tsv (4th column, start-end[,...])."""
    out = []
    with open(p, encoding='utf-8') as fh:
        lines = fh.read().splitlines()[1:]
    for line in lines:
        c = line.split('\t')
        if len(c) < 4 or not c[3].strip():
            continue
        entry = c[0].lower().replace('0x', '').lstrip('0') or '0'
        for part in c[3].split(','):
            lo, _, hi = part.strip().partition('-')
            out.append((int(lo, 16), int(hi or lo, 16), entry))
    return out


def containing(bodies, addr):
    a = int(addr, 16)
    for lo, hi, entry in bodies:
        if lo <= a <= hi:
            return entry
    return None


def function_source(ann, bundle, prog):
    for d in (ann, bundle):
        if d:
            p = os.path.join(d, prog, 'functions.tsv')
            if os.path.exists(p):
                return p
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--annotations', default=os.path.join(REPO, 'annotations'),
                    help='annotations dir (default: annotations/ in this repo)')
    ap.add_argument('--bundle', help='fallback: a text bundle dir with <prog>/functions.tsv')
    ap.add_argument('tsv', nargs='*')
    a = ap.parse_args()
    files = a.tsv or sorted(f for f in glob.glob(os.path.join(a.annotations, '*', '*.tsv'))
                            if os.path.basename(f) != 'functions.tsv')
    errs = warns = 0
    bundles = {}
    bodies = {}
    for prog in ('main', 'sub'):
        src = function_source(a.annotations, a.bundle, prog)
        bodies[prog] = load_bodies(src) if src else []
        if src:
            bundles[prog] = load_functions(src)
        else:
            bundles[prog] = {}
            print(f'WARN {prog}: no functions.tsv in annotations/{prog} or the bundle; entry validation skipped')
            warns += 1
    byaddr = collections.defaultdict(list)
    byname = collections.defaultdict(list)
    bylocal = collections.defaultdict(list)
    covered = collections.defaultdict(set)
    bycomment = collections.defaultdict(list)
    for f in files:
        fn = os.path.basename(f)
        with open(f, encoding='utf-8') as fh:
            lines = fh.read().splitlines()
        for i, line in enumerate(lines, 1):
            if not line.strip() or line.startswith(('#', 'program\t')):
                continue
            c = line.split('\t')
            where = f'{fn}:{i}'
            if len(c) != 7:
                print(f'ERROR {where}: {len(c)} columns')
                errs += 1
                continue
            prog, addr, kind, name, typ, conf, _ = (x.strip() for x in c)
            addr = addr.lower().replace('0x', '').lstrip('0') or '0'
            if (prog not in ('main', 'sub') or kind not in ('func', 'global', 'comment', 'local')
                    or conf not in ('C', 'I', '')):
                print(f'ERROR {where}: bad program/kind/confidence {prog}/{kind}/{conf}')
                errs += 1
                continue
            if name and not IDENT.match(name):
                print(f'ERROR {where}: bad identifier {name!r}')
                errs += 1
                continue
            if kind == 'func':
                cur = bundles[prog].get(addr)
                if bundles[prog] and cur is None:
                    print(f'ERROR {where}: {addr} is not a function entry')
                    errs += 1
                covered[prog].add(addr)
                if typ and not re.search(r'\b' + re.escape(name) + r'\s*\(', typ):
                    print(f'ERROR {where}: prototype does not contain {name}(')
                    errs += 1
            if kind == 'comment':
                if typ not in COMMENT_TYPES:
                    print(f'ERROR {where}: comment type {typ!r} not one of plate, pre, eol, post (or empty for plate)')
                    errs += 1
                    continue
                if typ in ('pre', 'eol', 'post'):
                    bycomment[(prog, addr, typ)].append(where)
            if kind == 'local':
                if not name:
                    print(f'ERROR {where}: local row without a label name')
                    errs += 1
                    continue
                owner = containing(bodies[prog], addr)
                if bodies[prog] and owner is None:
                    print(f'ERROR {where}: local label {name} at {addr} is not inside a function body')
                    errs += 1
                    continue
                byaddr[(prog, addr)].append((name, where))
                bylocal[(prog, owner, name)].append((addr, where))
                continue
            if name:
                byaddr[(prog, addr)].append((name, where))
                byname[(prog, name)].append((addr, where))
    for (prog, addr, typ), v in sorted(bycomment.items()):
        if len(v) > 1:
            print(f'CLASH comment {prog}:{addr} {typ}: ' + ', '.join(v))
            errs += 1
    for (prog, addr), v in sorted(byaddr.items()):
        if len({n for n, _ in v}) > 1:
            print(f'CLASH addr {prog}:{addr}: ' + ', '.join(f'{n} ({w})' for n, w in v))
            errs += 1
    for (prog, name), v in sorted(byname.items()):
        if len({x for x, _ in v}) > 1:
            print(f'CLASH name {prog}:{name}: ' + ', '.join(f'{x} ({w})' for x, w in v))
            errs += 1
    for (prog, owner, name), v in sorted(bylocal.items(), key=lambda kv: (kv[0][0], kv[0][1] or '', kv[0][2])):
        if len({x for x, _ in v}) > 1:
            print(f'CLASH local {prog}:{owner}::{name}: ' + ', '.join(f'{x} ({w})' for x, w in v))
            errs += 1
    for prog, b in bundles.items():
        existing = {n: x for x, n in b.items() if not DEFAULT.match(n)}
        for (p, name), v in byname.items():
            if p == prog and name in existing and existing[name] not in {x for x, _ in v}:
                print(f'WARN name {prog}:{name} already used in bundle at {existing[name]} ({v[0][1]})')
                warns += 1
        left = collections.Counter(x[:5] for x, n in b.items() if n.startswith('FUN_') and x not in covered[prog])
        if b:
            print(f'{prog}: FUN_ left after these tables: {sum(left.values())} ' +
                  ' '.join(f'{k}xxx:{v}' for k, v in sorted(left.items())))
    print(f'{len(files)} files, {sum(len(v) for v in byaddr.values())} named rows, {errs} errors, {warns} warnings')
    sys.exit(1 if errs else 0)


if __name__ == '__main__':
    main()
