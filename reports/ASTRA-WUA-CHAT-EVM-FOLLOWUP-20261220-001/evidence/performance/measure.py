"""Instrument the original browser, HTTP, Turn, RAW and ledger paths on synthetic Windows data."""
import asyncio
import contextlib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import httpx
import context_storage as core
from test_web_alarm_ordinary_application import CloudRuApplicationTests
from web_alarm.server import UI_VERSION, _JsonHandler
from web_alarm.cloudru_transport import BASE_URL, WIRE_MODEL, MODEL_ID
from web_alarm.turn_service import TurnService as T
from web_alarm.ordinary_chat_bridge import OrdinaryCoreAdapter
from ultra_budget_ledger import BudgetLedger

clock = time.perf_counter
here = Path(__file__).resolve().parent
output = Path(sys.argv[1]).resolve()
assert __debug__ and output.parent == Path.cwd().parent and os.environ.get("CODEX_REVIEW_SANDBOX")
profile = Path(os.environ["CODEX_REVIEW_SANDBOX"]) / "edge"
assert not profile.exists()
output.mkdir(exist_ok=False)
baseline = Path.cwd().name == "base"
# Labels and text represent only synthetic fixtures, never working messages.
network = "Network" in output.name
lookup = False
recover = "Recovery" in output.name
cases = [dict(name="recover",accept=4,gap=8)] if recover else [dict(name="large-cold",accept=10 if lookup else 5,gap=4 if lookup else 2.7)]
rows = []
keys = []
local = threading.local()
posts = []


def row():
    return getattr(local, "trace", None)


def stamp(target, tag):
    target["ms"].setdefault(tag, round((clock()-target["start"])*1000, 3))


def wait(target, key):
    if key in target["case"]:
        stamp(target, key+"_hold")
        time.sleep(target["case"][key])
        stamp(target, key+"_released")


from web_alarm.turn_service import _TurnAdmission
from web_alarm.ordinary_provider import OrdinaryProviderFactory
from web_alarm.standard_live import prepare_personal_chat
from gigachat_runtime import ProviderSession, LiveApproval, ModelContract, MODELS_URL, CHAT_URL, OAUTH_URL
import gigachat_runtime as direct
from model_registry import get_model_spec

kind = next(k for k in ('Pro','Ultra','Cloud') if k in output.name)
cloud = kind=='Cloud'
mid = {'Pro':'gigachat_2_pro','Ultra':'gigachat_ultra','Cloud':MODEL_ID}[kind]
physical = WIRE_MODEL if cloud else get_model_spec(mid).provider_model_id
cases = []
roots = {}
gates = {}
short = 'Short' in output.name
usage = dict(prompt_tokens=7,completion_tokens=5,total_tokens=12)


def record(tag):
    if row(): stamp(row(),tag)


def contents(case):
    return [case['first']] + [' часть '+str(i)+(' Пример промежуточного текста. '*1 if case['long'] else '') for i in range(24 if case['long'] else 2)]+[' ФИНИШ']


class Stream(httpx.AsyncByteStream):
    def __init__(self, trace, stream):
        self.trace, self.stream = trace, stream

    async def __aiter__(self):
        tr=self.trace
        case=tr['case']
        def event(choice):
            return ('data: '+json.dumps(dict(model=physical,choices=[choice]),ensure_ascii=False)+'\r\n\r\n').encode()
        import queue
        assert self.stream
        pending=queue.Queue()
        pieces=contents(case)
        origin=clock()
        def produce():
            tr['emitted_ms']=[]
            for i,text in enumerate(pieces):
                due=origin+.115+.061*i
                time.sleep(max(0,due-clock()))
                tr['emitted_ms'].append(round((clock()-origin)*1000,3))
                pending.put(event(dict(index=0,delta=dict(content=text))))
        producer=threading.Thread(target=produce,daemon=True)
        producer.start()
        record('first_byte')
        yield event(dict(index=0,delta={'role':'assistant','content':''}))
        for i in range(len(pieces)):
            chunk=await asyncio.to_thread(pending.get,True,6)
            if i==0:record('first_content')
            yield chunk
        producer.join()
        record('last_content')
        tr['scheduled_last_ms']=115+(len(contents(case))-1)*61
        if self.stream:
            yield event(dict(index=0,delta={},finish_reason='stop'))
            yield ('data: '+json.dumps(dict(model=physical,choices=[],usage=usage))+'\n\ndata: [DONE]\n\n').encode()
        else:
            record('first_content')
            yield json.dumps(dict(model=physical,choices=[dict(message=dict(role='assistant',content=''.join(contents(case))),finish_reason='stop')],usage=usage),ensure_ascii=False).encode()
        record('body_end')


async def exchange(req):
    endpoint=str(req.url)
    if not cloud and endpoint==OAUTH_URL:
        record('oauth_exchange')
        return httpx.Response(200,json=dict(access_token='SYNTHETIC-token',expires_at=int((time.time()+900)*1000)))
    if not cloud and endpoint==MODELS_URL:
        return httpx.Response(200,json={'data':[dict(id=physical)]})
    assert req.method=='POST' and endpoint==(BASE_URL+'/chat/completions' if cloud else CHAT_URL)
    tr=row()
    record('provider_post')
    data=json.loads(req.content)
    assert tr and data['model']==physical and type(data['stream']) is bool
    assert data['messages'][-1]['content']==tr['case']['input']
    tr.update(stream=data['stream'],wire_bytes=len(req.content),wire_sha256=hashlib.sha256(req.content).hexdigest())
    posts.append(tr['request'])
    await asyncio.sleep(.062)
    record('headers')
    return httpx.Response(200,headers={'content-type':'text/event-stream' if tr['stream'] else 'application/json'},stream=Stream(tr,tr['stream']))


c = CloudRuApplicationTests("test_standard_uses_configured_cloudru_through_shared_turn")
c.setUp()
c.key='SYNTHETIC-screen-82'
try:
    with contextlib.ExitStack() as stack:
        def replace(obj, name, fun):
            stack.enter_context(patch.object(obj, name, fun))
        stack.enter_context(patch("web_alarm.cloudru_transport.httpx.AsyncHTTPTransport",
                                  side_effect=lambda **opts:httpx.MockTransport(exchange)))
        # Include the seed POST and the fallback error response in the timing trace.
        # Record no URL, headers, body or credentials. Let every exception propagate.
        import traceback
        run_http, send_json = _JsonHandler._run, _JsonHandler._send_json
        def trace_http(self, *args, **kwargs):
            self._clock84 = time.time_ns() // 1000000
            if self.command=='GET' and self.path.startswith('/__bench85/'):
                action=self.path.rsplit('/',1)[1]
                if action=='clock':return self._send_json(200,{'t':clock()*1000})
                if action.startswith('release'):
                    i=int(action[7:])
                    assert 'barrier' in rows[i]['ms'] and 'body_end' not in rows[i]['ms']
                    gates[i].set()
                    return self._send_json(200,{'ok':True})
                if action.startswith('hold'):
                    i=int(action[4:])
                    return self._send_json(200,{'held':i<len(rows) and 'barrier' in rows[i]['ms'] and 'released' not in rows[i]['ms']})
            return run_http(self, *args, **kwargs)
        def trace_write(self, *args, **kwargs):
            before_write = time.time_ns() // 1000000
            path = self.path.partition("?")[0]
            kind = "by-key" if "/by-key/" in path else path.rpartition("/")[2]
            try:
                return send_json(self, *args, **kwargs)
            except OSError as exc:
                when = time.time_ns() // 1000000
                print("WRITE_FAILURE", json.dumps(dict(
                    method=self.command, kind=kind if kind in {"by-key","messages","turns","capability","latest"} else "other",
                    start_ms=getattr(self,"_clock84",None), write_ms=before_write, end_ms=when,
                    error=type(exc).__name__, winerror=getattr(exc,"winerror",None),
                    phase=[(x.name,x.lineno) for x in traceback.extract_tb(exc.__traceback__)])), flush=True)
                raise
        replace(_JsonHandler, "_run", trace_http)
        replace(_JsonHandler, "_send_json", trace_write)

        record_personal,home,home_id=prepare_personal_chat(c.api)
        _, group=c.service.create_workspace({'title':'Synthetic project'})
        ws=group['wa_workspace_id']
        personal=record_personal.workspace_id
        factory=None
        if cloud:
            c.api.model_cards.save_external_api(dict(base_revision=c.api.model_cards.external_api()['revision'],
                                                 title='Synthetic STANDARD',api_key=c.key,timeout_seconds=30))
        else:
            approval=LiveApproval(uuid4().hex,'SYNTHETIC GO','SYNTHETIC review',uuid4().hex,
                'GIGACHAT_API_PERS',time.time()+3600,(ModelContract(mid,32768,4096,(physical,physical+':1.0'),'SYNTHETIC bounds'),),
                32,2,32,500000)
            session=ProviderSession.offline(home,home_id,approval,httpx.MockTransport(exchange))
            c.addCleanup(session.close)
            asyncio.run(session.discover_models())
            factory=OrdinaryProviderFactory.for_session(c.api.registry,session)
        server=c.serve(ordinary_factory=factory)
        server.web_alarm_instance={'profile':'standard','ui_version':UI_VERSION}
        server.web_alarm_launch=SimpleNamespace(standard=True)
        service=server.web_alarm_ultra_chat
        cap,read,write=c.tokens(server)
        print('ROUTE',kind,'selected',[(m['model_id'],m['availability']) for m in cap['models'] if m['model_id']==mid],flush=True)
        loaded='Peer' in output.name
        peer_urls={}
        for rep in range(1):
            for area in (['personal'] if short else ['personal','workspace']):
                target=personal if area=='personal' else ws
                if loaded:
                    peer_id='chat_'+uuid4().hex
                    url='/ultra/chat/workspaces/'+target+'/chats'
                    status,_=c.http(server,'POST',url,dict(chat_id=peer_id,initialize_workspace=True),write)
                    assert status==201
                    root,wid=service._writable_workspace(core,target)
                    for i in range(51):
                        msg=f'msg_{i+1:032d}'
                        raw=dict(schema_version=1,chat_id=peer_id,workspace_id=wid,message_id=msg,
                                 role='user',raw_seq=i+1,created_at='2026-01-01T00:00:00Z',original_text='parallel '+str(i))
                        (Path(root)/'.ultra'/'chats'/peer_id/'messages'/(msg+'.json')).write_bytes(json.dumps(raw).encode())
                    peer_urls[target]=url+'/'+peer_id+'/messages?limit=50'
                for filled in [False]:
                    for long in ([True] if short else [True,False]):
                        base='/ultra/chat/workspaces/'+target+'/chats'
                        cid='chat_'+uuid4().hex
                        status,data=c.http(server,'POST',base,dict(chat_id=cid,initialize_workspace=True),write)
                        assert status==201,(status,list(data))
                        root,wid=service._writable_workspace(core,target)
                        status,data=c.http(server,'POST',base+'/'+cid+'/model',dict(model_ref=mid),write)
                        assert status==200,(status,list(data))
                        if cloud and 'Matched' in output.name:
                            status,data=c.http(server,'POST',base+'/'+cid+'/settings',
                                dict(answer_tokens=128,compression_threshold_tokens=250000),write)
                            assert status==200 and data['settings']['answer_tokens']==128
                        if filled:
                            for num in range(26):core.append_raw_message(root,cid,'user','archive '+str(num))
                        roots[cid]=(root,wid,core.read_chat_history_bounded(root,cid)['messages'])
                        for repeat in ([False] if short else [False,True]):
                            i=len(cases)
                            gate=False
                            gates[i]=threading.Event()
                            cases.append(dict(i=i,route=kind,area=area,rep=rep,ws=target,cid=cid,model=mid,filled=filled,long=long,
                                 repeat=repeat,gate=gate,input='Измерение '+kind+' №'+str(i),first='Начало 🌱 '+kind+' №'+str(i)+' ·'))
        import ctypes
        def ram():
            data=(ctypes.c_size_t*16)()
            data[0]=ctypes.sizeof(data)
            if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(data),ctypes.sizeof(data)):return data[2]
        def read_peer(tr,done):
            path=peer_urls[tr['case']['ws']]
            while not done.is_set():
                t=clock()
                try:
                    code,data=c.http(server,'GET',path,headers=read)
                    assert code==200 and len(data['messages'])==50 and data['total_messages']==51
                except Exception:
                    tr['peer_error']=True
                    return
                tr['peer_ms'].append(round(1000*(clock()-t),2))
                done.wait(.16)
        request = _JsonHandler._ultra_chat_request
        def trace_request(self,path):
            if self.command=='POST' and path.endswith('/turns'):
                tr=dict(case=cases[len(rows)],start=clock(),ms={'http_in':0},locks=[],saves=[])
                io=(ctypes.c_ulonglong*6)()
                ctypes.windll.kernel32.GetProcessIoCounters(ctypes.c_void_p(-1),ctypes.byref(io))
                tr['io_start']=list(io)
                rows.append(tr)
                tr['cpu_start']=time.process_time()
                tr['peer_ms']=[]
                done=threading.Event()
                if loaded:
                    neighbor=threading.Thread(target=read_peer,args=(tr,done),daemon=True)
                    neighbor.start()
                local.trace=tr
                try:return request(self,path)
                finally:
                    done.set()
                    tr['cpu_ms']=round((time.process_time()-tr['cpu_start'])*1000,3)
                    stamp(tr,'http_out')
                    local.trace=None
            return request(self,path)
        replace(_JsonHandler,'_ultra_chat_request',trace_request)
        submit=T.submit
        def trace_submit(self,root,wid,cid,body):
            tr=row()
            stamp(tr,'submit')
            tr['cid']=cid
            keys.append(body['idempotency_key'])
            tr['request']=hashlib.sha256(keys[-1].encode()).hexdigest()[:16]
            assert cid==tr['case']['cid'] and body['model_ref']==mid
            result=submit(self,root,wid,cid,body)
            tr["ids"] = [result["user_message_id"],result["assistant_message_id"]]
            stamp(tr,"submit_end")
            tr["final"]=result["state"]
            import ctypes
            io=(ctypes.c_ulonglong*6)()
            ctypes.windll.kernel32.GetProcessIoCounters(ctypes.c_void_p(-1),ctypes.byref(io))
            tr['io_end']=list(io)
            tr['ram']=ram()
            tr['writer']=getattr(self,'_last_writer_metrics',None)
            return result
        replace(T,"submit",trace_submit)
        writer_lock=core._workspace_writer_lock
        @contextlib.contextmanager
        def observed_lock(*args,**kwargs):
            tr=row()
            t0=clock()
            with writer_lock(*args,**kwargs) as obj:
                t1=clock()
                try:
                    yield obj
                finally:
                    if tr is not None:
                        tr["locks"].append([round((t0-tr["start"])*1000,3),round((t1-t0)*1000,3),round((clock()-t1)*1000,3)])
        replace(core,"_workspace_writer_lock",observed_lock)
        def timed(obj,name,tag,delay=None):
            orig=getattr(obj,name)
            def capture(*args,**kwargs):
                tr=row()
                if not tr:
                    return orig(*args,**kwargs)
                stamp(tr,tag)
                if delay:wait(tr,delay)
                try:
                    return orig(*args,**kwargs)
                except Exception as exc:
                    print("failure",tag,type(exc).__name__,[f.lineno for f in __import__("traceback").extract_tb(exc.__traceback__)],flush=True)
                    raise
                finally:
                    stamp(tr,tag+"_end")
            replace(obj,name,capture)
        timed(service,"_submit_cloudru","cloud_check")
        timed(service,"_chat_context","context")
        timed(service,"_writable_workspace","access")
        timed(service,"chat_model","select")
        timed(OrdinaryCoreAdapter,"wire","serialize")
        timed(T,"_verify_offline_binding","binding")
        timed(T,"_execute","execute")
        timed(T,"_execute_bound","execution_lock")
        timed(OrdinaryCoreAdapter,"freeze","prepare","prepare")
        timed(T,"_ordinary_admit","admit")
        timed(T,"_ordinary_terminal","account")
        timed(BudgetLedger,"reserve","reserve")
        timed(BudgetLedger,"mark_sent","sent")
        timed(BudgetLedger,"terminal","terminal")
        timed(service,"_publish_card_result","evm")
        commit=T._commit
        def trace_commit(root,turn,role,text):
            tr=row()
            if tr:
                stamp(tr,role+"_raw")
                if role=="assistant":wait(tr,"save")
            r=commit(root,turn,role,text)
            if tr:stamp(tr,role+"_raw_end")
            return r
        replace(T,"_commit",staticmethod(trace_commit))
        save=T._save
        def trace_save(root,turn):
            r=save(root,turn)
            if row():
                stamp(row(),"saved_"+turn["state"])
                row()["saves"].append(turn["state"])
            return r
        replace(T,"_save",staticmethod(trace_save))
        event=T._event
        def trace_event(root,turn,name,payload):
            r=event(root,turn,name,payload)
            if row():stamp(row(),name)
            return r
        replace(T,"_event",staticmethod(trace_event))
        messages=service.messages
        def history(wid,cid,*args,**kwargs):
            tr=rows[-1] if rows else None
            capture=tr and tr.get("cid")==cid and "saved_SUCCEEDED" in tr["ms"] and "history" not in tr["ms"]
            if capture:
                stamp(tr,"history")
                wait(tr,"history")
            data=messages(wid,cid,*args,**kwargs)
            if Path.cwd().name=='render' and 'total_messages' in data:
                data['page'].update(offset=data['total_messages']-len(data['messages']),version=str(data['total_messages']))
            if capture:stamp(tr,"history_end")
            return data
        replace(service,"messages",history)

        import run_store
        create_summary = run_store.create_run_summary
        def trace_new_summary(*args, **kwargs):
            result = create_summary(*args, **kwargs)
            tr = row()
            if tr is not None and kwargs.get("initial_turn") is not None:
                stamp(tr, "saved_ACCEPTING")
                tr["saves"].append("ACCEPTING")
            return result
        replace(run_store, "create_run_summary", trace_new_summary)
        def count(obj,name):
            fn=getattr(obj,name)
            def observed(*args,**kw):
                t=clock()
                try:return fn(*args,**kw)
                finally:
                    if row():
                        n=row().setdefault("cost",{}).setdefault(name,[0,0])
                        elapsed=round((clock()-t)*1000,3)
                        n[0]+=1;n[1]+=elapsed
                        if name in {'_atomic_json', '_replace_verified'}:
                            file=Path(args[0]).name if name=='_atomic_json' else args[1][-1]
                            tag=file if file in {'summary.json', 'index.json', 'metadata.json', 'records.pending.json'} else ('RAW' if name=='_replace_verified' and file.startswith('msg_') else 'other')
                            row().setdefault("writes",[]).append((tag,round((t-row()["start"])*1000,2),elapsed))
                        if name in {'_load','_engine_id','_cloudru_ready','external_fixture_key'} and obj is not T:
                            row().setdefault("checks",[]).append((name,round((t-row()["start"])*1000,2),elapsed))
            replace(obj,name,staticmethod(observed) if obj is T and name=='_raw' else observed)
        for obj,names in [(core,['_read_file_bounded','read_chat_history_bounded']), (run_store,['_atomic_json','_read_bytes','load_run_summary','load_workspace_run_index','append_run_record']),(_TurnAdmission,['cancelled']), (T,['_load','_view','_records','_raw'])]:
            for n in names:
                if hasattr(obj,n):count(obj,n)
        from web_alarm.model_cards import ModelCards
        from web_alarm.ordinary_provider import OrdinaryApplicationChatService
        import ultra_budget_ledger
        for obj,names in [(core,["_replace_verified","_read_history_payloads","_require_chat_for_write"]),
                          (BudgetLedger,["_load","_identity"]),(ultra_budget_ledger,["_engine_id","_replay"]),
                          (OrdinaryApplicationChatService,["_cloudru_ready","_writable_workspace","_prepare_standard_turn"]),
                          (ModelCards,["_settings","is_enabled","_external_snapshot","external_fixture_key"])]:
            for n in names:
                if hasattr(obj,n): count(obj,n)
        count(os,'fsync')
        publish=_TurnAdmission.publish_content
        def trace_publish(self,*a):
            r=publish(self,*a)
            if a[-1].strip():
                record('publish')
                tr=row()
                item=getattr(self,'_draft',None)
                if item and item.process:
                    mem=(ctypes.c_size_t*16)()
                    mem[0]=ctypes.sizeof(mem)
                    if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(item.process._handle)),ctypes.byref(mem),ctypes.sizeof(mem)):
                        tr['child_rss']=max(tr.get('child_rss',0),mem[2])
            return r
        replace(_TurnAdmission,'publish_content',trace_publish)
        oauth=direct.get_access_token
        async def auth(*a,**kw):
            record('auth')
            result=await oauth(*a,**kw)
            record('auth_end')
            return result
        replace(direct,'get_access_token',auth)
        timed(_TurnAdmission,'check','recheck')
        import web_alarm.chat_recovery_writer as rw
        original=rw.Draft._close
        def instrumented(args,**kw):
            assert args[1:4]==['-I','-S','-B'] and Path(args[-1]).name=='chat_recovery_writer.py'
            trace=Path(os.environ['CODEX_REVIEW_SANDBOX'])/(uuid4().hex+'.counters')
            return subprocess.Popen([*args[:-1],str(here/'child_resource.py'),args[-1],str(trace)],**kw)
        replace(rw,'subprocess',SimpleNamespace(Popen=instrumented,PIPE=subprocess.PIPE,
            DEVNULL=subprocess.DEVNULL,CREATE_NO_WINDOW=subprocess.CREATE_NO_WINDOW,
            TimeoutExpired=subprocess.TimeoutExpired))
        def close(d):
            p=d.process
            try:return original(d)
            finally:
                if p is not None:
                    trace=Path(p.args[-1])
                    if trace.exists():d.metrics['process']=json.loads(trace.read_bytes())
        replace(rw.Draft,'_close',close)
        args=['node',here/'measure.cjs',profile,'http://127.0.0.1:%s/#chat'%server.server_port,output,
              ws,'unused','unused',json.dumps(cases,ensure_ascii=False,separators=(',',':')),str(int(baseline))]
        job=subprocess.run(args,capture_output=True,timeout=600,creationflags=subprocess.CREATE_NO_WINDOW,
                           env={**os.environ,**getattr(sys,'_browser_os_paths',{}),'PROBE_PYTHON':sys.executable})
        if job.returncode:print(job.stderr.decode('utf8','replace')[-350:])
        print(job.stdout.decode('utf8','replace'),flush=True)
        for tr in rows:print('SERVER',json.dumps(tr),flush=True)
        assert job.returncode==0
        dom=json.loads((output/'dom.json').read_bytes())
        assert len(rows)==len(posts)==len(set(posts))==len(dom)==len(cases)
        by_root={}
        for tr,d in zip(rows,dom):
            case=tr['case']
            assert tr['writer']['process']['io'][1]>0 and tr['writer']['writes']>=1 and tr['writer']['restarts']==0
            assert not tr.get('peer_error') and (not loaded or tr['peer_ms'])
            assert tr['request']==d['request'] and tr['ids']==d['ids'] and tr['final']=='SUCCEEDED'
            root,wid,initial=roots[tr['cid']]
            ledger=by_root.setdefault(wid,BudgetLedger(root,wid))
            a=next(x for x in ledger.recover().attempts if x.attempt_id==d['attempt'])
            assert a.state=='KNOWN_TERMINAL'
            _,env=ledger.reservation(a.attempt_id)
            assert hashlib.sha256(env['wire_utf8'].encode()).hexdigest()==tr['wire_sha256']
            msgs=core.read_chat_history_bounded(root,tr['cid'])['messages']
            assert msgs[:len(initial)]==initial and len(msgs)==len({m['message_id'] for m in msgs})==len(initial)+(2 if short else 4)
            offset=len(initial)+2*int(case['repeat'])
            new=msgs[offset:offset+2]
            assert [x['message_id'] for x in new]==tr['ids'] and [x['text'] for x in new]==[case['input'],''.join(contents(case))]
        assert sum(len(x.recover().attempts) for x in by_root.values())==len(posts)
        print('PASS counts',len(rows),'unique POST, attempts, wire SHA and RAW matched')
finally:
    c.doCleanups()
