"""Exercise the same outer Workspace session used by Turn. No transport or UI."""
from pathlib import Path
import tempfile, time, threading, json
from concurrent.futures import ThreadPoolExecutor
import context_storage as c

def sample(n):
    with tempfile.TemporaryDirectory() as d:
        r=Path(d)
        wid=c.ensure_workspace_storage(r)['workspace_id']
        ch=c.create_chat(r)['chat_id']
        other=c.create_chat(r)['chat_id']
        a=c.append_raw_message(r,ch,'assistant','x'*128)
        path=Path(a.pop('path'))
        for i in range(2,n+1):
            mid='msg_'+format(i,'032x')
            (path.parent/(mid+'.json')).write_bytes(c._json_bytes(dict(a,message_id=mid,raw_seq=i)))
        meta=path.parents[1]/'metadata.json'
        meta.write_bytes(c._json_bytes(dict(json.loads(meta.read_bytes()),raw_seq_reserved=n)))
        def contender(ready):
            begin=time.monotonic()
            ready.set()
            try:
                with c._existing_workspace_writer(r,wid) as w:
                    elapsed=time.monotonic()-begin
                    c._require_chat_for_write(w,other)
                    return 'acquired',round(elapsed*1000,2)
            except c.WorkspaceBusyError:
                return 'busy',round((time.monotonic()-begin)*1000,2)
        with ThreadPoolExecutor(1) as pool:
            for i in range(2):
                ready=threading.Event()
                with c._existing_workspace_writer(r,wid):
                    future=pool.submit(contender,ready)
                    assert ready.wait(30)
                    start=time.monotonic()
                    result=c.append_raw_message(r,ch,'assistant','next')
                    elapsed=time.monotonic()-start
                    assert result['raw_seq']==n+i+1
                status,wait=future.result(60)
                print(json.dumps(dict(n=n,cache='warm' if i else 'cold',seq=result['raw_seq'],
                    append_ms=round(elapsed*1000,2),peer=status,wait_ms=wait)),flush=True)
for size in (1024,2100): sample(size)
