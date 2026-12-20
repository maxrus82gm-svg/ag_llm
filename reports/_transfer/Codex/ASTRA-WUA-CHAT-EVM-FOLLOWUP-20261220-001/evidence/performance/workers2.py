"""Synthetic HTTP, one immutable 2k corpus across processes. No OS cache flush."""
import os,sys,json,time,subprocess,hashlib,threading
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import ctypes
clock=time.perf_counter
begin=clock()
box=Path(os.environ['CODEX_REVIEW_SANDBOX']).resolve()
assert __debug__ and Path.cwd().resolve().is_relative_to(box.parent)
import context_storage as core
from test_web_alarm_ordinary_application import ApplicationTests
from web_alarm.server import WebAlarmApi
from web_alarm.chat_history_cache import HistoryCache
from http.client import HTTPConnection

def counters():
    mem=(ctypes.c_size_t*16)()
    mem[0]=ctypes.sizeof(mem)
    io=(ctypes.c_ulonglong*6)()
    proc=ctypes.c_void_p(-1)
    assert ctypes.windll.psapi.GetProcessMemoryInfo(proc,ctypes.byref(mem),ctypes.sizeof(mem))
    assert ctypes.windll.kernel32.GetProcessIoCounters(proc,ctypes.byref(io))
    return dict(cpu_s=time.process_time(),rss=mem[2],peak=mem[1],io=list(io))

def probe():
    from concurrent import futures
    original=futures.ThreadPoolExecutor
    n=int(sys.argv[2])
    # Vary only the size of the original batch on the synthetic copy.
    import inspect, textwrap
    source=inspect.getsource(core._cold_history_reads)
    assert 'names[offset::6]' in source and 'range(6)' in source
    source=source.replace('names[offset::6]',f'names[offset::{n}]').replace('max_workers=6',f'max_workers={n}').replace('range(6)',f'range({n})')
    exec(compile(source,'<isolated-cold-profile>','exec'),vars(core))
    case=ApplicationTests()
    case.setUp()
    try:
        reg,ws,chat=json.loads((box/'fixture.json').read_text('utf8'))
        assert Path(reg).resolve().is_relative_to(box)
        case.api=WebAlarmApi(Path(reg))
        start=clock()
        server=case.serve()
        _,headers,_=case.tokens(server)
        service=server.web_alarm_ultra_chat
        url=f'/ultra/chat/workspaces/{ws}/chats/{chat}/messages?limit=50'
        rows=[]
        orig=core._read_up_to
        tally=Counter()
        lock=threading.Lock()
        def observed(fd,limit):
            t=clock()
            b=orig(fd,limit)
            if b'"original_text"' in b:
                with lock:
                    tally['reads']+=1
                    tally['bytes']+=len(b)
                    tally['read_ms']+=1000*(clock()-t)
            return b
        native=core._winapi.ReadFile
        def observed_native(*args,**kwargs):
            t=clock()
            b,code=native(*args,**kwargs)
            if isinstance(b,bytes) and b'"original_text"' in b:
                with lock:
                    tally['reads']+=1
                    tally['bytes']+=len(b)
                    tally['read_ms']+=1000*(clock()-t)
            return b,code
        def get(label,first):
            tally.clear()
            client=HTTPConnection('127.0.0.1',server.server_port,timeout=100)
            u=url if first==1951 else url+f'&before=msg_{first+50:032d}'
            t=clock()
            try:
                client.request('GET',u,headers=headers)
                response=client.getresponse()
                raw=response.read()
                ms=(clock()-t)*1000
                assert response.status==200,response.status
            finally:client.close()
            page=json.loads(raw)
            assert page['total_messages']==2000 and page['history_state']=='complete'
            assert [int(m['message_id'][4:],10) for m in page['messages']]==list(range(first,first+50))
            assert service._history_cache.retained<=32*1024**2
            rows.append(dict(label=label,ms=round(ms,3),reads=tally['reads'],bytes=tally['bytes'],
                             read_ms=round(tally['read_ms'],2),http=len(raw),ram=service._history_cache.retained))
        before=counters()
        startup=(clock()-start)*1000
        with patch.object(core,'_read_up_to',observed),patch.object(core._winapi,'ReadFile',observed_native):
            get('cold',1951)
            assert rows[-1]['reads']==2000,rows
            if sys.argv[2]=='series':
                service._history_cache=HistoryCache()
                get('cold_cache',1951)
                for _ in range(100):get('warm',1951)
                for i in range(40):get('page',1951-50*i)
                assert not any(r['reads'] for r in rows[2:])
        print('DATA',json.dumps(dict(startup_ms=startup,import_fixture_ms=(start-begin)*1000,
              before=before,after=counters(),rows=rows)),flush=True)
    finally:
        case.doCleanups()

def run():
    case=ApplicationTests()
    case.setUp()
    try:
        ws,chat=case.create_chat('synthetic')
        root=Path(case.api.registry.get(ws).workspace_root)
        assert root.resolve().is_relative_to(box)
        wid=core.read_workspace_identity_bounded(root)['workspace_id']
        folder=root/'.ultra'/'chats'/chat/'messages'
        (box/'fixture.json').write_text(json.dumps([str(case.api.registry.storage_root),ws,chat]),'utf8')
        for i in range(int(sys.argv[1])):
            for version in (sys.argv[2:] if not i%2 else reversed(sys.argv[2:])):
                # Recreate identical bytes on new files before each fresh process.
                # The following second open drops only the application cache.
                prep=clock()
                for n in range(1,2001):
                    mid=f'msg_{n:032d}'
                    data=dict(schema_version=1,chat_id=chat,workspace_id=wid,message_id=mid,raw_seq=n,
                              created_at=f'2026-01-01T00:{n//60:02d}:{n%60:02d}Z',role='user' if n%2 else 'assistant',
                              original_text='a'+str(n)+' Проверка строки.'*8)
                    path=folder/(mid+'.json')
                    path.unlink(missing_ok=True)
                    path.write_bytes(json.dumps(data,ensure_ascii=False).encode())
                setup=(clock()-prep)*1000
                home=box.parent/'base'
                start=clock()
                child=subprocess.run([sys.executable,'-B','-X','utf8','reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py','script',str(Path(__file__).resolve()),'probe',version],
                    env={**os.environ,'PYTHONPATH':str(home)},cwd=home,timeout=230,capture_output=True)
                assert not child.returncode,child.stderr[-800:]
                result=json.loads(next(line[5:] for line in child.stdout.splitlines() if line.startswith(b'DATA ')))
                print('SAMPLE',json.dumps(dict(version=version,rep=i,fixture_ms=setup,wall_ms=(clock()-start)*1000,**result)),flush=True)
    finally:case.doCleanups()

if sys.argv[1]=='probe':probe()
else:run()


