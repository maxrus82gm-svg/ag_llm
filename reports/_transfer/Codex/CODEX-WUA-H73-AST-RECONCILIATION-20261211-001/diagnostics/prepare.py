"""Build disposable H73 source copies from the prior manifest and candidate report."""
import argparse
import ast
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent
H73 = PACKAGE.parent / 'CODEX-WUA-RAW-COLD-TURN-LOCK-20261210-001'
PIN_FILE = 'rt002_multimodel_reconciliation.json'
MODULE = 'web_alarm.turn_service'
TURN_FILE = 'web_alarm/turn_service.py'
TEST_FILE = 'test_web_alarm_ordinary_application.py'
OLD_HASH = '4dd412b5bdb80a870b1f26f075d73323ec0de86d75c33272cfc188dada350f96'
H73_HASH = '89316971735b71034850a3bd0ab6eaafebf7ee40e6f708cd29816dc102db9585'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def content_hash(path):
    return digest(path.read_bytes().replace(b'\r\n', b'\n'))

def module_hash(path):
    tree = ast.parse(path.read_text(encoding='utf-8-sig'))
    return digest(ast.dump(tree, include_attributes=False).encode('utf-8'))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scratch', type=Path)
    args = parser.parse_args()
    scratch = args.scratch.resolve()
    repo = Path.cwd()
    if scratch.parent != (repo / 'reports/_local').resolve():
        parser.error('choose a new directory directly under reports/_local')
    previous = json.loads((H73 / 'source_manifest.json').read_text(encoding='utf8'))
    files = previous['files']
    assert len(files) == 455
    paths = {name: repo / name for name in files}
    # A previously delivered H74 test can be present in the working source tree.
    if content_hash(paths[TEST_FILE]) != files[TEST_FILE]['sha256_lf']:
        delivered = json.loads((PACKAGE / 'source_manifest.json').read_text(encoding='utf8'))
        assert content_hash(paths[TEST_FILE]) == delivered['files'][TEST_FILE]['sha256_lf']
        saved = H73 / 'snapshot' / (TEST_FILE + '.txt')
        assert content_hash(saved) == files[TEST_FILE]['sha256_lf']
        paths[TEST_FILE] = saved
    assert all(content_hash(paths[n]) == ref['sha256_lf'] for n, ref in files.items())
    assert module_hash(paths[TURN_FILE]) == H73_HASH
    pin = paths[PIN_FILE].read_bytes()
    reference = json.loads(pin)['policy_gates']
    assert reference[MODULE] == OLD_HASH and pin.count(OLD_HASH.encode()) == 1
    scratch.mkdir(exist_ok=False)
    for name, path in paths.items():
        data = path.read_bytes()
        if path != repo / name and previous['changed'][name]['eol'] == 'CRLF':
            data = data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
        for layout in ('g', 'v', 'r'):
            dest = scratch / layout / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            if layout == 'v' and name == PIN_FILE:
                # A disposable gate calibration. Production and the shipped reference are inputs.
                dest.write_bytes(data.replace(OLD_HASH.encode(), H73_HASH.encode()))
            else:
                dest.write_bytes(data)
    updated = json.loads((scratch / 'v' / PIN_FILE).read_bytes())
    updated['policy_gates'][MODULE] = OLD_HASH
    assert updated == json.loads(pin)
    delta = PACKAGE / 'snapshot' / (TEST_FILE + '.txt')
    if delta.exists():
        target = scratch / 'r' / TEST_FILE
        data = delta.read_bytes().replace(b'\r\n', b'\n')
        if previous['changed'][TEST_FILE]['eol'] == 'CRLF':
            data = data.replace(b'\n', b'\r\n')
        final = json.loads((PACKAGE / 'source_manifest.json').read_text(encoding='utf8'))
        assert digest(data) == final['changed'][TEST_FILE]['after_bytes_sha256']
        target.write_bytes(data)
    print('H73 closure 455. g shipped / v one reference in disposable copy / r regression.')

if __name__ == '__main__':
    main()
