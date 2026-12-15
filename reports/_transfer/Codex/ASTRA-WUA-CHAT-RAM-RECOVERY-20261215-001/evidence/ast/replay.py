"""Verify H85 <-> candidate without Git. Optional output must be new, under reports/_local."""
import hashlib
import json
from pathlib import Path
import re
import sys

here=Path(__file__).resolve().parents[2]
repo=here.parents[1]
old=json.loads((repo/'reports/ASTRA-WUA-CHAT-FIRST-TEXT-STREAM-20261215-001/sources.json').read_bytes())['files']
new=json.loads((here/'sources.json').read_bytes())['files']
changes=json.loads((here/'changes.json').read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def lf(b):return b.replace(b'\r\n',b'\n')
def original(b,info):
    return b.replace(b'\n',b'\r\n') if info['eol']=='CRLF' else b
assert __debug__
out=None
if len(sys.argv)>1:
    out=Path(sys.argv[1]).resolve()
    assert out.is_relative_to((repo/'reports/_local').resolve())
    out.mkdir(parents=True,exist_ok=False)
patch={}
for line in (here/'diff.patch').read_text('utf8').splitlines(keepends=True):
    if line.startswith('--- '):continue
    if line.startswith('+++ b/'):
        filename=line[6:].strip()
        assert filename in changes and filename not in patch
        patch[filename]=[]
    elif line.startswith('@@ '):
        m=re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@',line)
        i,na,j,nb=(int(x) if x is not None else 1 for x in m.groups())
        a,b=[],[]
        patch[filename].append((i-int(na!=0),j-int(nb!=0),a,b))
    elif line.startswith('\\ No newline'):
        for target in last:target[-1]=target[-1].removesuffix('\n')
    else:
        last={' ':[a,b],'+':[b],'-':[a]}[line[0]]
        for target in last:target.append(line[1:])
assert set(changes)==set(patch)

def transition(f,raw,reverse):
    src=raw.decode('utf8').splitlines(keepends=True)
    target=[]
    pos=0
    for i,j,minus,plus in patch.get(f,[]):
        if reverse:i,j,minus,plus=j,i,plus,minus
        assert src[i:i+len(minus)]==minus,(f,i)
        target.extend(src[pos:i])
        assert len(target)==j,(f,i,j)
        target.extend(plus)
        pos=i+len(minus)
    return ''.join(target+src[pos:]).encode('utf8')
for f,pin in new.items():
    path=(repo/f).resolve()
    assert path.is_relative_to(repo) and not Path(f).is_absolute()
    after=lf(path.read_bytes())
    assert sha(after)==pin['lf_sha256'],f
    before=transition(f,after,True)
    if f in old:
        assert sha(before)==old[f]['lf_sha256'],f
        if out:
            dest=(out/f).resolve()
            assert dest.is_relative_to(out)
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(original(before,old[f]))
            assert sha(lf(dest.read_bytes()))==old[f]['lf_sha256']
    else:
        assert not before and changes[f]['before'] is None,f
    assert transition(f,before,False)==after,f
print('PASS H85',len(old),'candidate',len(new),'changed',len(changes),'reverse + forward')

