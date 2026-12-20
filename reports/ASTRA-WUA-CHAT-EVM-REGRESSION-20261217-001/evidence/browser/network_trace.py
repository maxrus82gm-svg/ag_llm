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
from web_alarm.cloudru_transport import BASE_URL, WIRE_MODEL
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
lookup = network or "Lookup" in output.name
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


class Stream(httpx.AsyncByteStream):
    def __init__(self, trace):
        self.trace = trace

    async def __aiter__(self):
        tr = self.trace
        def packet(choice):
            return ("data: "+json.dumps(choice, ensure_ascii=False)+"\r\n\r\n").encode()

        def event(delta, reason=None):
            return packet(dict(model=WIRE_MODEL, choices=[dict(index=0,delta=delta,finish_reason=reason)]))

        stamp(tr,"api_chunk")
        yield event({"role":"assistant", "reasoning":"NO_PRIVATE_REASONING_82"})
        await asyncio.sleep(tr["case"].get("first",0))
        data = event({"content":"Начало 🌱 "+tr["case"]["name"]})
        n = data.index("🌱".encode())+2
        yield data[:n]
        stamp(tr,"api_content")
        yield data[n:]
        if tr["case"].get("gap"):
            (output/(tr["case"]["name"]+".gap")).touch()
            def peer():
                ts = clock()
                try:
                    code, _ = c.http(server, "GET", (base if tr["cid"]==large else peer_base)+"/messages", headers=read)
                    tr["peer"] = dict(status=code, ms=round(1000*(clock()-ts),2), during_gap="continuation" not in tr["ms"])
                except Exception:
                    tr["peer"] = dict(status=0)
            threading.Thread(target=peer,daemon=True).start()
            await asyncio.sleep(tr["case"]["gap"])
        stamp(tr,"continuation")
        yield event({"content":" · закончено"}, "stop")
        yield packet(dict(choices=[],usage=dict(prompt_tokens=7,completion_tokens=5,total_tokens=12)))
        yield b"data: [DONE]\r\n\r\n"
        stamp(tr,"api_end")


def exchange(req):
    assert req.headers["authorization"]=="Bearer "+c.key
    if req.method == "GET":
        assert str(req.url)==BASE_URL+"/models"
        return httpx.Response(200,json={"data":[{"id":WIRE_MODEL}]})
    assert req.method=="POST" and str(req.url)==BASE_URL+"/chat/completions"
    if not rows:
        assert json.loads(req.content)["model"]==WIRE_MODEL
        text = "data: "+json.dumps(dict(model=WIRE_MODEL,choices=[dict(index=0,delta=dict(content="Seed "*115+"end"),finish_reason="stop")]))+"\n\ndata: "+json.dumps(dict(choices=[],usage=dict(prompt_tokens=5,completion_tokens=7,total_tokens=12)))+"\n\ndata: [DONE]\n\n"
        return httpx.Response(200,headers={"Content-Type":"text/event-stream"},text=text)
    trace=row()
    assert trace and json.loads(req.content)["model"]==WIRE_MODEL and json.loads(req.content)["stream"] is True
    stamp(trace,"api_call")
    posts.append(trace["request"])
    return httpx.Response(200,headers={"Content-Type":"text/event-stream"},stream=Stream(trace))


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
        server,read,write,base,ws,small = c.app(factory=False)
        server.web_alarm_instance={"profile":"standard","ui_version":UI_VERSION}
        server.web_alarm_launch=SimpleNamespace(standard=True)
        service=server.web_alarm_ultra_chat
        root,wid=service._writable_workspace(core,ws)
        c.api.model_cards.save_external_api(dict(base_revision=c.api.model_cards.external_api()["revision"],
                                          title="Synthetic STANDARD",api_key=c.key,timeout_seconds=30))
        c.select(server,write,base)
        large="chat_"+uuid4().hex
        peer_base=base.rsplit("/",1)[0]+"/"+large
        assert c.http(server,"POST",base.rsplit("/",1)[0],{"chat_id":large,"initialize_workspace":True},write)[0]==201
        assert c.http(server,"POST",peer_base+"/model",{"model_ref":c.model},write)[0]==200
        folder=Path(root)/'.ultra'/'chats'/large/'messages'
        for n in range(0 if recover else 222):
            mid='msg_'+format(n+1,'032x')
            archive=dict(schema_version=1,chat_id=large,workspace_id=wid,message_id=mid,raw_seq=n+1,
                         created_at=f'2026-01-01T00:{n//60:02d}:{n%60:02d}Z',role='user',
                         original_text='Архив %03d '%n+'текст '*84)
            (folder/(mid+'.json')).write_bytes(json.dumps(archive,ensure_ascii=False).encode())
        def snapshot():
            return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in folder.glob('*.json')}
        prior=snapshot()
        status,error=c.http(server,'POST',peer_base+'/turns',c.body(),
                            {k:v for k,v in write.items() if k.lower()!='origin'})
        assert status==403 and error['error']['code']=='ultra_chat_forbidden' and snapshot()==prior
        print("NO_ORIGIN",status,flush=True)
        status,seed=c.http(server,"POST",peer_base+"/turns",dict(c.body(),text="Seed question "*37+"end"),write)
        assert status==200 and seed["state"]=="SUCCEEDED", (status,seed.get("state"))
        initial_bytes=snapshot()
        base_count=len(BudgetLedger(root,wid).recover().attempts)
        assert base_count==1
        print("seeded 1 verified pair" if recover else "seeded 222 legacy user rows + 1 verified pair",flush=True)

        before = core.read_chat_history_bounded(root,large)["messages"]
        assert len(before)==(2 if recover else 224)
        request = _JsonHandler._ultra_chat_request
        def trace_request(self,path):
            if self.command=="POST" and path.endswith("/turns"):
                tr=dict(case=cases[len(rows)],start=clock(),ms={"http_in":0},locks=[],saves=[])
                rows.append(tr)
                local.trace=tr
                try:
                    wait(tr,"accept")
                    stamp(tr,"dispatch")
                    return request(self,path)
                finally:
                    stamp(tr,"http_out")
                    local.trace=None
            # Observe transport errors without changing the response or hiding server exceptions.
            import traceback
            kind="by-key" if "/by-key/" in path else path.split("?")[0].split("/")[-1]
            rec=dict(method=self.command,kind=kind if kind in {"by-key","messages","latest","model","settings","chats"} else "other",
                     start_ms=time.time_ns()//1000000)
            try:
                return request(self,path)
            except OSError as err:
                rec.update(error=type(err).__name__, winerror=getattr(err,"winerror",None),
                           phase=[(x.name,x.lineno) for x in traceback.extract_tb(err.__traceback__)])
                raise
            finally:
                rec["end_ms"]=time.time_ns()//1000000
                print("LOOPBACK",json.dumps(rec),flush=True)
        replace(_JsonHandler,"_ultra_chat_request",trace_request)
        submit=T.submit
        def trace_submit(self,root,wid,cid,body):
            tr=row()
            stamp(tr,"submit")
            tr["cid"]=cid
            keys.append(body["idempotency_key"])
            tr["request"]=hashlib.sha256(keys[-1].encode()).hexdigest()[:16]
            if tr["case"].get("contention"):
                held=threading.Event()
                def writer():
                    with core._existing_workspace_writer(root,wid):
                        held.set()
                        wait(tr,"contention")
                threading.Thread(target=writer,daemon=True).start()
                assert held.wait(4)
            result=submit(self,root,wid,cid,body)
            tr["ids"] = [result["user_message_id"],result["assistant_message_id"]]
            stamp(tr,"submit_end")
            tr["final"]=result["state"]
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
            if capture:stamp(tr,"history_end")
            return data
        replace(service,"messages",history)
        args=["node",(here/"network_trace.cjs" if network else here/("lookup.cjs" if lookup else "recovery.cjs" if recover else "edge.cjs")),profile,"http://127.0.0.1:%s/#chat"%server.server_port,output,
              ws,small,large,json.dumps(cases),str(int(baseline))]
        job=subprocess.run(args,capture_output=True,timeout=195,creationflags=subprocess.CREATE_NO_WINDOW,
                           env={**os.environ,**getattr(sys,"_browser_os_paths",{})})
        print(job.stdout.decode("utf8","replace"),flush=True)
        for tr in rows:
            print("SERVER",json.dumps({k:v for k,v in tr.items() if k not in ("start","cid")}),flush=True)
        if job.returncode:
            print("NODE_FAILURE",job.returncode,job.stderr.decode("utf8","replace").splitlines()[-1][:100] if job.stderr else "")
        if job.returncode:
            try:
                raw=core.read_chat_history_bounded(root,large)['messages']
                print('AFTER_FAILURE',dict(raw=len(raw),unique=len({m['message_id'] for m in raw}),
                      attempts=len(BudgetLedger(root,wid).recover().attempts)-base_count,old_intact=raw[:224]==before,
                      requests=len(posts),turns=len(rows)))
            except Exception as exc: print('TRACE_UNAVAILABLE',type(exc).__name__)
        assert job.returncode==0
        ledger=BudgetLedger(root,wid).recover()
        assert len(rows)==len(set(posts))==len(posts)==len(ledger.attempts)-base_count==len(cases)
        for tr in rows:
            assert tr["final"]=="SUCCEEDED" and tr["saves"].count("SUCCEEDED")==1
            if "gap" in tr["case"]:assert tr["peer"]["status"]==200 and tr["peer"]["during_gap"]
        cid=small if recover else large
        msgs=core.read_chat_history_bounded(root,cid)["messages"]
        assert len(msgs)==len({m["message_id"] for m in msgs})==(2 if recover else 226)
        assert [x["message_id"] for x in msgs[-2:]]==tr["ids"]
        assert [x["role"] for x in msgs[-2:]]==["user","assistant"]
        if not recover:
            snapshot_after=snapshot()
            assert all(snapshot_after.get(k)==v for k,v in initial_bytes.items())
            assert before==msgs[:-2] and tr["ms"]["dispatch"]>=5000
            verdict=json.loads((output/"dom.json").read_bytes())
            assert verdict["request"]==posts[0] and verdict["ids"]==tr["ids"]
            assert verdict["initial"]==[x["message_id"] for x in before[-50:]]
            previous=[x["message_id"] for x in before[-100:]]
            if lookup:
                assert tr["ms"]["dispatch"]>=10000
                # Window B can retain a validated reading prefix. Require an exact, ordered RAW suffix.
                assert len(verdict["terminal"])==2
                for win in verdict["terminal"]:
                    assert 50<=len(win["ids"])<=102
                    assert win["ids"]==[x["message_id"] for x in msgs[-len(win["ids"]):]]
                print("TERMINAL verified RAW suffix lengths", [len(x["ids"]) for x in verdict["terminal"]])
                if verdict["visible"]:
                    assert verdict["after"]["after_older"]["ids"]==previous
            else:
                assert verdict["older"]==previous
            assert verdict["final"][-50:]==[x["message_id"] for x in msgs[-50:]]
            if not lookup:assert len(verdict["final"])==50
            assert msgs[-2]["text"]==("Проверка 84 · сетевой обрыв" if network else "Проверка 83 · восстановить историю" if lookup else "Проверка 82 · загрузить историю")
            assert msgs[-1]["text"]=="Начало 🌱 large-cold · закончено"
            assert verdict["post_count"]==1
            print("IDENTITY OK: browser POST key, saved Turn, all visible ids, unchanged 224 RAW, 226 unique, two final texts")
            print("COUNTS POST=1 mock=1 ledger=1 old=224 new=2 unique=226 draft=checked")
            if lookup:
                if network:
                    assert verdict["cdp"]["failed"]==1 and verdict["cdp"]["reason"]=="ConnectionClosed"
                    assert verdict["draft"]==dict(cleared=True,saved=True)
                    assert verdict["visible"], "WEB_53 ConnectionClosed"
                else:
                    assert verdict["visible"], "WEB_52 F5 history lookup"
            elif not verdict["visible"]:
                print("RED: pending user/status absent after pagination",flush=True)
                raise AssertionError("WEB_52 pagination echo")
            if not lookup:assert verdict["steady"] and verdict["sameContent"]
        print("PASS 1 POST / 1 mock call / 1 ledger attempt / 2 new RAW")
        print("END_OF_CASE_BEFORE_SHUTDOWN",time.time_ns()//1000000)
finally:
    c.doCleanups()
    print("SERVER_STOPPED",time.time_ns()//1000000)
