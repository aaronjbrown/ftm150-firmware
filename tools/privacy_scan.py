#!/usr/bin/env python3
"""Scan the repo for content that must never be published.

usage: python3 -I tools/privacy_scan.py [--root DIR] [PATH ...]
       (default: every tracked file plus untracked, non-ignored files of the repo)

Prints `path:line: rule: excerpt` per hit (line 0 for whole-file rules) and exits 1 on any hit.

Rules:
  big          file larger than 1 MiB
  binary       NUL byte in the first 8 KiB
  ext          .SFL .bin .dat .gpr .rep .srec (any case; a .rep directory counts)
  backup-name  names of specific backup files, (CLN|SYS|MEM)FTM150 followed by two digits
  home-path    a /home/ or /var/home/ path
  decomp       more than 15 consecutive decompiler-like lines in docs/
  extra        each non-empty line of the untracked .privacy-extra.txt, as a literal

Exemptions: tools/privacy_allow.txt, one `glob<TAB>rule` per line (`*` = every rule). Globs are fnmatch
patterns on the repo-relative path, where `*` also matches `/`.
"""
import argparse
import fnmatch
import os
import re
import subprocess
import sys
from pathlib import Path

MIB = 1024 * 1024
BAD_EXT = {'.sfl', '.bin', '.dat', '.gpr', '.rep', '.srec'}
BACKUP = re.compile(r'(CLN|SYS|MEM)FTM150[0-9]{2}')
HOME = re.compile(r'(/var)?/home/')
DECOMP = re.compile(r'^\s*(if|while|for|return|[a-z_]\w*\s*=|[a-zA-Z_]\w*\(|\}|\{|undefined\d|uint|byte|ushort)')
DECOMP_MAX = 15
EXTRA_FILE = '.privacy-extra.txt'
ALLOW_FILE = 'tools/privacy_allow.txt'


def default_files(root):
    out = subprocess.run(['git', '-C', str(root), 'ls-files', '-z', '--cached', '--others', '--exclude-standard'],
                         capture_output=True, check=True).stdout
    return sorted({p for p in out.decode('utf-8', 'surrogateescape').split('\0') if p})


def expand(root, paths):
    files = []
    for p in paths:
        full = (Path(p) if os.path.isabs(p) else root / p).resolve()
        if full.is_dir():
            files += sorted(str(f.relative_to(root)) if f.is_relative_to(root) else str(f)
                            for f in full.rglob('*') if f.is_file() and '.git' not in f.parts)
        else:
            files.append(str(full.relative_to(root)) if full.is_relative_to(root) else p)
    return files


def load_allow(root):
    allow = []
    p = root / ALLOW_FILE
    if p.exists():
        for line in p.read_text(encoding='utf-8').splitlines():
            if line.strip() and not line.startswith('#'):
                glob, _, rule = line.partition('\t')
                allow.append((glob.strip(), rule.strip() or '*'))
    return allow


def load_extra(root):
    p = root / EXTRA_FILE
    if not p.exists():
        return []
    return [line.strip() for line in p.read_text(encoding='utf-8').splitlines() if line.strip()]


def scan_file(root, rel, extra):
    """Yield (line, rule, excerpt) for one file."""
    path = Path(rel) if os.path.isabs(rel) else root / rel
    posix = Path(rel).as_posix()
    if not path.is_file():
        return
    if any(Path(part).suffix.lower() in BAD_EXT for part in Path(posix).parts):
        yield 0, 'ext', posix
    size = path.stat().st_size
    if size > MIB:
        yield 0, 'big', f'{size} bytes'
        return
    data = path.read_bytes()
    if b'\0' in data[:8192]:
        yield 0, 'binary', 'NUL byte in the first 8 KiB'
        return
    in_docs = posix.startswith('docs/')
    run_start = run_len = 0
    lines = data.decode('utf-8', 'replace').splitlines()
    for n, line in enumerate(lines, 1):
        excerpt = line.strip()[:120]
        if BACKUP.search(line):
            yield n, 'backup-name', excerpt
        if HOME.search(line):
            yield n, 'home-path', excerpt
        for s in extra:
            if s in line:
                yield n, 'extra', excerpt
                break
        if in_docs:
            if DECOMP.match(line):
                if run_len == 0:
                    run_start = n
                run_len += 1
            else:
                if run_len > DECOMP_MAX:
                    yield run_start, 'decomp', f'{run_len} decompiler-like lines'
                run_len = 0
    if in_docs and run_len > DECOMP_MAX:
        yield run_start, 'decomp', f'{run_len} decompiler-like lines'


def allowed(allow, rel, rule):
    return any(fnmatch.fnmatchcase(rel, g) and r in ('*', rule) for g, r in allow)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--root', help='repo root (default: the repo this script is in)')
    ap.add_argument('paths', nargs='*', help='files or directories, relative to the root (default: git file list)')
    a = ap.parse_args()
    root = Path(a.root).resolve() if a.root else Path(__file__).resolve().parents[1]
    files = expand(root, a.paths) if a.paths else default_files(root)
    allow, extra = load_allow(root), load_extra(root)
    n_hits = 0
    for rel in files:
        posix = Path(rel).as_posix()
        if posix == EXTRA_FILE:
            continue
        for line, rule, excerpt in scan_file(root, rel, extra):
            if not allowed(allow, posix, rule):
                print(f'{posix}:{line}: {rule}: {excerpt}')
                n_hits += 1
    if n_hits:
        print(f'{n_hits} privacy hit(s) in {len(files)} files', file=sys.stderr)
    sys.exit(1 if n_hits else 0)


if __name__ == '__main__':
    main()
