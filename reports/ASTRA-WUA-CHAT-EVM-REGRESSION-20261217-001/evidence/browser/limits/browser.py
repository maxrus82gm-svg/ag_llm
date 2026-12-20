"""Use the H85 synthetic STANDARD loopback server and a disposable Chromium profile."""
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import httpx
import context_storage as core
from test_web_alarm_ordinary_application import CloudRuApplicationTests, BudgetLedger
from web_alarm.cloudru_transport import BASE_URL, MODEL_ID, WIRE_MODEL
from web_alarm.standard_live import prepare_personal_chat
from web_alarm.server import UI_VERSION


box = Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve()
assert __debug__ and box.parent == Path.cwd().parent
browser=sys.argv[1]
assert browser in ("edge","chrome")
output = box/"result"
output.mkdir()
calls = []


async def exchange(req):
    assert str(req.url) == BASE_URL + "/chat/completions" and req.method == "POST"
    calls.append(req.method)
    if len(calls) == 3:
        return httpx.Response(429, text="hidden answer")
    assert len(calls) in (1,2)
    if len(calls)==2:
        sent=json.loads(req.content)
        assert sent['messages'][-1]['content']=='к'*510000 and sent['messages'][-2]['content']=='x'*3803
        assert sent["max_tokens"]==5000
        print("VERIFIED WIRE",len(req.content),__import__('hashlib').sha256(req.content).hexdigest(),flush=True)
    data = {"model":WIRE_MODEL,"choices":[dict(index=0,delta={"content":"x"*3803 if len(calls)==1 else "Итог"},finish_reason="stop")]}
    return httpx.Response(200,headers={"content-type":"text/event-stream"},
        content=("data: "+json.dumps(data,ensure_ascii=False)+'\n\ndata: {"choices":[],"usage":{"prompt_tokens":7,"completion_tokens":5,"total_tokens":12}}\n\ndata: [DONE]\n\n').encode())


c=CloudRuApplicationTests("test_standard_uses_configured_cloudru_through_shared_turn")
c.setUp()
try:
    with patch("web_alarm.cloudru_transport.httpx.AsyncHTTPTransport",
               side_effect=lambda **opts:httpx.MockTransport(exchange)):
        personal,root,wid=prepare_personal_chat(c.api)
        c.api.model_cards.save_external_api(dict(base_revision=c.api.model_cards.external_api()["revision"],
            title="Synthetic STANDARD",api_key="SYNTHETIC-LOCAL-BROWSER-ONLY",timeout_seconds=30))
        server=c.serve()
        server.web_alarm_instance={"profile":"standard","ui_version":UI_VERSION}
        server.web_alarm_launch=SimpleNamespace(standard=True)
        _,read,write=c.tokens(server)
        base="/ultra/chat/workspaces/"+personal.workspace_id+"/chats"
        ids=[]
        for title in ("Длинный ответ","Соседний чат"):
            cid="chat_"+uuid4().hex
            ids.append(cid)
            assert c.http(server,"POST",base,dict(chat_id=cid,title=title,initialize_workspace=True),write)[0]==201
            assert c.http(server,"POST",base+"/"+cid+"/model",dict(model_ref=MODEL_ID),write)[0]==200
        status,result=c.http(server,"POST",base+"/"+ids[0]+"/turns",c.body(),write,timeout=60)
        assert status==200 and result["state"]=="SUCCEEDED" and len(result["answer"].encode())==3803
        args=["node",Path(__file__).with_suffix(".cjs"),box/browser,f"http://127.0.0.1:{server.server_port}/#chat",
              output,personal.workspace_id,*ids,browser]
        job=subprocess.run(args,capture_output=True,timeout=200,creationflags=subprocess.CREATE_NO_WINDOW,
                           env={**os.environ,**getattr(sys,"_browser_os_paths",{})})
        print(job.stdout.decode("utf8","replace"),flush=True)
        print(browser,"synthetic_model_post_count",len(calls))
        assert job.returncode==0
        assert len(BudgetLedger(root,wid).recover().attempts)==len(calls)==3
        assert [len(core.read_chat_history_bounded(root,cid)["messages"]) for cid in ids]==[5,0]
        print("PASS 2 chats / 3 synthetic provider posts / 3 attempts / 5 saved messages")
finally:
    c.doCleanups()
