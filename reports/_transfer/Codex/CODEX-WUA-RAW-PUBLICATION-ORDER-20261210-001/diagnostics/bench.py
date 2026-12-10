"""Disposable synthetic histories. Measure lock delays separately from scheduling and setup."""
import contextlib, json, statistics, tempfile, time, threading
from pathlib import Path
from unittest.mock import patch
import context_storage as c

def timed(fn):
    start=time.perf_counter_ns()
    result=fn()
    return round((time.perf_counter_ns()-start)/1e6,3),result

def measure(n):
    with tempfile.TemporaryDirectory() as d:
        r=Path(d)
        wid=c.ensure_workspace_storage(r)['workspace_id']
        ch=c.create_chat(r)['chat_id']
        other=c.create_chat(r)['chat_id']
        folder=r/'.ultra/chats'/ch/'messages'
        sample=c.commit_raw_message(r,ch,'msg_'+'1'*32,'assistant','x'*128)
        numbered='raw_seq' in sample
        sample.pop('path')
        sample.pop('created')
        for i in range(2,n+1):
            mid='msg_'+format(i,'032x')
            item=dict(sample,message_id=mid)
            if numbered: item['raw_seq']=i
            (folder/(mid+'.json')).write_bytes(c._json_bytes(item))
        if numbered:
            meta=folder.parent/'metadata.json'
            meta.write_bytes(c._json_bytes(dict(json.loads(meta.read_bytes()),raw_seq_reserved=n)))
        read_ms=[]
        if n<=2000:
            for _ in range(3):
                ms,page=timed(lambda:c.read_chat_history_bounded(r,ch))
                assert len(page['messages'])==n and not page['excluded']
                read_ms.append(ms)
        # Another thread uses the actual Workspace byte lock on a different chat.
        # Release it to contend only after the measured writer owns that lock.
        lock=c._workspace_writer_lock
        def contested():
            start=threading.Event()
            ready=threading.Event()
            delays=[]
            def peer():
                assert start.wait(60)
                t=time.perf_counter_ns()
                ready.set()
                with c._existing_workspace_writer(r,wid) as w:
                    delays.append(round((time.perf_counter_ns()-t)/1e6,3))
                    c._require_chat_for_write(w,other)
            @contextlib.contextmanager
            def measured(anchor):
                with lock(anchor):
                    if threading.current_thread() is threading.main_thread():
                        start.set()
                        assert ready.wait(30)
                    yield
            t=threading.Thread(target=peer)
            with patch.object(c,'_workspace_writer_lock',measured):
                t.start()
                elapsed,rec=timed(lambda:c.append_raw_message(r,ch,'assistant','x'*128))
                t.join(120)
            assert not t.is_alive() and len(delays)==1
            return elapsed,delays[0],rec.get('raw_seq')
        cold=contested()
        warm=[contested() for _ in range(12)]
        if numbered:
            assert [v[2] for v in [cold,*warm]]==list(range(n+1,n+14))
        print(json.dumps(dict(n=n,numbered=numbered,read_ms=read_ms,first_append_ms=cold[0],
             first_wait_ms=cold[1],warm_append_ms=[v[0] for v in warm],warm_wait_ms=[v[1] for v in warm],
             warm_append_median_ms=statistics.median(v[0] for v in warm),
             warm_wait_median_ms=statistics.median(v[1] for v in warm))),flush=True)
for n in (32,256,1024,2100): measure(n)
