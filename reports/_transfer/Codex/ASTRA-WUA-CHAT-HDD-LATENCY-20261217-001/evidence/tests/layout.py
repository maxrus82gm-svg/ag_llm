"""Create a new source-only test tree from the known report manifest."""
import hashlib
import json
from pathlib import Path
import sys

repo = Path.cwd().resolve()
evidence = Path(__file__).resolve().parents[1]
report = evidence.parent
work = repo / 'reports/_local' / report.name
name = sys.argv[1]
assert __debug__ and name.isalnum() and name not in ('before',)
root = work / name
root.mkdir()
before = json.loads((evidence/'before.json').read_bytes())['files']
filtered = set(sys.argv[2:])
assert filtered <= before.keys()
files = {}
for path in before:
    origin = work/'before' if filtered and path not in filtered else repo
    data = (origin/path).read_bytes()
    target = root/path
    assert target.resolve().is_relative_to(root)
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_bytes(data)
    files[path] = dict(bytes_sha256=hashlib.sha256(data).hexdigest(),
                       lf_sha256=hashlib.sha256(data.replace(b'\r\n',b'\n')).hexdigest(),
                       bytes=len(data),eol='CRLF' if b'\r\n' in data else 'LF')
digest = hashlib.sha256(json.dumps({f:v['bytes_sha256'] for f,v in files.items()},sort_keys=True,separators=(',',':')).encode()).hexdigest()
(work/(name+'.json')).write_text(json.dumps(dict(count=len(files),source_sha256=digest,files=files),indent=2)+'\n',encoding='utf-8')
print(name,len(files),digest)
