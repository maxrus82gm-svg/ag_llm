"""Verify the fifteen-file delta on clean copies. The worktree is never a patch destination."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import runpy
import sys

root = Path.cwd().resolve()
pkg = Path(__file__).resolve().parent
a = pkg.parent / 'ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001'
prev = pkg.parent / 'ASTRA-WUA-API-PROFILES-UX-20261212-001'
added = {'test_web_alarm_api_model_diagnostics.py'}
allowed = added | {'model_registry.py',
                   'rt002_multimodel_reconciliation.json',
                   'test_rt002_s1_routes.py',
                   'test_web_alarm_api_profiles.py',
                   'test_web_alarm_evm_ui.js',
                   'web_alarm/api_profiles.py',
                   'web_alarm/cloudru_transport.py',
                   'web_alarm/model_cards.py',
                   'web_alarm/ordinary_chat_bridge.py',
                   'web_alarm/ordinary_provider.py',
                   'web_alarm/server.py',
                   'web_alarm/standard_live.py',
                   'web_alarm/turn_service.py',
                   'web_alarm/ui.py'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def lf(data):
    return data.replace(b'\r\n', b'\n')


# Shared H76 canonical source fingerprint and unified-diff conventions.
def fingerprint(data):
    clean = lf(data)
    eol = 'CRLF' if b'\r\n' in data else 'LF'
    if eol == 'CRLF' and data != clean.replace(b'\n', b'\r\n'):
        eol = [i for i,line in enumerate(data.split(b'\n')) if line.endswith(b'\r')]
    return dict(bytes_sha256=sha(data), lf_sha256=sha(clean), bytes=len(data),
                blob_lf=hashlib.sha1(b'blob %d\0' % len(clean) + clean).hexdigest(),
                eol=eol)


def delta(old, new):
    return {f: dict(baseline_lf=old[f]['lf_sha256'] if f in old else None, candidate_lf=new[f]['lf_sha256'],
                    candidate_bytes=new[f]['bytes_sha256'], eol=new[f]['eol']) for f in sorted(new)
            if f not in old or old[f]['lf_sha256'] != new[f]['lf_sha256']}


def patch(before, after, files):
    chunks = []
    for name in sorted(files):
        left, right = before/name, after/name
        x = lf(left.read_bytes()).splitlines(True) if left.is_file() else []
        y = lf(right.read_bytes()).splitlines(True) if right.is_file() else []
        assert all(not lines or lines[-1].endswith(b'\n') for lines in (x, y)), name
        chunks.extend(difflib.diff_bytes(difflib.unified_diff, x, y,
                      ('a/'+name).encode() if x else b'/dev/null', ('b/'+name).encode() if y else b'/dev/null'))
    return b''.join(chunks)


def emit(path, content):
    payload = content if isinstance(content, bytes) else (json.dumps(content, ensure_ascii=False, indent=2)+'\n').encode()
    if path.exists():
        assert lf(path.read_bytes()) == payload, path.name
    else:
        with path.open('xb') as f:
            f.write(payload)


def write(tree, name, data):
    target = tree/name
    assert target.resolve().is_relative_to(tree)
    target.parent.mkdir(exist_ok=True, parents=True)
    with target.open('xb') as f:
        f.write(data)



def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scratch", type=Path)
    parser.add_argument("--baseline", type=Path, help="first build only, frozen H77 input tree")
    args = parser.parse_args()
    box = args.scratch.resolve()
    assert __debug__ and sys.version_info[:2] == (3,12)
    assert box.parent == (root/"reports/_local").resolve()
    box.mkdir(exist_ok=False)
    initial = read(prev/"sources.json")
    old = initial["files"]
    target = read(pkg/"sources.json")["files"] if (pkg/"sources.json").exists() else {}
    new = {}
    base, final = box/"base", box/"final"
    for name in sorted(set(old) | added):
        data = (root/name).read_bytes()
        if target:
            assert sha(lf(data)) == target[name]["lf_sha256"], name
            eol = target[name]["eol"]
            if isinstance(eol, list):
                data = b'\n'.join(line+(b'\r' if i in eol else b'') for i,line in enumerate(lf(data).split(b'\n')))
            else:
                data = lf(data) if eol == "LF" else lf(data).replace(b'\n', b'\r\n')
        new[name] = fingerprint(data)
        write(final, name, data)
    pin = sha(json.dumps({n:v["bytes_sha256"] for n,v in new.items()}, sort_keys=True, separators=(",",":")).encode())
    assert len(new)==459 and (not target or target==new)
    changes, reverse = delta(old,new), delta(new,old)
    assert set(changes)==allowed and set(reverse)==allowed-added
    if args.baseline:
        for name, info in old.items():
            raw = (args.baseline/name).read_bytes()
            assert sha(raw) == info["bytes_sha256"]
            write(base, name, raw)
        emit(pkg/"sources.json", dict(count=len(new), source_sha256=pin, files=new))
        emit(pkg/"changes.json", changes)
        emit(pkg/"rollback.json", reverse)
        emit(pkg/"diff.patch", patch(base,final,allowed))
        emit(pkg/"rollback.patch", patch(final,base,allowed-added))
        emit(pkg/"rollback_added.json", {n:new[n]["bytes_sha256"] for n in sorted(added)})
    assert read(pkg/"changes.json")==changes and read(pkg/"rollback.json")==reverse
    assert read(pkg/"rollback_added.json")=={n:new[n]["bytes_sha256"] for n in added}
    apply = runpy.run_path(str(a/"prepare.py"))["apply_patch"]

    def verify(tag, src, dest, path, entries):
        tool = box/tag
        write(tool, "diff.patch", lf((pkg/path).read_bytes()))
        apply.__globals__["HERE"] = tool
        apply(src, dest, entries)
        for f,v in entries.items():
            assert sha((dest/f).read_bytes()) == v["candidate_bytes"], f

    # Restoring to a fresh tree excludes the new file by construction.
    restored = box/"restored"
    verify("reverse", final, restored, "rollback.patch", reverse)
    for name, info in old.items():
        if name not in reverse:
            write(restored, name, (final/name).read_bytes())
        assert sha((restored/name).read_bytes()) == info["bytes_sha256"], name
    assert not any((restored/n).exists() for n in added)
    verify("forward", restored, box/"applied", "diff.patch", changes)
    print(json.dumps(dict(baseline=initial["source_sha256"], candidate=pin, restored=len(old),
                     rollback=len(reverse), excluded=sorted(added), forward=len(changes), result="PASS"), indent=2))


if __name__ == "__main__":
    main()
