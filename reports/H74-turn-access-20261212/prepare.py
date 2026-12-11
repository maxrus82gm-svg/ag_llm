"""Restore a separate H74 candidate from the reviewed local sources and supplied snapshots."""
import argparse
import hashlib
import json
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent
REPORTS = PACKAGE.parent
ROOT = REPORTS.parent

def load(path):
    return json.loads(path.read_bytes())

def digest(data):
    return hashlib.sha256(data).hexdigest()

def restore(destination):
    location = destination.resolve()
    if location.parent != (REPORTS / '_local').resolve():
        raise ValueError('Choose a new directory directly under reports/_local')
    sources = load(REPORTS / 'CODEX-WUA-H73-AST-RECONCILIATION-20261211-001' / 'source_manifest.json')['files']
    supplement = load(REPORTS / 'H74-publication-authority-fix' / 'evidence' / 'sources.json')['files']
    receipt = load(PACKAGE / 'evidence' / 'sources.json')
    changes = receipt['files']
    expected = {name: supplement.get(name, {}).get('after_lf_sha256', item['sha256_lf'])
                for name, item in sources.items()}
    closure = json.dumps(expected, sort_keys=True, separators=(',', ':')).encode()
    if len(expected) != 455 or digest(closure) != receipt['closure_sha256']:
        raise ValueError('Unrecognized H74 source closure')
    location.mkdir(exist_ok=False)
    for name, base_hash in expected.items():
        relative = Path(name)
        if relative.is_absolute() or relative.drive or '..' in relative.parts:
            raise ValueError(name)
        if name in changes:
            data = (PACKAGE / 'snapshot' / (name + '.txt')).read_bytes()
            if changes[name]['base_lf'] != base_hash or digest(data) != changes[name]['candidate_sha256']:
                raise ValueError('Candidate mismatch: ' + name)
        else:
            data = (ROOT / name).read_bytes()
            if digest(data.replace(b'\r\n', b'\n')) != base_hash:
                raise ValueError('Base mismatch: ' + name)
        target = location / 'r' / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    print(f'{len(expected)} verified files in {location / "r"}')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    restore(parser.parse_args().destination)

