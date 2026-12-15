"""Independent OFFLINE probe. Use only under the task's guarded runner."""
import asyncio
import json
import os
from pathlib import Path
import statistics
import time
from unittest.mock import patch
import httpx
import test_web_alarm_gigachat_multimodel as protocol
from web_alarm.turn_service import _TurnAdmission
from ultra_budget_ledger import BudgetLedger
import ultra_budget_policy as policy

assert __debug__ and Path.cwd().resolve().is_relative_to(Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve().parent)
case=protocol.ProtocolTests('test_one_provider_session_serves_personal_and_existing_registered_workspace')
case.setUp()
clock=time.perf_counter
measures=[]
try:
    case.discover()
    original=_TurnAdmission.cancelled
    def observe(guard):
        start=clock()
        try:
            return original(guard)
        finally:
            duration=1000*(clock()-start)
            if __import__('sys')._getframe(1).f_code.co_name=='chunks':
                calls.append(duration)

    async def exchange(request):
        assert str(request.url)==protocol.oauth.CHAT_URL and json.loads(request.content)['stream'] is True
        sent.append(clock())
        class Body(httpx.AsyncByteStream):
            async def __aiter__(self):
                for i in range(26):
                    if i==0:
                        await asyncio.sleep(.115)
                    elif kind=='periodic':
                        await asyncio.sleep(max(0,points[0]+i*.061-clock()))
                    else:
                        await asyncio.sleep(.061)
                    points.append(clock())
                    event=dict(model='GigaChat-3-Ultra',choices=[dict(index=0,delta=dict(content='part '),finish_reason='stop' if i==25 else None)])
                    yield ('data: '+json.dumps(event)+'\n\n').encode()
                yield b'data: {"choices":[],"usage":{"prompt_tokens":7,"completion_tokens":5,"total_tokens":12}}\n\ndata: [DONE]\n\n'
        return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=Body())

    with patch.object(case.transport,'handle_async_request',exchange),patch.object(_TurnAdmission,'cancelled',observe):
        for kind in ('pull','periodic','periodic','pull','pull','periodic'):
            points,calls,sent=[],[],[]
            started=clock()
            result=case.send('gigachat_ultra',text='Synthetic cadence')
            finished=clock()
            assert result['answer']=='part '*26 and result['state']=='SUCCEEDED'
            assert len(sent)==1 and len(points)==26 and len(calls)==27 and result['usage']['total_tokens']==12
            measures.append(dict(schedule=kind,call_ms=round((finished-started)*1000,3),
                content_span_ms=round((points[-1]-points[0])*1000,3),scheduled_ms=1525,
                first_ms=round((points[0]-sent[0])*1000,3),cancel_checks=len(calls),
                check_ms=round(sum(calls),3),checks=[round(c,3) for c in calls]))
    records=BudgetLedger(case.workspace,case.wid).recover().attempts
    assert len(records)==6 and all(record.state==policy.KNOWN_TERMINAL for record in records)
    print('CADENCE',json.dumps(measures),flush=True)
    for mode in ('pull','periodic'):
        print(mode,{key:statistics.median(m[key] for m in measures if m['schedule']==mode)
                         for key in ('content_span_ms','call_ms','check_ms')})
finally:
    case.doCleanups()
