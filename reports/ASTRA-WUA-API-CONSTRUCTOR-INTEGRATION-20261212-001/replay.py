"""Verify the integrated diff and rollback on fresh copies. Run at repo root with Python 3.12 -B."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import runpy
import sys

import reconstruct as prior

root = Path.cwd().resolve()
pkg = Path(__file__).resolve().parent
a, b = prior.a, prior.b
sha, read, lf = prior.sha, prior.read, prior.lf
doc = 'WEB_ALARM_START.md'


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
    parser.add_argument('scratch', type=Path)
    parser.add_argument('--baseline', type=Path, help='first build only, original 455-file local snapshot')
    args = parser.parse_args()
    box = args.scratch.resolve()
    assert __debug__ and sys.version_info[:2] == (3,12)
    assert box.parent == (root/'reports/_local').resolve()
    box.mkdir(exist_ok=True)
    base, final = box/'base', box/'final'
    assert not base.exists() and not final.exists()
    initial = read(pkg/'evidence/reconstruction.json')
    old = read(a/'baseline.json')['files']
    left = read(a/'changes.json')
    right = {}
    for name, info in read(b/'evidence/sources.json')['files'].items():
        contents = (b/'snapshot'/(name+'.txt')).read_bytes()
        right[name] = dict(baseline_lf=info['base_lf'], candidate_lf=info['candidate_lf'],
                           candidate_bytes=info['candidate_sha256'], eol=fingerprint(contents)['eol'])
    touched = set(left)|set(right)
    assert len(old) == 455 and len(touched) == 14 and sorted(set(left)&set(right)) == initial['shared']
    closure = {}
    target = None if args.baseline else read(pkg/'sources.json')['files']
    for name in sorted(set(old)|touched):
        data = (root/name).read_bytes()
        if target:
            assert sha(lf(data)) == target[name]['lf_sha256'], name
            eol=target[name]['eol']
            if isinstance(eol,list):
                data=b'\n'.join(line+(b'\r' if i in eol else b'') for i,line in enumerate(lf(data).split(b'\n')))
            else:
                data = lf(data) if eol=='LF' else lf(data).replace(b'\n', b'\r\n')
            assert sha(data) == target[name]['bytes_sha256'], name
        closure[name] = fingerprint(data)
        write(final, name, data)
        if name not in touched|{doc}:
            assert old[name]['lf_sha256'] == closure[name]['lf_sha256'], name
    pin = sha(json.dumps({n:v['bytes_sha256'] for n,v in closure.items()},sort_keys=True,separators=(',',':')).encode())
    assert len(closure) == 456 and pin == '508395f292244fec04847dcafc3cd0bcc514c38cc922eb0cd565a1cf8e9d7ccd'
    apply = runpy.run_path(str(a/'prepare.py'))['apply_patch']

    def check_patch(label, source, out, diff, entries):
        tool=box/('patch-'+label)
        write(tool, 'diff.patch', lf(diff))
        apply.__globals__['HERE']=tool
        apply(source, out, entries)
        for f, v in entries.items():
            assert sha((out/f).read_bytes()) == v['candidate_bytes'], f

    if args.baseline:
        for name, info in old.items():
            content = (args.baseline/name).read_bytes()
            assert sha(content) == info['bytes_sha256'], name
            write(base, name, content)
        historical = {n:fingerprint((base/n).read_bytes()) for n in old}
        changes = {n:v for n,v in delta(historical, closure).items() if n!=doc}
        assert set(changes)==touched
        emit(pkg/'sources.json', dict(count=len(closure),source_sha256=pin,files=closure))
        emit(pkg/'changes.json', changes)
        emit(pkg/'diff.patch', patch(base, final, touched))
        emit(pkg/'rollback.json', {n:v for n,v in delta(closure,historical).items() if n!=doc})
        emit(pkg/'rollback.patch', patch(final,base,touched & set(old)))
    previous=read(pkg/'evidence/integrated/sources.json')
    previous_files=previous['files']
    assert set(previous_files)==set(closure)
    inverse=read(pkg/'rollback_783.json')
    assert inverse==delta(closure,previous_files)
    assert set(inverse)=={'web_alarm/turn_service.py','test_web_alarm_ordinary_application.py',prior.controls}
    integrated=box/'integrated'
    check_patch('input', final, integrated, (pkg/'rollback_783.patch').read_bytes(), inverse)
    for name in sorted(closure):
        if name not in inverse:
            write(integrated,name,(final/name).read_bytes())
        assert sha((integrated/name).read_bytes())==previous_files[name]['bytes_sha256']
    check_patch('continuation',integrated,box/'continuation',(pkg/'continuation.patch').read_bytes(),
                delta(previous_files,closure))
    reverse = read(pkg/'rollback.json')
    assert set(reverse) == touched & set(old) and touched-set(old)=={'test_web_alarm_api_constructor.py'}
    dest=box/'restored'
    check_patch('reverse', final, dest, (pkg/'rollback.patch').read_bytes(), reverse)
    for name, info in old.items():
        restored = (dest/name if name in reverse else final/name).read_bytes()
        if name!=doc:
            assert sha(lf(restored))==info['lf_sha256'], name
        if not args.baseline:
            write(base, name, restored)
    receipts = {}
    for label, inputs, path, entries in [('779',a,'diff.patch',left), ('780',b,'fix.patch',right)]:
        manifest = inputs/'manifest.json'
        items = read(manifest)['files']
        def matches(data, digest):
            return 'exact' if sha(data)==digest else 'lf' if sha(lf(data))==digest else (
                'crlf' if sha(lf(data).replace(b'\n',b'\r\n'))==digest else None)
        checked = {n:matches((inputs/n).read_bytes(),v['sha256'] if isinstance(v,dict) else v)
                   for n,v in items.items()}
        assert all(checked.values()) and len(checked)==initial[label]['count']
        check = matches(manifest.read_bytes(), initial[label]['manifest'])
        assert check and matches((inputs/path).read_bytes(), initial[label]['patch'])
        receipts[label]=dict(manifest=check,files=len(items),exact=sum(s=='exact' for s in checked.values()))
        check_patch(label, base, box/label, (inputs/path).read_bytes(), entries)
    changes=read(pkg/'changes.json')
    assert set(changes)==touched
    check_patch('forward', base, box/'forward', (pkg/'diff.patch').read_bytes(), changes)
    assert all((box/'forward'/n).read_bytes()==(final/n).read_bytes() for n in touched)
    print(json.dumps(dict(source_sha256=pin,inputs=receipts,forward_exact=sorted(touched),reverse_to_base=sorted(reverse),
                          input_783_exact=len(previous_files),continuation=sorted(inverse),
                          new_file_excluded=sorted(touched-set(old)),unchanged_except_document=len(old)-len(reverse)-1,
                          preserved_document=doc,baseline_bytes_verified=455 if args.baseline else None),indent=2))


if __name__ == '__main__':
    main()
