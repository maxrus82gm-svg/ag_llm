"""STANDARD application route with a synthetic Client Bridge only."""
import json
import hashlib
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import httpx

import context_storage as core
import run_store
import test_web_alarm_ultra_chat_s5 as s5
import test_web_alarm_colibri_bridge_transport as bridge_tests
from web_alarm.colibri_binding import BindingStore, ClientBinding
from web_alarm.colibri_bridge_transport import StandardColibriTransport, canonical
from web_alarm.ordinary_provider import (OrdinaryProviderFactory,
    StandardColibriGrants)
from web_alarm.server import WebAlarmApi
from web_alarm.ultra_chat import OrdinaryCoreChatService


class StandardWiringTests(s5.Fixture):
    serve = s5.HttpAndTkTests.serve
    http = s5.HttpAndTkTests.http
    tokens = s5.HttpAndTkTests.tokens

    def setUp(self):
        super().setUp()
        self.api=WebAlarmApi(self.root / 'registry')
        self.service=OrdinaryCoreChatService(self.api.registry,self.root)
        bridge=bridge_tests.ReadOnlyCatalogTests('test_only_health_and_models_get_with_empty_body')
        bridge.setUp()
        self.addCleanup(bridge.doCleanups)
        self.bridge=bridge
        self.health_override=None
        self.posts=[]
        self.stream_mode='normal'
        self.bridge_started=threading.Event()
        self.bridge_release=threading.Event()
        bridge.handle=self.handle_bridge
        launch=(bridge.discovery['origin'],bridge.discovery['launch_identity'])
        self.transport=StandardColibriTransport(bridge.profile,
            expected_bridge_id=bridge.bridge_id,expected_launch=launch)
        BindingStore(self.api.ultra_connections.path.parent.parent).replace(
            ClientBinding(str(bridge.profile),bridge.bridge_id,*launch),expected=None)
        self.grants=StandardColibriGrants()
        self.factory=OrdinaryProviderFactory.standard_colibri(
            self.api.registry,self.api,self.transport,self.grants)

    def handle_bridge(self,request):
        self.bridge.calls.append((request.method,request.url.path))
        if request.method=='GET':
            if request.url.path.startswith('/bridge/v1/requests/'):
                return httpx.Response(503,headers={'content-type':'application/json'},
                                      stream=httpx.ByteStream(b'{}'))
            return self.bridge._wire_catalog_response(health=self.health_override if request.url.path.endswith('/health') else None)
        if request.url.path=='/bridge/v1/chat/cancel':
            value=json.loads(request.content)
            response={**value,'state':'CANCELLED','cancel_accepted':True,'stop_confirmed':True}
            return httpx.Response(200,headers={'content-type':'application/json'},
                                  stream=httpx.ByteStream(canonical(response)))
        self.assertEqual((request.method,request.url.path),('POST','/bridge/v1/chat/stream'))
        req=json.loads(request.content)
        self.posts.append(req)
        if self.stream_mode=='slot_busy':
            return httpx.Response(409,headers={'content-type':'application/json'},
                stream=httpx.ByteStream(canonical({'code':'slot_busy','message':'Synthetic occupied slot',
                                                   'retryable':False,'request_id':req['request_id']})))
        target=next(t for t in self.bridge.targets if t['target_id']==req['target_id'])
        common=dict(request_id=req['request_id'])
        meta=dict(type='meta',sequence=0,**common,bridge_id=target['bridge_id'],
            target_id=target['target_id'],instance_id=target['instance_id'],
            manager_id=target['manager_id'],slot_id=target['slot_id'],model_id=target['model_id'],
            protocol_version='1.0.0',catalog_revision='mock-r1',
            execution_mode=target['execution_mode'],limits=target['limits'],
            capabilities=target['capabilities'],launch_configuration=target['launch_configuration'])
        usage=dict(status='reported',prompt_tokens=3,completion_tokens=2,total_tokens=5,
                   reasoning_tokens=0,cached_prompt_tokens=0,source='provider',prompt_basis='excludes_cached')
        delta=dict(type='delta',sequence=1,**common,text=getattr(self,'local_answer','Synthetic local answer'))
        done=dict(type='done',sequence=2,**common,state='SUCCEEDED',finish_reason='stop',
                  usage=usage,error=None)
        if self.stream_mode.startswith('blocked'):
            self.bridge_started.set()
            self.assertTrue(self.bridge_release.wait(5),'synthetic Client release timed out')
        if self.stream_mode=='blocked_cancel':
            done=dict(done,sequence=1,state='CANCELLED',finish_reason=None,
                usage=dict.fromkeys(('prompt_tokens','completion_tokens','total_tokens',
                    'reasoning_tokens','cached_prompt_tokens')) |
                    {'status':'unavailable','source':'unavailable','prompt_basis':'unknown'})
            packets=(meta,done)
        elif self.stream_mode in {'long', 'truncated_long'}:
            parts=tuple(dict(delta,sequence=i,text=f'{i} ') for i in range(1,321))
            packets=(meta,*parts,dict(done,sequence=321)) if self.stream_mode=='long' else (meta,*parts)
        else:
            packets=(meta,delta) if self.stream_mode=='truncated' else (meta,delta,done)
        if self.stream_mode=='duplicate':packets=(*packets,delta)
        raw=b''.join(b'event: '+item['type'].encode()+b'\nid: '+str(item['sequence']).encode()+
            b'\ndata: '+canonical(item)+b'\n\n' for item in packets)
        return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=httpx.ByteStream(raw))

    def application(self):
        _,record=self.service.create_workspace({'title':'STANDARD synthetic'})
        ws,cid=record['wa_workspace_id'],'chat_'+uuid4().hex
        server=self.serve(ordinary_factory=self.factory)
        _,read,write=self.tokens(server)
        status,_=self.http(server,'POST',f'/ultra/chat/workspaces/{ws}/chats',
            {'chat_id':cid,'initialize_workspace':True},write)
        self.assertEqual(status,201)
        root=Path(self.api.registry.get(ws).workspace_root)
        wid=core.read_workspace_identity_bounded(root)['workspace_id']
        return ws,cid,server,read,write,f'/ultra/chat/workspaces/{ws}/chats/{cid}',root,wid

    def grant(self,wid,cid,target=None,*,instance=None,ttl=60):
        target=target or self.bridge.targets[0]
        self.grants.issue(workspace_id=wid,chat_id=cid,bridge_id=self.bridge.bridge_id,
            launch_identity=self.bridge.discovery['launch_identity'],
            target_id=target['target_id'],instance_id=instance or target['instance_id'],
            ttl_seconds=ttl)

    def test_web56_two_local_successes_refresh_only_the_bound_target(self):
        from datetime import datetime, timezone, timedelta
        from unittest.mock import patch
        ws,cid,server,read,write,base,root,wid=self.application()
        cards = self.api.model_cards
        service = server.web_alarm_ultra_chat
        append_event = run_store.append_run_record
        def stamp(*args, **kwargs):
            if kwargs.get('event') == 'turn_bridge_terminal':
                kwargs['timestamp'] = now.timestamp()
            return append_event(*args, **kwargs)
        clock = patch.object(run_store,'append_run_record',stamp)
        clock.start()
        self.addCleanup(clock.stop)
        first, other = self.bridge.targets[:2]
        mid = first['target_id']
        now = datetime.now(timezone.utc)
        cards.now = lambda: now
        def status(target):
            items = service.capability()['models']
            return next(m['api'] for m in items if m['model_id'] == target['target_id'])
        def send(body):
            code, result = self.http(server,'POST',base+'/turns',body,write,timeout=45)
            self.assertEqual((code,result.get('state')),(200,'SUCCEEDED'))
            self.assertEqual(result['execution_mode'],'COLIBRI_STANDARD')
        self.assertEqual(self.http(server,'POST',base+'/model',{'model_ref':mid},write)[0],200)
        with patch.object(cards,'record_chat_success',wraps=cards.record_chat_success) as mark:
            for i in range(2):
                now += timedelta(days=i)
                self.grant(wid,cid,first)
                body = dict(idempotency_key=uuid4().hex,model_ref=mid,text='question '+str(i))
                send(body)
            self.assertEqual(mark.call_count,2)
        self.assertEqual(status(first)['last_success_at'],now.isoformat())
        self.assertTrue(status(first)['verified'])
        self.assertIsNone(status(other)['last_success_at'])
        saved = status(first)['last_success_at']
        now += timedelta(days=1)
        send(body)
        self.assertEqual(len(self.posts),2)
        self.assertEqual(status(first)['last_success_at'],saved)
        service = self.serve(ordinary_factory=self.factory).web_alarm_ultra_chat
        self.assertTrue(status(first)['verified'])
        now += timedelta(days=29)
        self.assertFalse(status(first)['verified'])


    def test_web56_local_cuda_and_cpu_have_separate_evidence(self):
        ws,cid,server,read,write,base,root,wid=self.application()
        first,second=self.bridge.targets[:2]
        first["execution_mode"]="CUDA"
        service=server.web_alarm_ultra_chat
        def snapshot():
            return {m['model_id']:m['api'] for m in service.capability()['models'] if m.get('is_local')}
        for index,target in enumerate((first,second)):
            mid=target['target_id']
            self.assertEqual(self.http(server,'POST',base+'/model',{'model_ref':mid},write)[0],200)
            self.grant(wid,cid,target)
            body=dict(idempotency_key=uuid4().hex,model_ref=mid,text='selected slot')
            status,result=self.http(server,'POST',base+'/turns',body,write,timeout=45)
            self.assertEqual((status,result.get('state')),(200,'SUCCEEDED'))
            states=snapshot()
            self.assertTrue(states[mid]['verified'])
            if index==0:
                stamp=states[mid]['last_success_at']
                self.assertFalse(states[second['target_id']]['verified'])
        self.assertEqual(states[first['target_id']]['last_success_at'],stamp)
        self.assertEqual(len(self.posts),2)


    def test_one_standard_turn_one_post_one_history_and_reopen(self):
        ws,cid,server,read,write,base,root,wid=self.application()
        target=self.bridge.targets[0]
        models=self.http(server,'GET','/ui/ultra-chat/capability')[1]['turn_test']['models']
        self.assertEqual(len([m for m in models if m.get('is_local')]),2)
        self.assertEqual({m['manager_name'] for m in models if m.get('is_local')},
                         {'Manager 1','Manager 2'})
        self.assertEqual(self.http(server,'POST',base+'/model',
            {'model_ref':target['target_id']},write)[0],200)
        body={'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'Hello'}
        self.assertEqual(self.http(server,'POST',base+'/turns',body,write)[0],403)
        self.assertEqual(self.posts,[])
        self.grant(wid,cid,target)
        status,result=self.http(server,'POST',base+'/turns',body,write)
        self.assertEqual((status,result['state'],result['execution_mode']),
                         (200,'SUCCEEDED','COLIBRI_STANDARD'))
        self.assertEqual(len(self.posts),1)
        self.assertEqual(self.posts[0]['instance_id'],target['instance_id'])
        self.assertEqual([m['role'] for m in self.posts[0]['messages']],['user'])
        page=self.http(server,'GET',base+'/messages?limit=50',headers=read)[1]
        self.assertEqual([m['text'] for m in page['messages']],['Hello','Synthetic local answer'])
        self.assertEqual(page['usage_summary']['attempts'],1)
        self.assertEqual(page['usage_summary']['known']['total_tokens'],5)
        metric=page['messages'][-1]['metrics']
        self.assertEqual((metric['provenance'],metric['model'],metric['manager'],metric['engine'],metric['slot']),
                         ('TEST',target['display_name'],target['manager_name'],target['execution_mode'],target['slot_id']))
        index=run_store.load_workspace_run_index(root)
        self.assertEqual(list(index['runs']),[result['run_id']])
        self.assertEqual(run_store.load_run_summary(root,result['run_id'],cid)['turn']['turn_id'],
                         result['turn_id'])
        reopened=self.serve(ordinary_factory=self.factory)
        _,read2,write2=self.tokens(reopened)
        self.assertEqual(self.http(reopened,'GET',base+'/model',headers=read2)[1]['model_ref'],
                         target['target_id'])
        self.assertEqual(self.http(reopened,'POST',base+'/turns',body,write2)[1]['turn_id'],
                         result['turn_id'])
        self.assertEqual(len(self.posts),1)

    def test_long_standard_stream_and_truncated_prefix_reopen_with_one_dispatch_each(self):
        for mode, state in (('long','SUCCEEDED'),('truncated_long','UNKNOWN')):
            with self.subTest(mode=mode):
                self.stream_mode=mode
                ws,cid,server,read,write,base,root,wid=self.application()
                target=self.bridge.targets[0]
                self.assertEqual(self.http(server,'POST',base+'/model',
                    {'model_ref':target['target_id']},write)[0],200)
                self.grant(wid,cid,target)
                body={'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'Long stream fixture'}
                dispatched=len(self.posts)
                status, result=self.http(server,'POST',base+'/turns',body,write,timeout=90)
                self.assertEqual((status,result['state']),(200,state))
                self.assertGreater(result['event_count'],257)
                prefix=''.join(f'{i} ' for i in range(1,321))
                field='answer' if state=='SUCCEEDED' else 'partial_answer'
                self.assertEqual(result[field],prefix)
                reopened=self.serve(ordinary_factory=self.factory)
                _, read2, write2=self.tokens(reopened)
                latest=self.http(reopened,'GET',base+'/turns/latest',headers=read2)[1]['turn']
                self.assertEqual((latest['state'],latest[field]),(state,prefix))
                page=self.http(reopened,'GET',base+'/messages?limit=50',headers=read2)[1]
                self.assertEqual([m['text'] for m in page['messages']],
                    [body['text'],prefix] if state=='SUCCEEDED' else [body['text']])
                self.assertEqual(self.http(reopened,'POST',base+'/turns',body,write2)[1]['state'],state)
                self.assertEqual(len(self.posts),dispatched+1)

    def test_api_local_api_round_trip_preserves_identity_settings_and_usage(self):
        from web_alarm.cloudru_transport import BASE_URL, MODEL_ID, WIRE_MODEL
        from web_alarm.standard_live import prepare_personal_chat
        from ultra_budget_ledger import BudgetLedger
        from web_alarm.server import UI_VERSION
        calls=[]
        async def cloud(req):
            self.assertEqual((req.method,str(req.url)),('POST',BASE_URL+'/chat/completions'))
            calls.append(json.loads(req.content))
            data={'model':WIRE_MODEL,'choices':[dict(index=0,delta={'content':'remote '+str(len(calls))},finish_reason='stop')]}
            data['usage']=dict(prompt_tokens=5,completion_tokens=3,total_tokens=8)
            return httpx.Response(200,headers={'content-type':'text/event-stream'},
                                  content=('data: '+json.dumps(data)+'\n\ndata: [DONE]\n\n').encode())
        self.local_answer='Qwen'+'я'*1899+'!'
        self.assertEqual(len(self.local_answer.encode()),3803)
        target=self.bridge.targets[0]
        target['execution_mode']='CUDA'
        target['limits'].update(context_tokens=200000,max_output_tokens=4096)
        target['capabilities']['max_output_tokens']='supported'
        target['capabilities']['thinking']='supported'
        local=target['target_id']
        personal,root,wid=prepare_personal_chat(self.api)
        ws=personal.workspace_id
        self.api.model_cards.save_external_api(dict(base_revision=self.api.model_cards.external_api()['revision'],
            title='Synthetic standard',api_key='SYNTHETIC-ROUTE-ONLY',timeout_seconds=30))
        def start():
            server=self.serve()
            server.web_alarm_instance={'profile':'standard','ui_version':UI_VERSION}
            server.web_alarm_launch=SimpleNamespace(standard=True)
            _,read,write=self.tokens(server)
            return server,read,write
        server,read,write=start()
        base=f'/ultra/chat/workspaces/{ws}/chats'
        cid='chat_'+uuid4().hex
        self.assertEqual(self.http(server,'POST',base,dict(chat_id=cid,initialize_workspace=True),write)[0],201)
        base+='/'+cid
        def get(path):
            status,response=self.http(server,'GET',base+path,headers=read)
            self.assertEqual(status,200,str(response)[:95])
            return response
        def post(path,body):
            status,response=self.http(server,'POST',base+path,body,write,timeout=40)
            self.assertEqual(status,200,str(response)[:120])
            return response
        settings=dict(answer_tokens=2048,compression_threshold_tokens=250000,context_tokens=200000,
                      show_statistics=True,history_messages=None,context_policy='all',thinking='on')
        self.assertEqual(post('/settings',settings)['settings'],settings)
        results=[]
        with patch('web_alarm.cloudru_transport.httpx.AsyncHTTPTransport', side_effect=lambda **opts:httpx.MockTransport(cloud)):
            for mid,text in [(MODEL_ID,'cloud first'),(local,'local'),(MODEL_ID,'я'*6)]:
                post('/model',dict(model_ref=mid))
                settings_seen=get('/settings?limits=1')
                self.assertEqual(settings_seen['settings'],settings)
                result=post('/turns',dict(idempotency_key=uuid4().hex,model_ref=mid,text=text))
                self.assertEqual(result.get('state'),'SUCCEEDED',str(result.get('diagnostic_code')))
                results.append(result)
            self.assertEqual(len(self.posts),1)
            self.assertEqual(self.posts[0].get('options'),dict(thinking='on',max_output_tokens=2048))
            self.assertEqual([x['content'] for x in self.posts[0]['messages']],['cloud first','remote 1','local'])
            self.assertEqual([x['content'] for x in calls[-1]['messages'][-5:]],
                ['cloud first','remote 1','local',self.local_answer,'я'*6])
            page=get('/messages?limit=50')
            server,read,write=start()
            other=get('/messages?limit=50')
            self.assertEqual(page['messages'],other['messages'])
            self.assertEqual(len({x['message_id'] for x in other['messages']}),6)
            self.assertEqual(get('/settings')['settings'],settings)
            self.assertEqual(get('/model')['model_ref'],MODEL_ID)
            for _ in range(2):
                counts=get('/messages?limit=50')['usage_summary']
                self.assertEqual(counts['attempts'],3)
                self.assertEqual(counts['known']['total_tokens'],21)
            self.assertEqual(len(BudgetLedger(root,wid).recover().attempts),2)
            self.assertEqual(len({r['turn_id'] for r in results}),3)
            self.assertEqual((len(calls),len(self.posts)),(2,1))

    def test_default_standard_send_uses_managed_trust(self):
        _,record=self.service.create_workspace({'title':'STANDARD managed'})
        ws,cid=record['wa_workspace_id'],'chat_'+uuid4().hex
        server=self.serve()
        _,read,write=self.tokens(server)
        self.assertEqual(self.http(server,'POST',f'/ultra/chat/workspaces/{ws}/chats',
            {'chat_id':cid,'initialize_workspace':True},write)[0],201)
        root=Path(self.api.registry.get(ws).workspace_root)
        wid=core.read_workspace_identity_bounded(root)['workspace_id']
        base=f'/ultra/chat/workspaces/{ws}/chats/{cid}'
        target=self.bridge.targets[0]
        self.assertTrue(self.http(server,'GET','/ui/ultra-chat/capability')[1]['turn_test']['colibri_standard'])
        self.assertEqual(self.http(server,'POST',base+'/model',{'model_ref':target['target_id']},write)[0],200)
        body={'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'default route'}
        server.web_alarm_launch=SimpleNamespace(standard=True)
        server.web_alarm_instance={'profile':'standard'}
        status,result=self.http(server,'POST',base+'/turns',body,write)
        self.assertEqual(status,200,result)
        self.assertEqual((result['state'],result['execution_mode']),('SUCCEEDED','COLIBRI_STANDARD'))
        self.assertEqual(len(self.posts),1)
        status,second=self.http(server,'POST',base+'/turns',{**body,'idempotency_key':uuid4().hex},write)
        self.assertEqual((status,second['state']),(200,'SUCCEEDED'))
        reopened=self.serve()
        _,read2,write2=self.tokens(reopened)
        self.assertEqual(self.http(reopened,'GET',base+'/messages?limit=50',headers=read2)[1]['messages'][1]['text'],
                         'Synthetic local answer')
        self.assertEqual(self.http(reopened,'POST',base+'/turns',body,write2)[1]['turn_id'],result['turn_id'])
        self.assertEqual(len(self.posts),2)

    def test_managed_send_rechecks_revoked_trust_after_freeze(self):
        _,record=self.service.create_workspace({'title':'STANDARD revoked trust'})
        ws,cid=record['wa_workspace_id'],'chat_'+uuid4().hex
        server=self.serve()
        server.web_alarm_launch=SimpleNamespace(standard=True)
        server.web_alarm_instance={'profile':'standard'}
        _,_,write=self.tokens(server)
        base=f'/ultra/chat/workspaces/{ws}/chats/{cid}'
        self.assertEqual(self.http(server,'POST',base.rsplit('/',1)[0],
            {'chat_id':cid,'initialize_workspace':True},write)[0],201)
        target=self.bridge.targets[0]
        self.assertEqual(self.http(server,'POST',base+'/model',{'model_ref':target['target_id']},write)[0],200)
        service=server.web_alarm_ultra_chat
        transport=service._colibri_transport
        original=transport.run
        manager=self.api.ultra_connections.managed_client()
        def revoked(f,**kwargs):
            manager.act('disconnect',{'confirmation':'DISCONNECT COLIBRI'})
            manager.act('connect',{'profile':str(self.bridge.profile),'bridge_id':self.bridge.bridge_id})
            return original(f,**kwargs)
        with patch.object(transport,'run',side_effect=revoked):
            status,result=self.http(server,'POST',base+'/turns',
                {'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'synthetic'},write)
        self.assertEqual((status,result.get('state'),result.get('diagnostic_code')),
                         (200,'FAILED','local_binding_changed'))
        self.assertEqual(self.posts,[])

    def test_degraded_one_ready_manager_keeps_catalog_and_one_addressed_post(self):
        self.health_override={"status":"DEGRADED"}
        ready=self.bridge.targets[0]
        targets=[ready]
        for n in range(2,11):
            item={**self.bridge.targets[1],"manager_id":f"mgr{n}","manager_name":f"Manager {n}",
                  "slot_id":f"slot-{n}","model_key":f"key-{n}","model_id":f"engine-{n}",
                  "status":"NOT_READY","instance_id":None,"allowed_operations":[]}
            key=[item[k] for k in ("bridge_id","manager_id","slot_id","model_key")]
            item["target_id"]="tgt_"+hashlib.sha256(canonical(key)).hexdigest()
            targets.append(item)
        self.bridge.targets=targets
        _,record=self.service.create_workspace({'title':'DEGRADED synthetic'})
        ws,cid=record['wa_workspace_id'],'chat_'+uuid4().hex
        server=self.serve()
        server.web_alarm_launch=SimpleNamespace(standard=True)
        server.web_alarm_instance={'profile':'standard'}
        _,read,write=self.tokens(server)
        self.assertEqual(self.http(server,'POST',f'/ultra/chat/workspaces/{ws}/chats',
            {'chat_id':cid,'initialize_workspace':True},write)[0],201)
        root=Path(self.api.registry.get(ws).workspace_root)
        wid=core.read_workspace_identity_bounded(root)['workspace_id']
        base=f'/ultra/chat/workspaces/{ws}/chats/{cid}'
        evm=self.http(server,'GET','/ultra/connections')[1]['columns']['local_llm']['connections']
        models=self.http(server,'GET','/ui/ultra-chat/capability')[1]['turn_test']['models']
        local=[m for m in models if m.get('is_local')]
        self.assertEqual(len(evm),10)
        self.assertEqual(len(local),10)
        self.assertEqual(sum(m['availability']=='AVAILABLE' for m in local),1)
        self.assertTrue(all(m['status']=='REGISTERED' for m in evm))
        self.assertEqual(self.http(server,'POST',base+'/model',{'model_ref':targets[1]['target_id']},write)[0],400)
        self.assertEqual(self.posts,[])
        self.assertEqual(self.http(server,'POST',base+'/model',{'model_ref':ready['target_id']},write)[0],200)
        body={'idempotency_key':uuid4().hex,'model_ref':ready['target_id'],'text':'one of ten'}
        result=self.http(server,'POST',base+'/turns',body,write)
        self.assertEqual((result[0],result[1]['state']),(200,'SUCCEEDED'))
        self.assertEqual(len(self.posts),1)
        manager=self.api.ultra_connections.managed_client()
        self.assertEqual(manager.act('disconnect',{'confirmation':'DISCONNECT COLIBRI'})['state'],'DISCONNECTED')
        self.assertEqual(self.http(server,'GET',base+'/messages?limit=50',headers=read)[1]['messages'][-1]['text'],
                         'Synthetic local answer')
        self.assertEqual(self.http(server,'POST',base+'/turns',
            {'idempotency_key':uuid4().hex,'model_ref':ready['target_id'],'text':'after disconnect'},write)[0],403)
        manager.act('connect',{'profile':str(self.bridge.profile),'bridge_id':self.bridge.bridge_id})
        self.assertEqual(self.http(server,'POST',base+'/turns',
            {'idempotency_key':uuid4().hex,'model_ref':ready['target_id'],'text':'explicitly reconnected'},write)[0],200)
        self.assertEqual(manager.act('delete',{'confirmation':'DELETE COLIBRI'})['state'],'NOT_CONNECTED')
        self.assertEqual(self.http(server,'GET',base+'/messages?limit=50',headers=read)[1]['messages'][-1]['text'],
                         'Synthetic local answer')
        self.assertEqual(len(self.posts),2)

    def test_browser_cannot_supply_authority_and_no_secret_is_persisted(self):
        _,cid,server,_,write,base,root,wid=self.application()
        target=self.bridge.targets[0]
        self.http(server,'POST',base+'/model',{'model_ref':target['target_id']},write)
        self.grant(wid,cid)
        body={'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'secret check'}
        for injected in ({'permission':True},{'grant':'owner'},{'instance_id':target['instance_id']},
                         {'authorization':'Bearer forged'}):
            self.assertEqual(self.http(server,'POST',base+'/turns',{**body,**injected},write)[0],400)
        self.assertEqual(self.posts,[])
        self.assertEqual(self.http(server,'POST',base+'/turns',body,write)[1]['state'],'SUCCEEDED')
        private=b''.join(path.read_bytes() for path in (root/'.ultra').rglob('*') if path.is_file())
        self.assertNotIn(b'X'*64,private)
        self.assertNotIn(str(self.bridge.profile).encode(),private)

    def test_missing_expired_revoked_and_mismatched_permission_never_posts(self):
        _,cid,server,_,write,base,_,wid=self.application()
        target=self.bridge.targets[0]
        self.assertEqual(self.http(server,'POST',base+'/model',{'model_ref':target['target_id']},write)[0],200)
        def send():
            return self.http(server,'POST',base+'/turns',
                {'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'denied'},write)
        self.assertEqual(send()[0],403)
        self.grant(wid,cid)
        self.grants.revoke(wid,cid)
        self.assertEqual(send()[0],403)
        self.grant(wid,cid)
        record=self.grants._grants[(wid,cid)]
        self.grants._grants[(wid,cid)]=(*record[:4],0,False)
        self.assertEqual(send()[0],403)
        self.grant(wid,'chat_'+uuid4().hex)
        self.assertEqual(send()[0],403)
        self.grant(wid,cid,self.bridge.targets[1])
        self.assertEqual(send()[0],403)
        self.grants.issue(workspace_id=wid,chat_id=cid,bridge_id=self.bridge.bridge_id,
            launch_identity='e'*32,target_id=target['target_id'],instance_id=target['instance_id'],ttl_seconds=60)
        self.assertEqual(send()[1]['error']['code'],'local_permission_required')
        self.grant(wid,cid,instance='f'*32)
        self.assertEqual(send()[0],409)
        self.assertEqual(self.posts,[])

    def test_permission_revoked_after_freeze_is_checked_at_dispatch(self):
        _,cid,server,_,write,base,_,wid=self.application()
        target=self.bridge.targets[0]
        self.assertEqual(self.http(server,'POST',base+'/model',{'model_ref':target['target_id']},write)[0],200)
        self.grant(wid,cid)
        original=self.transport.run
        def revoked(f,**kwargs):
            self.grants.revoke(wid,cid)
            return original(f,**kwargs)
        with patch.object(self.transport,'run',side_effect=revoked):
            status,result=self.http(server,'POST',base+'/turns',
                {'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'revoke during preflight'},write)
        self.assertEqual((status,result['state']),(200,'FAILED'))
        self.assertEqual(self.posts,[])

    def test_stale_instance_refused_before_post_and_stream_loss_unknown_once(self):
        _,cid,server,read,write,base,_,wid=self.application()
        target=self.bridge.targets[0]
        self.assertEqual(self.http(server,'POST',base+'/model',{'model_ref':target['target_id']},write)[0],200)
        self.grant(wid,cid)
        original=self.transport.run
        def changed(f,**kwargs):
            target['instance_id']='e'*32
            return original(f,**kwargs)
        with patch.object(self.transport,'run',side_effect=changed):
            status,failed=self.http(server,'POST',base+'/turns',
                {'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'stale'},write)
        self.assertEqual((status,failed['state']),(200,'FAILED'))
        self.assertEqual(self.posts,[])
        target['instance_id']='1'*32
        self.grant(wid,cid)
        self.stream_mode='truncated'
        body={'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'uncertain'}
        status,unknown=self.http(server,'POST',base+'/turns',body,write)
        self.assertEqual((status,unknown['state']),(200,'UNKNOWN'))
        self.assertEqual(unknown['partial_answer'],'Synthetic local answer')
        self.assertEqual(len(self.posts),1)
        self.assertEqual(self.http(server,'POST',base+'/turns',body,write)[1]['turn_id'],unknown['turn_id'])
        self.assertEqual(len(self.posts),1)
        self.grant(wid,cid)
        status,error=self.http(server,'POST',base+'/turns',{**body,'idempotency_key':uuid4().hex},write)
        self.assertEqual((status,error['error']['code']),(409,'local_request_unresolved'))
        self.assertEqual(len(self.posts),1)
        page=self.http(server,'GET',base+'/messages?limit=50',headers=read)[1]
        self.assertEqual([m['role'] for m in page['messages']],['user','user'])

    def test_per_chat_target_choice_and_ordered_context(self):
        ws,cid,server,read,write,base,_,wid=self.application()
        second='chat_'+uuid4().hex
        second_base=f'/ultra/chat/workspaces/{ws}/chats/{second}'
        self.assertEqual(self.http(server,'POST',f'/ultra/chat/workspaces/{ws}/chats',
            {'chat_id':second},write)[0],201)
        first_target,other_target=self.bridge.targets
        self.assertEqual(first_target['display_name'],other_target['display_name'])
        self.assertNotEqual(first_target['target_id'],other_target['target_id'])
        self.assertEqual(self.http(server,'POST',base+'/model',
            {'model_ref':first_target['target_id']},write)[0],200)
        self.assertEqual(self.http(server,'POST',second_base+'/model',
            {'model_ref':other_target['target_id']},write)[0],200)
        self.grant(wid,cid)
        body=lambda text,ref:{'idempotency_key':uuid4().hex,'model_ref':ref,'text':text}
        wrong=body('foreign grant',other_target['target_id'])
        self.assertEqual(self.http(server,'POST',second_base+'/turns',wrong,write)[0],403)
        self.assertEqual(self.posts,[])
        first=body('first',first_target['target_id'])
        self.assertEqual(self.http(server,'POST',base+'/turns',first,write)[1]['state'],'SUCCEEDED')
        self.assertEqual(len(self.posts),1)
        self.assertEqual(self.http(server,'POST',base+'/turns',body('no second permit',first_target['target_id']),write)[0],403)
        self.assertEqual(len(self.posts),1)
        self.grant(wid,cid)
        self.assertEqual(self.http(server,'POST',base+'/turns',body('second',first_target['target_id']),write)[1]['state'],'SUCCEEDED')
        self.assertEqual(self.posts[1]['messages'],[
            {'role':'user','content':'first'},
            {'role':'assistant','content':'Synthetic local answer'},
            {'role':'user','content':'second'}])
        self.assertEqual(self.http(server,'GET',base+'/model',headers=read)[1]['model_ref'],first_target['target_id'])
        self.assertEqual(self.http(server,'GET',second_base+'/model',headers=read)[1]['model_ref'],other_target['target_id'])

    def test_duplicate_sse_event_is_unknown_without_retry(self):
        _,cid,server,_,write,base,_,wid=self.application()
        target=self.bridge.targets[0]
        self.http(server,'POST',base+'/model',{'model_ref':target['target_id']},write)
        self.grant(wid,cid)
        self.stream_mode='duplicate'
        body={'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'duplicate SSE'}
        status,result=self.http(server,'POST',base+'/turns',body,write)
        self.assertEqual((status,result['state']),(200,'UNKNOWN'))
        self.assertEqual(len(self.posts),1)
        self.http(server,'POST',base+'/turns',body,write)
        self.assertEqual(len(self.posts),1)

    def test_producer_slot_busy_rejects_inference_but_requires_one_bridge_post(self):
        _,cid,server,read,write,base,_,wid=self.application()
        target=self.bridge.targets[0]
        self.http(server,'POST',base+'/model',{'model_ref':target['target_id']},write)
        self.grant(wid,cid)
        self.stream_mode='slot_busy'
        body={'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'occupied'}
        status,result=self.http(server,'POST',base+'/turns',body,write)
        self.assertEqual((status,result['state']),(200,'FAILED'))
        self.assertEqual(result['diagnostic_code'],'slot_busy')
        self.assertEqual(len(self.posts),1)
        self.assertEqual([m['role'] for m in self.http(server,'GET',base+'/messages',headers=read)[1]['messages']],
                         ['user'])
        self.http(server,'POST',base+'/turns',body,write)
        self.assertEqual(len(self.posts),1)

    def test_switch_during_active_turn_keeps_frozen_target(self):
        _,cid,server,_,write,base,_,wid=self.application()
        first,second=self.bridge.targets
        self.http(server,'POST',base+'/model',{'model_ref':first['target_id']},write)
        self.grant(wid,cid)
        self.stream_mode='blocked_normal'
        body={'idempotency_key':uuid4().hex,'model_ref':first['target_id'],'text':'frozen'}
        with ThreadPoolExecutor(max_workers=1) as pool:
            future=pool.submit(self.http,server,'POST',base+'/turns',body,write)
            try:
                self.assertTrue(self.bridge_started.wait(5))
                self.assertEqual(self.http(server,'POST',base+'/model',
                    {'model_ref':second['target_id']},write)[0],200)
            finally:
                self.bridge_release.set()
            status,result=future.result(timeout=10)
        self.assertEqual((status,result['state']),(200,'SUCCEEDED'))
        self.assertEqual(len(self.posts),1)
        self.assertEqual(self.posts[0]['target_id'],first['target_id'])

    def test_active_cancel_uses_same_standard_turn_and_no_resend(self):
        _,cid,server,read,write,base,_,wid=self.application()
        target=self.bridge.targets[0]
        self.http(server,'POST',base+'/model',{'model_ref':target['target_id']},write)
        self.grant(wid,cid)
        self.stream_mode='blocked_cancel'
        body={'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'cancel'}
        with ThreadPoolExecutor(max_workers=1) as pool:
            future=pool.submit(self.http,server,'POST',base+'/turns',body,write)
            try:
                self.assertTrue(self.bridge_started.wait(5))
                active=self.http(server,'GET',base+'/turns/by-key/'+body['idempotency_key'],headers=read)[1]
                status,_=self.http(server,'POST',base+'/turns/'+active['turn_id']+'/cancel',{},write)
                self.assertEqual(status,200)
            finally:
                self.bridge_release.set()
            status,result=future.result(timeout=10)
        self.assertEqual((status,result['state']),(200,'CANCELLED'))
        self.assertEqual(len(self.posts),1)
        self.assertEqual(self.http(server,'POST',base+'/turns',body,write)[1]['state'],'CANCELLED')
        self.assertEqual(len(self.posts),1)


if __name__=='__main__':
    unittest.main()
