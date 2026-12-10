"""Offline replay from either exact LF tree. Never writes to the source files."""
from pathlib import Path
import argparse, hashlib, json, re

here=Path(__file__).resolve().parent
package=here.parent
get=lambda n:json.loads((package/n).read_text(encoding='utf-8-sig'))
base=get('baseline.json')['files']
source=get('source_manifest.json')
delta=source['changed']
sha=lambda b:hashlib.sha256(b).hexdigest()
lf=lambda p:p.read_bytes().replace(b'\r\n',b'\n')

def apply(lines,hunks,reverse):
    i=0
    out=[]
    while hunks:
        match=re.fullmatch(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n',hunks.pop(0))
        assert match
        start,old,end,new=(int(x or 1) for x in match.groups())
        if reverse: start,old,end,new=end,new,start,old
        assert start-1>=i
        out.extend(lines[i:start-1])
        i=start-1
        assert len(out)==end-1
        while hunks and not hunks[0].startswith('@@ '):
            line=hunks.pop(0)
            assert line[:1] in ' +-'
            if line[0]!=('-' if reverse else '+'):
                assert lines[i]==line[1:]
                i+=1
            if line[0]!=('+' if reverse else '-'): out.append(line[1:])
        assert i==start-1+old and len(out)==end-1+new
    return ''.join(out+lines[i:]).encode()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('scratch',nargs='?',help='new directory below reports/_local, omit to verify only')
    parser.add_argument('--original',action='store_true',help='g and s contain original sources for the H72 baseline')
    opt=parser.parse_args()
    assert __debug__ and len(base)==455 and sha((package/'baseline.json').read_bytes())==source['baseline_sha256']
    chunks=(package/'raw-cold.patch').read_text(encoding='utf8').split('--- a/')
    assert not chunks.pop(0)
    diffs={}
    for chunk in chunks:
        name,plus,*body=chunk.splitlines(True)
        name=name.strip()
        assert plus=='+++ b/'+name+'\n' and name not in diffs
        diffs[name]=body
    assert len(delta)==9 and set(diffs)==set(delta)
    target=Path(opt.scratch).resolve() if opt.scratch else None
    if target:
        assert target.parent==(Path.cwd()/'reports/_local').resolve()
        target.mkdir(parents=True,exist_ok=False)
    for n,item in base.items():
        assert not Path(n).is_absolute() and '..' not in Path(n).parts
        a=b=lf(Path(n))
        if n in delta:
            b=lf(package/'snapshot'/(n+'.txt'))
            assert sha(a) in (item['sha256_lf'],source['files'][n]['sha256_lf'])
            a=apply(b.decode().splitlines(True),diffs[n].copy(),True)
            assert apply(a.decode().splitlines(True),diffs[n].copy(),False)==b
        for data,ref in [(a,item),(b,source['files'][n])]:
            assert len(data)==ref['size_bytes_lf'] and sha(data)==ref['sha256_lf'],n
            assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==ref['git_blob_sha1_lf']
        if n in delta:
            if delta[n]['eol']=='CRLF': a,b=(d.replace(b'\n',b'\r\n') for d in (a,b))
            assert sha(a)==delta[n]['before_bytes_sha256'] and sha(b)==delta[n]['after_bytes_sha256']
        else:
            a=b=Path(n).read_bytes()
        if target:
            for layout in ['s','g','r','m','x','a']:
                if layout=='s' and n not in source['standard_layout']: continue
                original=(layout=='r' and n in ('context_storage.py','web_alarm/turn_service.py','web_alarm/agent_loop.py')) or (opt.original and layout in ['s','g'])
                dest=target/layout/n
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(a if original else b)
    if target:
        for helper in ['test_cloudru_oracle_controls.py']:
            (target/'m'/helper).write_bytes((here/helper).read_bytes())
    print('455 LF identities verified, nine exact bidirectional patches, STANDARD',len(source['standard_layout']))
if __name__=='__main__': main()
