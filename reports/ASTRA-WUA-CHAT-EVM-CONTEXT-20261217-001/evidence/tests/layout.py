from pathlib import Path
import sys,hashlib,json
repo=Path.cwd()
task=Path(__file__).resolve().parents[2].name
box=repo/'reports/_local'/task
h=repo/'reports/ASTRA-WUA-CHAT-RECOVERY-LATENCY-20261216-001'
reference=json.loads((h/'sources.json').read_bytes())['files']
out=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else box
name=sys.argv[1]
assert __debug__ and name.isalnum() and (out==box or out.name in (task,'ssd87'))
origin=box/'base' if name=='base' and out!=box else repo
root=out/name
root.mkdir(parents=True,exist_ok=False)
files=list(reference)
if name!='base':files.extend(n for n in ('web_alarm/chat_context_limits.py','test_web_alarm_chat_context_limits.py') if (repo/n).is_file())
def sha(b):return hashlib.sha256(b).hexdigest()
pins={}
for f in sorted(files):
    p=root/f
    p.parent.mkdir(parents=True,exist_ok=True)
    b=(origin/f).read_bytes()
    item=dict(bytes_sha256=sha(b),lf_sha256=sha(b.replace(b'\r\n',b'\n')),bytes=len(b),eol='CRLF' if b'\r\n' in b else 'LF')
    if name=='base' and f!='tools/task_history.py':assert item['lf_sha256']==reference[f]['lf_sha256'],f
    pins[f]=item
    p.write_bytes(b)
assert all(sha((root/f).read_bytes())==v['bytes_sha256'] for f,v in pins.items())
digest=sha(json.dumps({f:v['bytes_sha256'] for f,v in pins.items()},sort_keys=True,separators=(',',':')).encode())
(out/(name+'.json')).write_text(json.dumps(dict(count=len(pins),source_sha256=digest,files=pins),indent=2)+'\n','utf8')
print(name,len(pins),digest,flush=True)

