"""Reproduce the two inputs and their source union, without changing production files.
Run on the unmodified #780 source inventory. Output only to a new reports/_local child.
"""
from pathlib import Path
import hashlib
import json
import runpy
import shutil
import sys

here = Path(__file__).resolve().parent
repo = Path.cwd().resolve()
a = repo / 'reports/ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001'
b = repo / 'reports/H74-turn-access-20261212'
controls = 'rt002_multimodel_reconciliation.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def lf(data):
    return data.replace(b'\r\n', b'\n')


def check(folder, expected):
    manifest = folder / 'manifest.json'
    assert sha(manifest.read_bytes()) == expected
    files = read(manifest)['files']
    for name, info in files.items():
        data = (folder / name).read_bytes()
        if isinstance(info, dict):
            assert len(data) == info['bytes']
            info = info['sha256']
        assert sha(data) == info, name
    return dict(count=len(files), manifest=expected)


def main():
    scratch = Path(sys.argv[1]).resolve()
    assert __debug__ and scratch.parent == (repo / 'reports/_local').resolve()
    record = {
        '779': check(a, 'fe4f71bd21aef2da984809ec34089cbb1d367830fdfa7b43c6c384f9a3d9a33e'),
        '780': check(b, '3a23881d10c797bf235ac4f67a4b6505dfef8d9315b34826ff468ab576a01fa3')
    }
    inventory = read(a / 'baseline.json')['files']
    assert len(inventory) == 455
    base_hashes = {n: d['lf_sha256'] for n, d in inventory.items()}
    closure = sha(json.dumps(base_hashes, sort_keys=True, separators=(',', ':')).encode())
    assert closure == read(b / 'evidence/sources.json')['closure_sha256']
    record['baseline'] = dict(files=len(inventory), closure_lf=closure, byte_matches=0)
    scratch.mkdir()
    original = scratch / 'base'
    for name, item in inventory.items():
        data = (repo / name).read_bytes()
        assert sha(lf(data)) == item['lf_sha256'], name
        record['baseline']['byte_matches'] += int(sha(data) == item['bytes_sha256'])
        target = original / name
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(data)
    left = read(a / 'changes.json')
    right = {}
    for name, item in read(b / 'evidence/sources.json')['files'].items():
        data = (b / 'snapshot' / (name + '.txt')).read_bytes()
        right[name] = dict(baseline_lf=item['base_lf'], candidate_lf=item['candidate_lf'],
                           candidate_bytes=item['candidate_sha256'], eol='CRLF' if b'\r\n' in data else 'LF')
    apply = runpy.run_path(str(a / 'prepare.py'))['apply_patch']
    for number, edits, patch in [('779', left, a / 'diff.patch'), ('780', right, b / 'fix.patch')]:
        out = scratch / number
        out.mkdir()
        (out / 'diff.patch').write_bytes(patch.read_bytes())
        apply.__globals__['HERE'] = out
        apply(original, out, edits)
        record[number].update(changed=len(edits), patch=sha(patch.read_bytes()))
    # These are the only shared source hunks. #780 changes the writer, #779 changes
    # producer and Turn initialization. The ordinary test additions are in separate classes.
    spans = {'web_alarm/turn_service.py': (291, 14, 18),
             'test_web_alarm_ordinary_application.py': (975, 6, 84)}
    assert set(left) & set(right) == set(spans) | {controls}
    merged = scratch / 'union'
    shutil.copytree(original, merged)
    for name in sorted(set(left) | set(right)):
        if name == controls:
            continue  # Keep the old guard for the pre-reconciliation negative test.
        if name in spans:
            start, old, new = spans[name]
            start -= 1
            base, constructor, security = [(p / name).read_bytes().splitlines(True)
                                           for p in (original, scratch / '779', scratch / '780')]
            assert security[:start] == base[:start] and security[start+new:] == base[start+old:]
            offset = 0 if name.startswith('web_alarm/') else 50
            pos = start + offset
            assert constructor[pos:pos+old] == base[start:start+old]
            result = constructor[:pos] + security[start:start+new] + constructor[pos+old:]
            (merged / name).write_bytes(b''.join(result))
        else:
            shutil.copyfile(scratch / ('779' if name in left else '780') / name, merged / name)
    record['shared'] = sorted(set(left) & set(right))
    record['before_reconciliation'] = {name: sha((merged / name).read_bytes()) for name in sorted(left.keys() | right.keys())}
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
