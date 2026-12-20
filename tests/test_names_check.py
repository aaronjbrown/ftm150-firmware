"""Tests for tools/names_check.py (run as a subprocess, the way CI runs it)."""
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / 'tools' / 'names_check.py'
FIX = REPO / 'tests' / 'fixtures' / 'names'


def run(*args, cwd=None):
    return subprocess.run([sys.executable, '-I', str(TOOL), *map(str, args)],
                          capture_output=True, text=True, cwd=cwd or REPO)


def annotations(tmp_path, *tables):
    """An annotations dir with main/functions.tsv from the fixture plus the given tables."""
    ann = tmp_path / 'annotations'
    (ann / 'main').mkdir(parents=True)
    (ann / 'sub').mkdir()
    shutil.copy(FIX / 'functions_main.tsv', ann / 'main' / 'functions.tsv')
    for t in tables:
        shutil.copy(FIX / t, ann / 'main' / t)
    return ann


def write(path, rows):
    header = 'program\taddress\tkind\tname\ttype\tconfidence\tcomment\n'
    path.write_text(header + ''.join('\t'.join(r) + '\n' for r in rows), encoding='utf-8')
    return path


def test_good_passes(tmp_path):
    ann = annotations(tmp_path, 'good.tsv')
    r = run('--annotations', ann)
    assert r.returncode == 0, r.stdout + r.stderr
    assert '0 errors' in r.stdout
    assert 'WARN main' not in r.stdout


def test_func_not_entry_fails(tmp_path):
    ann = annotations(tmp_path, 'bad_entry.tsv')
    r = run('--annotations', ann)
    assert r.returncode == 1, r.stdout
    assert 'fff12345' in r.stdout
    assert 'not a function entry' in r.stdout


def test_explicit_tsv_uses_functions_tsv(tmp_path):
    ann = annotations(tmp_path)
    r = run('--annotations', ann, FIX / 'bad_entry.tsv')
    assert r.returncode == 1, r.stdout
    assert 'fff12345' in r.stdout


def test_functions_tsv_not_read_as_names_table(tmp_path):
    ann = annotations(tmp_path, 'good.tsv')
    r = run('--annotations', ann)
    assert '1 files' in r.stdout


def test_same_address_two_names_fails(tmp_path):
    ann = annotations(tmp_path)
    write(ann / 'main' / 'a.tsv', [('main', 'fff80000', 'func', 'reset_entry', '', 'C', 'x')])
    write(ann / 'main' / 'b.tsv', [('main', 'fff80000', 'func', 'start_here', '', 'I', 'y')])
    r = run('--annotations', ann)
    assert r.returncode == 1, r.stdout
    assert 'CLASH addr main:fff80000' in r.stdout


def test_same_name_two_addresses_fails(tmp_path):
    ann = annotations(tmp_path)
    write(ann / 'main' / 'a.tsv', [('main', 'fff80000', 'func', 'dup', '', 'C', 'x'),
                                   ('main', 'fff90000', 'func', 'dup', '', 'I', 'y')])
    r = run('--annotations', ann)
    assert r.returncode == 1, r.stdout
    assert 'CLASH name main:dup' in r.stdout


def test_malformed_row_fails(tmp_path):
    ann = annotations(tmp_path)
    (ann / 'main' / 'm.tsv').write_text(
        'program\taddress\tkind\tname\ttype\tconfidence\tcomment\nmain\tfff80000\tfunc\treset_entry\tC\n',
        encoding='utf-8')
    r = run('--annotations', ann)
    assert r.returncode == 1, r.stdout
    assert 'm.tsv:2' in r.stdout and 'columns' in r.stdout


def test_bad_kind_fails(tmp_path):
    ann = annotations(tmp_path)
    write(ann / 'main' / 'k.tsv', [('main', 'fff80000', 'function', 'reset_entry', '', 'C', 'x')])
    r = run('--annotations', ann)
    assert r.returncode == 1, r.stdout


def test_missing_functions_tsv_warns_and_skips(tmp_path):
    ann = tmp_path / 'annotations'
    (ann / 'main').mkdir(parents=True)
    shutil.copy(FIX / 'bad_entry.tsv', ann / 'main' / 'bad_entry.tsv')
    r = run('--annotations', ann)
    assert r.returncode == 0, r.stdout
    assert 'WARN' in r.stdout and 'main' in r.stdout


def test_bundle_fallback(tmp_path):
    ann = tmp_path / 'annotations'
    (ann / 'main').mkdir(parents=True)
    shutil.copy(FIX / 'bad_entry.tsv', ann / 'main' / 'bad_entry.tsv')
    bundle = tmp_path / 'bundle'
    (bundle / 'main').mkdir(parents=True)
    shutil.copy(FIX / 'functions_main.tsv', bundle / 'main' / 'functions.tsv')
    r = run('--annotations', ann, '--bundle', bundle)
    assert r.returncode == 1, r.stdout
    assert 'fff12345' in r.stdout


def test_default_paths_resolve_from_repo_root():
    r = run(cwd=REPO / 'tests')
    assert r.returncode in (0, 1), r.stderr
    last = r.stdout.strip().splitlines()[-1]
    n_files = int(last.split()[0])
    expected = len([p for p in (REPO / 'annotations').glob('*/*.tsv') if p.name != 'functions.tsv'])
    assert n_files == expected > 0, last


def test_local_label_inside_function_body_passes(tmp_path):
    ann = annotations(tmp_path)
    write(ann / 'main' / 'loc.tsv', [
        ('main', 'fff90005', 'local', 'loop_top', '', 'I', 'loop head'),
        ('main', 'fff91001', 'local', 'tail_part', '', 'I', 'second body range'),
    ])
    r = run('--annotations', ann)
    assert r.returncode == 0, r.stdout


def test_local_label_outside_any_function_fails(tmp_path):
    ann = annotations(tmp_path)
    write(ann / 'main' / 'loc.tsv', [('main', 'fff95000', 'local', 'nowhere', '', 'I', 'x')])
    r = run('--annotations', ann)
    assert r.returncode == 1
    assert 'fff95000' in r.stdout and 'not inside a function' in r.stdout


def test_local_label_same_name_in_two_functions_passes(tmp_path):
    ann = annotations(tmp_path)
    write(ann / 'main' / 'loc.tsv', [
        ('main', 'fff80010', 'local', 'done', '', 'I', 'x'),
        ('main', 'fff90008', 'local', 'done', '', 'I', 'y'),
    ])
    r = run('--annotations', ann)
    assert r.returncode == 0, r.stdout


def test_local_label_same_name_twice_in_one_function_fails(tmp_path):
    ann = annotations(tmp_path)
    write(ann / 'main' / 'loc.tsv', [
        ('main', 'fff90004', 'local', 'done', '', 'I', 'x'),
        ('main', 'fff90008', 'local', 'done', '', 'I', 'y'),
    ])
    r = run('--annotations', ann)
    assert r.returncode == 1


def test_names_check_comment_types(tmp_path):
    ann = annotations(tmp_path)
    write(ann / 'main' / 'c.tsv', [('main', 'fff80010', 'comment', '', 'eol', 'I', 'sets ISP'),
                                   ('main', 'fff80010', 'comment', '', 'pre', 'I', 'stack setup')])
    r = run('--annotations', ann)
    assert r.returncode == 0, r.stdout
    write(ann / 'main' / 'c.tsv', [('main', 'fff80010', 'comment', '', 'side', 'I', 'x')])
    r = run('--annotations', ann)
    assert r.returncode == 1 and 'plate, pre, eol, post' in r.stdout
    write(ann / 'main' / 'c.tsv', [('main', 'fff80010', 'comment', '', 'eol', 'I', 'a'),
                                   ('main', 'fff80010', 'comment', '', 'eol', 'I', 'b')])
    r = run('--annotations', ann)
    assert r.returncode == 1 and 'fff80010' in r.stdout
