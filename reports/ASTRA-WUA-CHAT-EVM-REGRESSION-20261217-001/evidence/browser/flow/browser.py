"""Two F5s, switching, streamed public events and three immutable attempts, on loopback only."""
import os,sys,json,time,subprocess,hashlib
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
from types import SimpleNamespace
import httpx
import context_storage as core
from web_alarm.server import UI_VERSION
from web_alarm.standard_live import prepare_personal_chat
from web_alarm.cloudru_transport import BASE_URL, MODEL_ID, WIRE_MODEL
from test_web_alarm_colibri_standard_wiring import StandardWiringTests,canonical
from ultra_budget_ledger import BudgetLedger
box=Path(os.environ['CODEX_REVIEW_SANDBOX']).resolve()
out=box/'result';out.mkdir()
browser=sys.argv[1]
assert __debug__ and box.parent==Path.cwd().parent and browser in ('chrome','edge')
c=StandardWiringTests()
c.setUp()
try:
    target=c.bridge.targets[0]
    target.update(display_name='Qwen Synthetic',execution_mode='CUDA')
    target['capabilities'].update(reasoning_events='supported',thinking='supported',max_output_tokens='supported')
    target['limits'].update(context_tokens=128000,max_output_tokens=8192)
    c.bridge.targets[1]['display_name']='Qwen CPU'
    text='Qwen'+'я'*1899+'!'
    calls=[]
    async def cloud(req):
        assert str(req.url)==BASE_URL+'/chat/completions' and req.method=='POST'
        body=json.loads(req.content)
        calls.append(body)
        print('MOCK CYPHER',hashlib.sha256(req.content).hexdigest(),len(req.content),flush=True)
        answer='Cloud first\n'+'Code · Example\n'*121 if len(calls)==1 else 'Cloud last'
        data=dict(model=WIRE_MODEL,choices=[dict(index=0,delta={'content':answer},finish_reason='stop')],
                  usage=dict(prompt_tokens=5,completion_tokens=3,total_tokens=8))
        return httpx.Response(200,headers={'content-type':'text/event-stream'},
            content=('data: '+json.dumps(data,ensure_ascii=False)+'\n\ndata: [DONE]\n\n').encode())
    def relay(req):
        original=c.handle_bridge(req)
        if req.url.path!='/bridge/v1/chat/stream':return original
        elements=[json.loads(line[6:]) for line in original.read().splitlines() if line.startswith(b'data: ')]
        meta,delta,done=elements
        def packet(v):
            return b'event: '+v['type'].encode()+b'\nid: '+str(v['sequence']).encode()+b'\ndata: '+canonical(v)+b'\n\n'
        class Stream(httpx.SyncByteStream):
            def __iter__(self):
                yield packet(meta)
                yield packet(dict(delta,type='reasoning',text='Synthetic public status'))
                yield packet(dict(delta,sequence=2,text=text[:300]))
                for i in range(3,14):
                    yield packet(dict(delta,sequence=i,text=text[300+(i-3)*20:300+(i-2)*20]))
                for _ in range(700):
                    if (out/'release').is_file():break
                    time.sleep(.1)
                yield packet(dict(delta,sequence=14,text=text[520:]))
                yield packet(dict(done,sequence=15))
        return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=Stream())
    c.bridge.handle=relay
    personal,root,wid=prepare_personal_chat(c.api)
    c.api.model_cards.save_external_api(dict(base_revision=c.api.model_cards.external_api()['revision'],
        title="Synthetic STANDARD",api_key="TEST-NO-REAL-SECRET",timeout_seconds=30))
    with patch('web_alarm.cloudru_transport.httpx.AsyncHTTPTransport',side_effect=lambda **opts:httpx.MockTransport(cloud)):
        def start():
            server=c.serve()
            server.web_alarm_instance={'profile':'standard','ui_version':UI_VERSION}
            server.web_alarm_launch=SimpleNamespace(standard=True)
            _,read,write=c.tokens(server)
            return server,read,write
        server,r,w=start()
        base=f'/ultra/chat/workspaces/{personal.workspace_id}/chats'
        ids=[]
        for title in ('Первый сценарий','Второй сценарий'):
            cid='chat_'+uuid4().hex;ids.append(cid)
            assert c.http(server,'POST',base,dict(chat_id=cid,title=title,initialize_workspace=True),w)[0]==201
            assert c.http(server,'POST',base+'/'+cid+'/model',dict(model_ref=MODEL_ID),w)[0]==200
        args=['node', Path(__file__).with_suffix('.cjs'),box/browser,
              f'http://127.0.0.1:{server.server_port}/#chat',out,personal.workspace_id,*ids,browser,target['target_id'],MODEL_ID]
        job=subprocess.run(args,capture_output=True,timeout=185,creationflags=subprocess.CREATE_NO_WINDOW,
                           env={**os.environ,**getattr(sys,'_browser_os_paths',{})})
        print(job.stdout.decode('utf8','replace'),flush=True)
        print('POST COUNTS',len(calls),len(c.posts))
        assert job.returncode==0
        assert len(calls)==2 and len(c.posts)==1
        assert calls[-1]['messages'][-2]['content']==text and len(calls[-1]['messages'][-1]['content'].encode())==12
        assert c.posts[0]['messages'][1]['content'].startswith('Cloud first')
        assert len(BudgetLedger(root,wid).recover().attempts)==2
        restarted,r2,_=start()
        proof=json.loads((out/'dom.json').read_bytes())
        page=c.http(restarted,'GET',base+'/'+ids[0]+'/messages?limit=50',headers=r2,timeout=40)[1]
        assert [x['message_id'] for x in page['messages']]==proof['ids']
        assert len(set(proof['ids']))==6
        assert len(core.read_chat_history_bounded(root,ids[1])['messages'])==0
        a=page['usage_summary']
        assert a['attempts']==3 and a['known']['total_tokens']==21
        print('PASS 6 unique RAW, 3 attempts, 21 synthetic tokens, restart, other chat empty')
finally:
    c.doCleanups()
