"""Create isolated snapshots only under this task's directories."""
from pathlib import Path
import sys,json,hashlib
e=Path(__file__).resolve().parents[1]
repo=Path.cwd()
box=repo/'reports/_local'/e.parent.name
name=sys.argv[1]
args=sys.argv[2:]
dst=Path(args.pop(0)) if args and args[0].startswith('S:') else box
assert __debug__ and name.isalnum() and (dst==box or dst==Path('S:/_ultra_agent_test')/e.parent.name)
source=box/'base' if name=='base' and box!=dst else repo
root=dst/name
assert dst.resolve()==dst.absolute()
root.mkdir()
def sha(b):return hashlib.sha256(b).hexdigest()
pins={}
before=json.loads((e/'before.json').read_bytes())['files']
for f in before:
    data=((box/'base' if args and f not in args else source)/f).read_bytes()
    target=root/f
    assert target.resolve().is_relative_to(root)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(data)
    pins[f]=dict(bytes_sha256=sha(data),lf_sha256=sha(data.replace(b'\r\n',b'\n')),bytes=len(data),eol='CRLF' if b'\r\n' in data else 'LF')
    assert sha(target.read_bytes())==pins[f]['bytes_sha256']
digest=sha(json.dumps({f:v['bytes_sha256'] for f,v in pins.items()},sort_keys=True,separators=(',',':')).encode())
(dst/(name+'.json')).write_text(json.dumps(dict(count=len(pins),source_sha256=digest,files=pins),indent=2)+'\n','utf8')
print(name,len(pins),digest)
