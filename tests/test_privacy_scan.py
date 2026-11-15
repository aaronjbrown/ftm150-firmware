"""Tests for tools/privacy_scan.py. Each rule gets a hit and a near-miss."""
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / 'tools' / 'privacy_scan.py'

C_LINE = '    if (x == 0) {'


def scan(root, *paths):
    return subprocess.run([sys.executable, '-I', str(TOOL), '--root', str(root), *map(str, paths)],
                          capture_output=True, text=True, check=False)


def put(root, rel, data):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, bytes):
        p.write_bytes(data)
    else:
        p.write_text(data, encoding='utf-8')
    return p


def hits(r, rule):
    return [line for line in r.stdout.splitlines() if f': {rule}: ' in line]


def test_clean_file_passes(tmp_path):
    put(tmp_path, 'docs/a.md', 'Nothing to see here.\n')
    r = scan(tmp_path, 'docs/a.md')
    assert r.returncode == 0, r.stdout
    assert r.stdout == ''


def test_big_hit_and_near_miss(tmp_path):
    put(tmp_path, 'big.txt', 'a' * (1024 * 1024 + 1))
    put(tmp_path, 'ok.txt', 'a' * (1024 * 1024))
    assert hits(scan(tmp_path, 'big.txt'), 'big')
    r = scan(tmp_path, 'ok.txt')
    assert r.returncode == 0, r.stdout


def test_binary_hit_and_near_miss(tmp_path):
    put(tmp_path, 'blob.txt', b'abc\x00def')
    put(tmp_path, 'late.txt', b'a' * 9000 + b'\x00')
    r = scan(tmp_path, 'blob.txt')
    assert r.returncode == 1 and hits(r, 'binary'), r.stdout
    assert not hits(scan(tmp_path, 'late.txt'), 'binary')


def test_ext_hit_case_insensitive_and_near_miss(tmp_path):
    for name in ('fw/FTM.SFL', 'fw/x.Bin', 'b/clone.dat', 'p/proj.gpr', 'p/proj.rep/idx.txt', 'x.srec'):
        put(tmp_path, name, 'text\n')
        r = scan(tmp_path, name)
        assert r.returncode == 1 and hits(r, 'ext'), (name, r.stdout)
    put(tmp_path, 'docs/binary-notes.md', 'text\n')
    put(tmp_path, 'docs/sfl.md', 'text\n')
    assert scan(tmp_path, 'docs/binary-notes.md', 'docs/sfl.md').returncode == 0


def test_backup_name_hit_and_generic_passes(tmp_path):
    put(tmp_path, 'docs/ok.md', 'The radio writes CLNFTM150nn.dat to the card.\n')
    assert scan(tmp_path, 'docs/ok.md').returncode == 0
    for prefix in ('CLN', 'SYS', 'MEM'):
        put(tmp_path, 'docs/bad.md', 'See ' + prefix + 'FTM150' + '42' + '.dat here.\n')
        r = scan(tmp_path, 'docs/bad.md')
        assert r.returncode == 1 and hits(r, 'backup-name'), r.stdout
        assert 'docs/bad.md:1:' in r.stdout


def test_home_path_hit_and_near_miss(tmp_path):
    put(tmp_path, 'a.md', 'line one\nlook in /home/someone/x\n')
    put(tmp_path, 'b.md', 'look in /var/home/someone/x\n')
    put(tmp_path, 'c.md', 'the homepage is at example.org/homes/ and ~/x\n')
    r = scan(tmp_path, 'a.md')
    assert hits(r, 'home-path') and 'a.md:2:' in r.stdout, r.stdout
    assert hits(scan(tmp_path, 'b.md'), 'home-path')
    assert scan(tmp_path, 'c.md').returncode == 0


def test_decomp_15_lines_pass_16_fail(tmp_path):
    put(tmp_path, 'docs/ok.md', 'Prose.\n\n```c\n' + (C_LINE + '\n') * 15 + '```\n')
    assert scan(tmp_path, 'docs/ok.md').returncode == 0
    put(tmp_path, 'docs/bad.md', 'Prose.\n\n' + (C_LINE + '\n') * 16 + 'More prose.\n')
    r = scan(tmp_path, 'docs/bad.md')
    assert r.returncode == 1 and hits(r, 'decomp'), r.stdout
    assert 'docs/bad.md:3:' in r.stdout


def test_decomp_mixed_patterns_and_only_in_docs(tmp_path):
    block = ['uVar1 = FUN_fff80000(param_1);', 'if (uVar1 != 0) {', 'return 1;', '}',
             'undefined4 local_8;', 'while (true) {', 'for (i = 0; i < 4; i++) {', 'byte b;',
             'ushort s;', 'uint u;', '{', 'foo(1);', 'x = 2;', '}', '}', 'return 0;']
    assert len(block) == 16
    put(tmp_path, 'docs/w/m.md', '\n'.join(block) + '\n')
    assert hits(scan(tmp_path, 'docs/w/m.md'), 'decomp')
    put(tmp_path, 'tools/x.py', '\n'.join(block) + '\n')
    assert scan(tmp_path, 'tools/x.py').returncode == 0
    broken = block[:8] + ['Some prose breaks the run.'] + block[8:]
    put(tmp_path, 'docs/w/n.md', '\n'.join(broken) + '\n')
    assert scan(tmp_path, 'docs/w/n.md').returncode == 0


def test_extra_literal(tmp_path):
    put(tmp_path, '.privacy-extra.txt', 'Secret Callsign\n\nfoo.bar*\n')
    put(tmp_path, 'a.md', 'my Secret Callsign is here\n')
    put(tmp_path, 'b.md', 'secret callsign, foo.barbaz\n')
    put(tmp_path, 'c.md', 'literal foo.bar* here\n')
    assert hits(scan(tmp_path, 'a.md'), 'extra')
    assert scan(tmp_path, 'b.md').returncode == 0
    assert hits(scan(tmp_path, 'c.md'), 'extra')


def test_allowlist(tmp_path):
    put(tmp_path, 'tools/privacy_allow.txt', '# comment\ndocs/design/**\thome-path\nnotes/*.md\t*\n')
    put(tmp_path, 'docs/design/specs/s.md', 'rule: /home/ is forbidden\n')
    put(tmp_path, 'docs/design/specs/t.md', 'see ' + 'CLN' + 'FTM150' + '07\n')
    put(tmp_path, 'notes/n.md', '/home/x and ' + 'SYS' + 'FTM150' + '01\n')
    put(tmp_path, 'docs/other.md', 'rule: /home/ is forbidden\n')
    assert scan(tmp_path, 'docs/design/specs/s.md').returncode == 0
    assert hits(scan(tmp_path, 'docs/design/specs/t.md'), 'backup-name')
    assert scan(tmp_path, 'notes/n.md').returncode == 0
    assert hits(scan(tmp_path, 'docs/other.md'), 'home-path')


def test_default_lists_tracked_and_untracked_not_ignored(tmp_path):
    def git(*a):
        subprocess.run(['git', '-C', str(tmp_path), *a], check=True, capture_output=True)
    git('init', '-q')
    put(tmp_path, '.gitignore', 'ignored/\n')
    put(tmp_path, 'tracked.md', 'clean\n')
    git('add', '.gitignore', 'tracked.md')
    put(tmp_path, 'ignored/x.md', '/home/x\n')
    r = scan(tmp_path)
    assert r.returncode == 0, r.stdout
    put(tmp_path, 'new.md', '/home/x\n')
    r = scan(tmp_path)
    assert r.returncode == 1 and 'new.md:1: home-path' in r.stdout, r.stdout
    assert 'ignored' not in r.stdout


def test_directory_argument_is_walked(tmp_path):
    put(tmp_path, 'd/sub/a.md', '/home/x\n')
    r = scan(tmp_path, 'd')
    assert 'd/sub/a.md:1: home-path' in r.stdout, r.stdout



def test_absolute_path_arguments(tmp_path):
    f = put(tmp_path, 'docs/a.md', '/home/x\n')
    d = tmp_path / 'docs'
    assert 'docs/a.md:1: home-path' in scan(tmp_path, f).stdout
    r = scan(tmp_path, d)
    assert r.returncode == 1 and 'docs/a.md:1: home-path' in r.stdout, r.stdout + r.stderr
