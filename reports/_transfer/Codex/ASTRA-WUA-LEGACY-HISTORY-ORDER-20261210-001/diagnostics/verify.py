"""Run from repository root. Read only the coordinator's explicitly pinned input."""
from pathlib import Path
import hashlib as h, json, sys, shutil
pin='ced0710bdfdefd3132356a983421aa367a179bcf107bb95b98766895d7d2bcff'
rev='6dc6dd541247b094cfe336659246c56e373cf9e1'
base=Path(sys.argv[1]).resolve()
raw=(base/'input_manifest.json').read_bytes()
assert h.sha256(raw).hexdigest()==pin
m=json.loads(raw)
assert m['program_revision']==rev and len(m['files'])==455
root=base/'src'
paths={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
assert paths==set(m['files']),paths.symmetric_difference(m['files'])
sig=h.sha256()
for k,x in sorted(m['files'].items()):
    path=root/k
    assert path.resolve().is_relative_to(root)
    b=path.read_bytes()
    sig.update((k+' '+h.sha256(b).hexdigest()+'\n').encode())
    b=b.replace(b'\r\n',b'\n')
    assert x==dict(sha256_lf=h.sha256(b).hexdigest(),git_blob_sha1_lf=h.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest(),size_bytes_lf=len(b)),k
print(json.dumps(dict(program=rev,manifest_sha256=pin,verified=len(paths),extra=0,raw_bytes_tree_sha256=sig.hexdigest())))
if len(sys.argv)>2:
    dest=Path(sys.argv[2])
    assert not dest.exists()
    for k in sorted(paths):
        for layout in ('g','s'):
            if layout=='s' and not (k.startswith('web_alarm/') or '/' not in k and (k.endswith('.py') or k in ('rt002_multimodel_reconciliation.json','test_web_alarm_ultra_chat_ui.js','test_web_alarm_evm_ui.js','Start_WebAlarm_Standard.cmd','Start_WebAlarm_Test.cmd'))):
                continue
            t=dest/layout/k
            t.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(root/k,t)
            assert t.read_bytes()==(root/k).read_bytes()
