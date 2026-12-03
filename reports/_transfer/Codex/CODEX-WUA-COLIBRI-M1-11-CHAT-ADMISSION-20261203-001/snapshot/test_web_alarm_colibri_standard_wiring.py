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
        self.capacity_check=StandardColibriTransport.require_admission_capacity
        # The fixture simulates a positive selected-instance producer preflight.
        # Production has no such proof in v1. The fail-closed test restores it.
        synthetic=patch.object(StandardColibriTransport,'require_admission_capacity',autospec=True)
        self.addCleanup(synthetic.stop)
        self.synthetic_capacity=synthetic.start()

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
        delta=dict(type='delta',sequence=1,**common,text='Synthetic local answer')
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

    def test_default_standard_server_recovers_managed_binding_and_requires_server_grant(self):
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
        self.assertEqual(self.http(server,'POST',base+'/turns',body,write)[0],403)
        self.assertEqual(self.posts,[])
        service=server.web_alarm_ultra_chat
        server.web_alarm_launch=SimpleNamespace(standard=True)
        server.web_alarm_instance={'profile':'standard'}
        with patch.object(service,'_confirm_local_turn',return_value=True) as confirm:
            status,grant=self.http(server,'POST',base+'/local-admission',{'action':'request'},write)
            self.assertEqual((status,grant),(200,{'state':'GRANTED','uses':1,'ttl_seconds':60}))
            self.assertEqual(confirm.call_args.args[:2],(wid,cid))
            self.assertEqual(confirm.call_args.args[2]['target_id'],target['target_id'])
        self.assertEqual(self.posts,[])
        result=self.http(server,'POST',base+'/turns',body,write)[1]
        self.assertEqual((result['state'],result['execution_mode']),('SUCCEEDED','COLIBRI_STANDARD'))
        self.assertEqual(len(self.posts),1)
        self.assertEqual(self.http(server,'POST',base+'/turns',{**body,'idempotency_key':uuid4().hex},write)[0],403)
        reopened=self.serve()
        _,read2,write2=self.tokens(reopened)
        self.assertEqual(self.http(reopened,'GET',base+'/messages?limit=50',headers=read2)[1]['messages'][1]['text'],
                         'Synthetic local answer')
        self.assertEqual(self.http(reopened,'POST',base+'/turns',body,write2)[1]['turn_id'],result['turn_id'])
        self.assertEqual(len(self.posts),1)

    def test_owner_admission_route_keeps_unverified_capacity_closed(self):
        _,cid,server,_,write,base,_,wid=self.application()
        target=self.bridge.targets[0]
        self.assertEqual(self.http(server,'POST',base+'/model',{'model_ref':target['target_id']},write)[0],200)
        body={'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'synthetic'}
        status,error=self.http(server,'POST',base+'/turns',body,write)
        self.assertEqual((status,error['error']['code']),(403,'local_permission_required'))
        server.web_alarm_launch=SimpleNamespace(standard=True)
        server.web_alarm_instance={'profile':'standard'}
        with patch.object(StandardColibriTransport,'require_admission_capacity',self.capacity_check), \
                patch.object(server.web_alarm_ultra_chat,'_confirm_local_turn') as confirm:
            status,error=self.http(server,'POST',base+'/local-admission',{'action':'request'},write)
            self.assertEqual((status,error['error']['code']),(409,'local_capacity_unverified'))
            confirm.assert_not_called()
            self.grant(wid,cid)
            status,error=self.http(server,'POST',base+'/turns',body,write)
            self.assertEqual((status,error['error']['code']),(409,'local_capacity_unverified'))
        self.assertEqual(self.posts,[])

    def test_owner_admission_denies_browser_authority_and_revokes(self):
        _,cid,server,read,write,base,_,wid=self.application()
        target=self.bridge.targets[0]
        self.http(server,'POST',base+'/model',{'model_ref':target['target_id']},write)
        path=base+'/local-admission'
        request={'action':'request'}
        service=server.web_alarm_ultra_chat
        with patch.object(service,'_confirm_local_turn',return_value=False) as confirm:
            self.assertEqual(self.http(server,'POST',path,request,write)[0],403)
            server.web_alarm_launch=SimpleNamespace(standard=True)
            server.web_alarm_instance={'profile':'standard'}
            self.assertEqual(self.http(server,'POST',path,request,read)[0],403)
            self.assertEqual(self.http(server,'POST',path,request,{**write,'Origin':'http://foreign.invalid'})[0],403)
            for injected in ({'confirmation':True},{'grant':True},{'instance_id':target['instance_id']},
                             {'target_id':target['target_id']},{'launch_identity':'b'*32},{'chat_id':cid}):
                self.assertEqual(self.http(server,'POST',path,{**request,**injected},write)[0],400)
            confirm.assert_not_called()
            status,error=self.http(server,'POST',path,request,write)
            self.assertEqual((status,error['error']['code']),(403,'local_owner_confirmation_denied'))
            confirm.side_effect=lambda *_: self.http(server,'POST',path,{'action':'revoke'},write)[0]==200
            self.assertEqual(self.http(server,'POST',path,request,write)[0],409)
            confirm.side_effect=None
            confirm.return_value=True
            self.assertEqual(self.http(server,'POST',path,request,write)[0],200)
        self.assertEqual(self.http(server,'POST',path,{'action':'revoke'},write)[1],{'state':'REVOKED'})
        self.assertEqual(self.http(server,'POST',base+'/turns',
            {'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'revoked'},write)[0],403)
        self.assertEqual(self.posts,[])

    def test_owner_admission_classifies_producer_states_before_post(self):
        _,cid,server,_,write,base,_,_=self.application()
        target=self.bridge.targets[0]
        self.http(server,'POST',base+'/model',{'model_ref':target['target_id']},write)
        server.web_alarm_launch=SimpleNamespace(standard=True)
        server.web_alarm_instance={'profile':'standard'}
        for state, code in [('BUSY','slot_busy'),('UNKNOWN','local_capacity_unverified'),
                            ('NOT_READY','target_not_ready'),('READY','chat_permission_required')]:
            with self.subTest(state=state):
                target.update(status=state,allowed_operations=[])
                status,error=self.http(server,'POST',base+'/local-admission',{'action':'request'},write)
                self.assertEqual((status,error['error']['code']),(409,code))
        self.assertEqual(self.posts,[])

    def test_owner_confirmation_does_not_transfer_to_replaced_instance(self):
        _,cid,server,_,write,base,_,_=self.application()
        target=self.bridge.targets[0]
        self.http(server,'POST',base+'/model',{'model_ref':target['target_id']},write)
        server.web_alarm_launch=SimpleNamespace(standard=True)
        server.web_alarm_instance={'profile':'standard'}
        def replaced(*_):
            target['instance_id']='e'*32
            return True
        with patch.object(server.web_alarm_ultra_chat,'_confirm_local_turn',side_effect=replaced):
            reply=self.http(server,'POST',base+'/local-admission',{'action':'request'},write)
        self.assertEqual((reply[0],reply[1]['error']['code']),(409,'local_binding_changed'))
        self.assertEqual(self.http(server,'POST',base+'/turns',
            {'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'synthetic'},write)[0],403)
        self.assertEqual(self.posts,[])

    def test_dispatch_rechecks_capacity_and_client_reachability(self):
        _,cid,server,_,write,base,_,wid=self.application()
        target=self.bridge.targets[0]
        self.http(server,'POST',base+'/model',{'model_ref':target['target_id']},write)
        self.grant(wid,cid)
        check=self.transport.run
        body={'idempotency_key':uuid4().hex,'model_ref':target['target_id'],'text':'synthetic'}
        def changes_at_dispatch(f,**kwargs):
            with patch.object(StandardColibriTransport,'require_admission_capacity',self.capacity_check):
                return check(f,**kwargs)
        with patch.object(self.transport,'run',side_effect=changes_at_dispatch):
            status,result=self.http(server,'POST',base+'/turns',body,write)
        self.assertEqual((status,result['state'],result['diagnostic_code']),
                         (200,'FAILED','local_capacity_unverified'))
        def lost(*args,**kwargs):
            raise httpx.ConnectError('synthetic unavailable')
        with patch.object(self.bridge,'handle',side_effect=lost):
            status,error=self.http(server,'POST',base+'/turns',{**body,'idempotency_key':uuid4().hex},write)
        self.assertEqual((status,error['error']['code']),(409,'transport_error'))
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
        server.web_alarm_ultra_chat._colibri_grants.issue(workspace_id=wid,chat_id=cid,
            bridge_id=self.bridge.bridge_id,launch_identity=self.bridge.discovery['launch_identity'],
            target_id=ready['target_id'],instance_id=ready['instance_id'],ttl_seconds=60)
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
            {'idempotency_key':uuid4().hex,'model_ref':ready['target_id'],'text':'stale consent'},write)[0],403)
        self.assertEqual(manager.act('delete',{'confirmation':'DELETE COLIBRI'})['state'],'NOT_CONNECTED')
        self.assertEqual(self.http(server,'GET',base+'/messages?limit=50',headers=read)[1]['messages'][-1]['text'],
                         'Synthetic local answer')
        self.assertEqual(len(self.posts),1)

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
