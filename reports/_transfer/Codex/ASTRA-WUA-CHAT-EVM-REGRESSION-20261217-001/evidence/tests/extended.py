"""Authorized synthetic STANDARD. 2,000 legacy RAW plus verified pairs and exact UTF-8 content."""
import httpx
import json
import hashlib
from uuid import uuid4
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
import tempfile
import context_storage as core
from test_web_alarm_ordinary_application import CloudRuApplicationTests
from web_alarm.standard_live import prepare_personal_chat
from web_alarm.cloudru_transport import BASE_URL, MODEL_ID, WIRE_MODEL
from ultra_budget_ledger import BudgetLedger
assert __debug__
c=CloudRuApplicationTests("test_standard_uses_configured_cloudru_through_shared_turn")
c.setUp()
try:
    personal,root,wid=prepare_personal_chat(c.api)
    root=Path(root)
    assert root.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
    c.api.model_cards.save_external_api(dict(base_revision=c.api.model_cards.external_api()['revision'],
        title="Synthetic STANDARD",api_key="TEST-NO-REAL-SECRET",timeout_seconds=30))
    server=c.serve()
    server.web_alarm_instance={'profile':'standard'}
    server.web_alarm_launch=SimpleNamespace(standard=True)
    _,r,w=c.tokens(server)
    path='/ultra/chat/workspaces/'+personal.workspace_id+'/chats'
    cid='chat_'+uuid4().hex
    assert c.http(server,'POST',path,dict(chat_id=cid,title='2K',initialize_workspace=True),w)[0]==201
    path+='/'+cid
    assert c.http(server,'POST',path+'/model',dict(model_ref=MODEL_ID),w)[0]==200
    assert c.http(server,'POST',path+'/settings',dict(compression_threshold_tokens=250000,answer_tokens=20000,
        history_messages=2,context_policy='all',context_tokens=1000000),w)[0]==200
    folder=root/'.ultra'/'chats'/cid/'messages'
    for i in range(1,2001):
        m=f'msg_{i:032d}'
        item=dict(schema_version=1,chat_id=cid,workspace_id=wid,message_id=m,raw_seq=i,
                  created_at=f'2026-01-01T00:{i//60:02d}:{i%60:02d}Z',role='user',original_text='legacy '+str(i))
        (folder/(m+'.json')).write_bytes(json.dumps(item,ensure_ascii=False).encode())
    prev=[]
    seen=[]
    ids=set()
    async def transport(req):
        assert str(req.url)==BASE_URL+'/chat/completions' and req.method=='POST'
        sent=json.loads(req.content)['messages']
        assert [x['content'] for x in sent if x['role']!='system']==prev[-2:]+[question]
        assert [x['role'] for x in sent if x['role']!='system']==(['user','assistant','user'] if prev else ['user'])
        seen.append(hashlib.sha256(req.content).hexdigest())
        first=dict(index=0,delta={'content':answer},finish_reason='stop')
        body=dict(model=WIRE_MODEL,choices=[first],usage=dict(prompt_tokens=5,completion_tokens=8,total_tokens=13))
        return httpx.Response(200,headers={'content-type':'text/event-stream'},
            content=('data: '+json.dumps(body,ensure_ascii=False)+'\n\ndata: [DONE]\n\n').encode())
    with patch('web_alarm.cloudru_transport.httpx.AsyncHTTPTransport',side_effect=lambda **opts:httpx.MockTransport(transport)):
        for n in (2047,2048,2049,4095,4096,4097,8191,8192,8193,200000,204800,12):
            chunk='\\u0020\\\n"🌱я\t'
            question=('я'*6 if n==12 else chunk*(n//len(chunk.encode())))
            question+='a'*(n-len(question.encode()))
            answer='x'*(3803 if n==204800 else 140)
            body=dict(idempotency_key=uuid4().hex,model_ref=MODEL_ID,text=question)
            status,out=c.http(server,'POST',path+'/turns',body,w,timeout=80)
            assert status==200 and out['state']=='SUCCEEDED',(status,out.get('error',{}).get('code'),out.get('diagnostic_code'))
            prev.extend([question,answer])
            ids.update([out['user_message_id'],out['assistant_message_id']])
            assert len(ids)==len(prev)
            print('PAIR',n,out['user_message_id'],out['assistant_message_id'],seen[-1],flush=True)
        page=c.http(server,'GET',path+'/messages?limit=50',headers=r,timeout=80)[1]
        assert page['total_messages']==2000+len(prev)
        assert [m['text'] for m in page['messages'][-len(prev):]]==prev
        snap=c.http(server,'POST',path+'/settings?preview=1',{'text':'next'},w,timeout=80)[1]['limits']['projection']
        assert snap['unconfirmed']==2000 and snap['included']==2 and snap['excluded_by_count']==len(prev)-2
        assert len(BudgetLedger(root,wid).recover().attempts)==len(seen)==12
        print('PASS',len(ids),len(seen),page['total_messages'],snap)
finally:
    c.doCleanups()
