"""Paired local Stop and neighbor timing. Synthetic loopback only."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import threading
import time
from uuid import uuid4

import context_storage as core
from test_web_alarm_ordinary_application import CloudRuApplicationTests
from web_alarm.cloudru_transport import CloudRuFixture, FakeReply, WIRE_MODEL
from ultra_budget_ledger import BudgetLedger

clock=time.perf_counter
assert Path.cwd().resolve().is_relative_to(Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve().parent)
for i in range(3):
    case=CloudRuApplicationTests('test_cloudru_stream_standard_turn_reopen_and_ledger')
    try:
        case.setUp()
        server,read,write,base,ws,cid=case.app()
        case.select(server,write,base)
        parent=base.rsplit('/',1)[0]
        peer='chat_'+uuid4().hex
        assert case.http(server,'POST',parent,dict(chat_id=peer,initialize_workspace=True),write)[0]==201
        folder=Path(case.api.registry.get(ws).workspace_root)
        wid=core.read_workspace_identity_bounded(folder)['workspace_id']
        for n in range(5):core.append_raw_message(folder,peer,'user','archive '+str(n))
        body=case.body()
        paused=threading.Event()
        calls=[]
        async def chunks():
            event=dict(model=WIRE_MODEL,choices=[dict(index=0,delta=dict(content="sample"))])
            yield ('data: '+json.dumps(event)+'\n\n').encode()
            paused.set()
            await asyncio.sleep(3)
            yield b'data: [DONE]\n\n'
        async def reply(request):
            calls.append(request.method)
            return FakeReply(200,'text/event-stream',chunks())
        case.factory._cloudru_fixture=CloudRuFixture(case.key,reply)
        with ThreadPoolExecutor(1) as pool:
            flight=pool.submit(case.http,server,'POST',base+'/turns',body,write,timeout=24)
            assert paused.wait(14)
            start=clock()
            status,page=case.http(server,'GET',parent+'/'+peer+'/messages',headers=read)
            neighbor=(clock()-start)*1000
            assert status==200 and len(page['messages'])==5
            status,view=case.http(server,'GET',base+'/turns/by-key/'+body['idempotency_key'],headers=read)
            assert status==200 and view['partial_answer']=='sample'
            start=clock()
            status,stop=case.http(server,'POST',base+'/turns/'+view['turn_id']+'/cancel',{},write)
            cancelled=(clock()-start)*1000
            done,end=flight.result(12)
            elapsed=(clock()-start)*1000
            assert status==done==200 and stop['state']==end['state']=='UNKNOWN'
        assert calls==['POST'] and len(BudgetLedger(folder,wid).recover().attempts)==1
        assert len(core.read_chat_history_bounded(folder,cid)['messages'])==1
        print('STOP',json.dumps(dict(i=i,neighbor_ms=neighbor,stop_http_ms=cancelled,
              owner_return_ms=elapsed,attempts=1,posts=1,raw=1)),flush=True)
    finally:
        case.doCleanups()

