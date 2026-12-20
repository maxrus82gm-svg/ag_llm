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


from web_alarm.standard_live import prepare_personal_chat
calls=[]
async def exchange(req):
    assert req.method=='POST' and str(req.url)==BASE_URL+'/chat/completions'
    data=json.loads(req.content)
    assert data['stream'] and data['model']==WIRE_MODEL
    calls.append(hashlib.sha256(req.content).hexdigest())
    if len(calls)==1:
        return httpx.Response(429,text='hidden synthetic explanation')
    assert len(calls)==2
    data={'model':WIRE_MODEL,'choices':[dict(index=0,delta={'content':'Готово 85'},finish_reason='stop')]}
    return httpx.Response(200,headers={'content-type':'text/event-stream'},
        content=('data: '+json.dumps(data)+'\n\ndata: {"choices":[],"usage":{"prompt_tokens":7,"completion_tokens":5,"total_tokens":12}}\n\ndata: [DONE]\n\n').encode())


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


        personal,root,wid=prepare_personal_chat(c.api)
        c.api.model_cards.save_external_api(dict(base_revision=c.api.model_cards.external_api()['revision'],
                                                 title='Synthetic STANDARD',api_key=c.key,timeout_seconds=30))
        server=c.serve()
        server.web_alarm_instance={'profile':'standard','ui_version':UI_VERSION}
        server.web_alarm_launch=SimpleNamespace(standard=True)
        service=server.web_alarm_ultra_chat
        cap,read,write=c.tokens(server)
        base='/ultra/chat/workspaces/'+personal.workspace_id+'/chats'
        cid='chat_'+uuid4().hex
        assert c.http(server,'POST',base,dict(chat_id=cid,initialize_workspace=True),write)[0]==201
        base+='/'+cid

        from ultra_budget_ledger import LedgerDenied
        from unittest.mock import patch
        pro, maximum = 'gigachat_2_pro','gigachat_2_max'
        assert c.http(server,'POST',base+'/model',dict(model_ref=pro),write)[0]==200
        original=service.chat_model
        events=[]
        def controlled(ws,chat,*args):
            if not args:
                return original(ws,chat)
            events.append(args[0]['model_ref'])
            if len(events)==1:
                with patch('context_storage.os.fsync',side_effect=OSError('synthetic')):
                    return original(ws,chat,*args)
            if len(events)==2:
                with patch.object(BudgetLedger,'_load',side_effect=LedgerDenied('synthetic')):
                    answer=original(ws,chat,*args)
                assert not answer['enrolled'] and answer['persisted']
                return answer
            if len(events)==4:
                for _ in range(600):
                    if (output/'release').is_file():break
                    time.sleep(.05)
                assert (output/'release').is_file()
            return original(ws,chat,*args)
        replace(service,'chat_model',controlled)
        args=['node',here/'choice.cjs',profile,'http://127.0.0.1:%s/#chat'%server.server_port,output,
              personal.workspace_id,MODEL_ID,cid,'{}',str(int(baseline))]
        job=subprocess.run(args,capture_output=True,timeout=140,creationflags=subprocess.CREATE_NO_WINDOW,
                           env={**os.environ,**getattr(sys,'_browser_os_paths',{})})
        print(job.stdout.decode('utf8','replace'),flush=True)
        print('SELECTIONS',events)
        assert job.returncode==0
        assert events==[maximum,maximum,pro,maximum] and not calls
        assert original(personal.workspace_id,cid)['model_ref']==maximum
        assert not BudgetLedger(root,wid).recover().attempts
        assert not core.read_chat_history_bounded(root,cid)['messages']
        print('PASS disk readback, no charge, no RAW')
finally:
    c.doCleanups()
