"""Compare first nested append in fresh processes. Model a possible call site without editing Turn."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
import context_storage as c

def timed(fn):
    start=time.perf_counter()
    result=fn()
    return round(1000*(time.perf_counter()-start),2),result

def child(path,ch,wid,mode):
    root=Path(path)
    outside=0
    if mode=='display':
        outside,history=timed(lambda:c.read_chat_history_bounded(root,ch))
        assert len(history['messages'])==1024
    if mode=='prefetch':
        outside,_=timed(lambda:c._prefetch_raw_positions(root,wid,ch))
    def nested():
        with c._existing_workspace_writer(root,wid):
            return c.append_raw_message(root,ch,'assistant','next')['raw_seq']
    inside,n=timed(nested)
    assert n==1025
    print(json.dumps(dict(mode=mode,outside_ms=outside,session_ms=inside,seq=n)),flush=True)

if len(sys.argv)>1:
    child(*sys.argv[1:])
else:
    for mode in ('display','prefetch'):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            wid=c.ensure_workspace_storage(root)['workspace_id']
            ch=c.create_chat(root)['chat_id']
            a=c.append_raw_message(root,ch,'assistant','x'*128)
            path=Path(a.pop('path'))
            for i in range(2,1025):
                mid='msg_'+format(i,'032x')
                (path.parent/(mid+'.json')).write_bytes(c._json_bytes(dict(a,message_id=mid,raw_seq=i)))
            meta=path.parents[1]/'metadata.json'
            meta.write_bytes(c._json_bytes(dict(json.loads(meta.read_bytes()),raw_seq_reserved=1024)))
            subprocess.run([sys.executable,'-B','-X','utf8',
                'reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py',
                'script',str(Path(__file__).resolve()),d,ch,wid,mode],check=True,timeout=180)
