import json
from pathlib import Path
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from uuid import uuid4
import context_storage as core
import run_store as runs
from web_alarm.agent_loop import OfflineAgentBinding
from web_alarm.ordinary_provider import OrdinaryProviderFactory, MODEL_ID
import test_web_alarm_ordinary_application as app


class AgentChatTests(app.s5.Fixture):
    serve=app.s5.HttpAndTkTests.serve
    http=app.s5.HttpAndTkTests.http
    tokens=app.s5.HttpAndTkTests.tokens

    def setUp(self):
        super().setUp()
        self.api=app.WebAlarmApi(self.root/'registry')
        self.service=app.OrdinaryCoreChatService(self.api.registry,self.root)
        # Full production legacy import, including MCP registration, under the offline guard.
        import server
        self.legacy=server
        self.seen=[]
        self.calls=[('list_dir',{'path':'docs'}),('read_file',{'path':'docs/sample.txt'}),
                    ('find_text',{'path':'docs/sample.txt','text':'needle'}),
                    ('read_file_range',{'path':'docs/sample.txt','start_line':1,'end_line':2})]
        self.hook=None
        self.binding=OfflineAgentBinding(self.api.registry,self.root,model=MODEL_ID,
                       supports_tools=True,transport=self.model,legacy=server)
        self.fixture=app.transport.OfflineHTTPFixture(body=json.dumps({
            'choices':[{'message':{'role':'assistant','content':'ordinary answer'}}],
            'usage':{'prompt_tokens':7,'completion_tokens':5,'total_tokens':12}}).encode())
        self.factory=OrdinaryProviderFactory.offline_application(self.api.registry,self.root,self.fixture,
                                                               agent_binding=self.binding)

    def model(self,payload):
        self.seen.append(payload)
        if self.hook: self.hook(payload)
        prior=[m for m in payload['messages'] if m['role']=='tool']
        if len(prior)<len(self.calls):
            name,args=self.calls[len(prior)]
            msg={'role':'assistant','content':None,'tool_calls':[{'id':'call_'+str(len(prior)),
                   'type':'function','function':{'name':name,'arguments':json.dumps(args)}}]}
            finish='tool_calls'
        else:
            msg={'role':'assistant','content':'agent final: needle'};finish='stop'
        return {'model':MODEL_ID,'choices':[{'message':msg,'finish_reason':finish}]}

    def application(self):
        _,v=self.service.create_workspace({'title':'AG0006 offline'})
        ws=v['wa_workspace_id'];cid='chat_'+uuid4().hex
        server=self.serve(ordinary_factory=self.factory)
        cap,read,write=self.tokens(server)
        base=f'/ultra/chat/workspaces/{ws}/chats/{cid}'
        self.assertEqual(self.http(server,'POST',base.rsplit('/',1)[0],
            {'chat_id':cid,'initialize_workspace':True},write)[0],201)
        root=Path(self.api.registry.get(ws).workspace_root)
        (root/'docs').mkdir();(root/'docs/sample.txt').write_bytes(b'alpha\nneedle\nomega')
        wid=core.read_workspace_identity_bounded(root)['workspace_id']
        self.binding.issue(root,wid,cid,read_scope='docs')
        return ws,cid,server,cap,read,write,base,root,wid

    @staticmethod
    def body():
        return dict(idempotency_key=uuid4().hex,model_ref=MODEL_ID,text='Inspect docs',agent_mode='READ')

    def test_agent_terminal_recovers_after_raw_publication_without_reexecution(self):
        ws,cid,server,_,_,write,base,root,wid=self.application()
        body=self.body()
        original=core._publish_new_file
        prepare=core._prefetch_raw_positions
        phases=[]
        saved=[]
        def observe(*args):
            phases.append(bool(core._held_writer_locks()))
            return prepare(*args)
        def lost_ack(anchor,parts,data):
            original(anchor,parts,data)
            if parts[-2]=='messages' and json.loads(data)['role']=='assistant':
                saved.append(data)
                raise OSError('lost assistant acknowledgement')
        with patch.object(core,'_prefetch_raw_positions',observe):
            with patch.object(core,'_publish_new_file',lost_ack):
                self.assertEqual(self.http(server,'POST',base+'/turns',body,write)[0],503)
            self.assertEqual(len(saved),1)
            calls=len(self.seen)
            self.assertEqual(calls,5)
            restart=self.serve()
            _,_,again=self.tokens(restart)
            status,result=self.http(restart,'POST',base+'/turns',body,again)
            self.assertEqual((status,result.get('state')),(200,'SUCCEEDED'))
            self.assertEqual(len(self.seen),calls)
        self.assertEqual(phases,[False,False,False])
        path=root/'.ultra/chats'/cid/'messages'/(result['assistant_message_id']+'.json')
        self.assertEqual(path.read_bytes(),saved[0])
        self.assertEqual([m['raw_seq'] for m in core.load_chat_messages(root,cid)],[1,2])

    def test_http_all_four_reads_one_turn_history_and_restart(self):
        ws,cid,s,cap,r,w,b,root,wid=self.application();body=self.body()
        before=(root/'docs/sample.txt').read_bytes()
        status,result=self.http(s,'POST',b+'/turns',body,w)
        self.assertEqual((status,result.get('state')),(200,'SUCCEEDED'),result)
        self.assertEqual(result['execution_mode'],'AGENT_READ_OFFLINE')
        self.assertEqual([t['name'] for t in result['tools']],[c[0] for c in self.calls])
        self.assertTrue(all(t['status']=='RESULT' for t in result['tools']))
        self.assertEqual(result['tools'][1]['result']['content'],'alpha\nneedle\nomega')
        self.assertEqual(result['tools'][2]['result']['count'],1)
        self.assertEqual(len(self.seen),5)
        self.assertEqual(len([m for m in self.seen[-1]['messages'] if m['role']!='system']),9)
        self.assertEqual(self.fixture.token_calls,0)
        self.assertEqual((root/'docs/sample.txt').read_bytes(),before)
        history=self.http(s,'GET',b+'/messages?limit=50',headers=r)[1]
        self.assertEqual([m['text'] for m in history['messages']],['Inspect docs','agent final: needle'])
        index=runs.load_workspace_run_index(root)
        self.assertEqual(len(index['runs']),1)
        # No binding after restart: persisted evidence only, never execute again.
        restart=self.serve();_,r2,w2=self.tokens(restart)
        self.assertEqual(self.http(restart,'POST',b+'/turns',body,w2)[1],result)
        self.assertEqual(self.http(restart,'GET',b+'/turns/latest',headers=r2)[1]['turn'],result)
        self.assertEqual(len(self.seen),5)
        # Ordinary path still uses its own verified transport, on the same chat/history.
        ordinary=self.body();ordinary.pop('agent_mode');ordinary['text']='Continue normally'
        ordinary_result=self.http(s,'POST',b+'/turns',ordinary,w)
        self.assertEqual((ordinary_result[0],ordinary_result[1].get('state')),(200,'SUCCEEDED'),ordinary_result)
        self.assertEqual(self.fixture.token_calls,1)

    def test_no_grant_browser_forgery_unsupported_and_cross_chat(self):
        ws,cid,s,cap,r,w,b,root,wid=self.application()
        self.binding.revoke(root,wid,cid)
        self.assertEqual(self.http(s,'POST',b+'/turns',self.body(),w)[0],403)
        forged={**self.body(),'grant':True}
        self.assertEqual(self.http(s,'POST',b+'/turns',forged,w)[0],400)
        self.assertEqual(self.http(s,'POST',b+'/turns',self.body())[0],403)
        unsupported=self.body();unsupported['model_ref']='tgt_'+'a'*64
        self.assertEqual(self.http(s,'POST',b+'/turns',unsupported,w)[0],403)
        cid2='chat_'+uuid4().hex
        self.assertEqual(self.http(s,'POST',b.rsplit('/',1)[0],{'chat_id':cid2},w)[0],201)
        self.assertEqual(self.http(s,'POST',b.rsplit('/',1)[0]+'/'+cid2+'/turns',self.body(),w)[0],403)
        self.assertFalse(self.seen)

    def test_write_delete_scope_and_duplicate_call_denied(self):
        ws,cid,s,cap,r,w,b,root,wid=self.application()
        for name,args in [('write_file',{'path':'docs/sample.txt'}),('delete_file',{'path':'docs/sample.txt'}),
                          ('read_file',{'path':'../outside.txt'}),('read_file',{'path':'.ultra/workspace.json'})]:
            self.calls=[(name,args)];self.seen.clear()
            result=self.http(s,'POST',b+'/turns',self.body(),w)
            self.assertEqual((result[0],result[1].get('state')),(200,'FAILED'),result)
            self.assertEqual(result[1]['tools'],[])
        self.assertEqual((root/'docs/sample.txt').read_text(),'alpha\nneedle\nomega')

    def test_revoke_and_concurrent_change_discard_result(self):
        ws,cid,s,cap,r,w,b,root,wid=self.application()
        self.hook=lambda _:self.binding.revoke(root,wid,cid)
        result=self.http(s,'POST',b+'/turns',self.body(),w)[1]
        self.assertEqual(result['state'],'FAILED');self.assertFalse(result['tools'])
        self.binding.issue(root,wid,cid,read_scope='docs');self.hook=None
        original=self.legacy._agent_read_file
        def mutate(*args,**kwargs):
            result=original(*args,**kwargs)
            (root/'docs/sample.txt').write_text('changed',encoding='utf-8')
            return result
        self.calls=[('read_file',{'path':'docs/sample.txt'})]
        with patch.object(self.legacy,'_agent_read_file',mutate):
            result=self.http(s,'POST',b+'/turns',self.body(),w)[1]
        self.assertNotEqual(result['state'],'SUCCEEDED')
        self.assertEqual(result['tools'][0]['status'],'REFUSED')
        self.assertIsNone(result['tools'][0]['result'])

    def test_cancel_active_unknown_and_no_restart_execution(self):
        ws,cid,s,cap,r,w,b,root,wid=self.application();body=self.body()
        entered,release=threading.Event(),threading.Event()
        def block(_): entered.set();self.assertTrue(release.wait(8))
        self.hook=block
        with ThreadPoolExecutor(1) as pool:
            pending=pool.submit(self.http,s,'POST',b+'/turns',body,w)
            self.assertTrue(entered.wait(5))
            latest=self.http(s,'GET',b+'/turns/latest',headers=r)[1]['turn']
            cancelled=self.http(s,'POST',b+'/turns/'+latest['turn_id']+'/cancel',{},w)[1]
            self.assertEqual(cancelled['state'],'UNKNOWN')
            release.set();result=pending.result()[1]
        self.assertEqual(result['state'],'CANCELLED');self.assertFalse(result['tools'])
        self.assertEqual(len(self.seen),1)
        self.assertEqual(self.http(s,'POST',b+'/turns',body,w)[1]['state'],'CANCELLED')
        self.assertEqual(len(self.seen),1)

    def test_transport_unknown_is_durable_and_never_replayed(self):
        ws,cid,s,cap,r,w,b,root,wid=self.application();body=self.body()
        def fail(_): raise OSError('synthetic transport loss')
        self.hook=fail
        result=self.http(s,'POST',b+'/turns',body,w)[1]
        self.assertEqual(result['state'],'UNKNOWN')
        self.assertEqual(self.http(s,'POST',b+'/turns',body,w)[1],result)
        self.assertEqual(len(self.seen),1)


    def test_real_child_loss_after_tool_reopens_unknown_without_execution(self):
        import subprocess
        import sys
        ws,cid,s,cap,r,w,b,root,wid=self.application();body=self.body()
        code = r"""
import os,sys,json
from pathlib import Path
import httpx
from web_alarm.server import WebAlarmApi
from web_alarm.ordinary_provider import OrdinaryProviderFactory,OrdinaryApplicationChatService,MODEL_ID
from web_alarm.agent_loop import OfflineAgentBinding
from ordinary_gigachat_transport import OfflineHTTPFixture
import server
base=Path(sys.argv[1]);ws,cid,wid=sys.argv[2:5];body=json.loads(sys.argv[5])
def deny(event,args):
 if event=='socket.connect': raise RuntimeError('child external I/O denied')
sys.addaudithook(deny)
api=WebAlarmApi(base/'registry')
def model(payload):
 if any(m['role']=='tool' for m in payload['messages']): os._exit(77)
 return {'model':MODEL_ID,'choices':[{'finish_reason':'tool_calls','message':{
  'role':'assistant','content':None,'tool_calls':[{'id':'lost_call','type':'function',
  'function':{'name':'read_file','arguments':json.dumps({'path':'docs/sample.txt'})}}]}}]}
binding=OfflineAgentBinding(api.registry,base,model=MODEL_ID,transport=model,legacy=server,supports_tools=True)
binding.issue(Path(api.registry.get(ws).workspace_root),wid,cid,read_scope='docs')
f=OrdinaryProviderFactory.offline_application(api.registry,base,OfflineHTTPFixture(body=b'{}'),agent_binding=binding)
OrdinaryApplicationChatService(api.registry,f,api=api).submit_turn(ws,cid,body)
os._exit(78)
"""
        child=subprocess.run([sys.executable,'-c',code,str(self.root),ws,cid,wid,json.dumps(body)],
                             capture_output=True,timeout=20)
        self.assertEqual(child.returncode,77,child.stderr.decode(errors='replace'))
        reopened=self.serve();_,r2,w2=self.tokens(reopened)
        recovered=self.http(reopened,'POST',b+'/turns',body,w2)[1]
        self.assertEqual(recovered['state'],'UNKNOWN')
        self.assertEqual(len(recovered['tools']),1)
        self.assertEqual(recovered['tools'][0]['call_id'],'lost_call')
        self.assertEqual(recovered['tools'][0]['status'],'RESULT')
        self.assertFalse(self.seen)
        self.assertEqual(self.http(reopened,'POST',b+'/turns',body,w2)[1],recovered)
        summary=runs.load_run_summary(root,recovered['run_id'],cid)
        self.assertEqual(summary['turn']['state'],'ATTEMPTING')
        self.assertEqual(len([x for x in runs.load_stream_records(root,recovered['run_id'],'SERVER')
                              if x['event']=='agent_tool_started']),1)

    def test_workspace_isolation_expiry_and_ordinary_mode_cannot_dispatch(self):
        ws,cid,s,cap,r,w,b,root,wid=self.application()
        _,other=self.service.create_workspace({'title':'second isolated'})
        other_id=other['wa_workspace_id'];cid2='chat_'+uuid4().hex
        other_base=f'/ultra/chat/workspaces/{other_id}/chats/{cid2}'
        self.assertEqual(self.http(s,'POST',other_base.rsplit('/',1)[0],
            {'chat_id':cid2,'initialize_workspace':True},w)[0],201)
        self.assertEqual(self.http(s,'POST',other_base+'/turns',self.body(),w)[0],403)
        with self.binding._lock:
            self.binding._grants[(str(root),wid,cid)]['expires']=0
        self.assertEqual(self.http(s,'POST',b+'/turns',self.body(),w)[0],403)
        self.assertFalse(self.seen)
        self.binding.issue(root,wid,cid,read_scope='docs')
        body=self.body();result=self.http(s,'POST',b+'/turns',body,w)[1]
        count=len(self.seen)
        plain=dict(body);plain.pop('agent_mode')
        self.assertEqual(self.http(s,'POST',b+'/turns',plain,w)[0],409)
        self.assertEqual(len(self.seen),count)
        # Full legacy startup has registered functions, but created no backup directory.
        self.assertTrue(hasattr(self.legacy,'mcp'))
        self.assertFalse(self.legacy.BACKUP_BASE.exists())


    def test_acl_denial_and_hardlink_block_before_model(self):
        import os
        import csv
        import subprocess
        ws,cid,s,cap,r,w,b,root,wid=self.application()
        file=root/'docs/sample.txt'
        os.link(file,root/'outside-alias.txt')
        self.assertEqual(self.http(s,'POST',b+'/turns',self.body(),w)[0],403)
        (root/'outside-alias.txt').unlink()
        sid=next(csv.reader(subprocess.check_output(['whoami','/user','/fo','csv','/nh'],text=True).strip().splitlines()))[1]
        token='*'+sid
        self.assertEqual(subprocess.run(['icacls',str(file),'/deny',token+':(RD)'],capture_output=True).returncode,0)
        try:
            self.assertEqual(self.http(s,'POST',b+'/turns',self.body(),w)[0],403)
        finally:
            self.assertEqual(subprocess.run(['icacls',str(file),'/remove:d',token],capture_output=True).returncode,0)
        self.assertFalse(self.seen)
        self.assertEqual(file.read_bytes(),b'alpha\nneedle\nomega')

    def test_parallel_ordinary_and_agent_requests_do_not_share_executor(self):
        ws,cid,s,cap,r,w,b,root,wid=self.application();body=self.body()
        entered,release=threading.Event(),threading.Event()
        def block(_): entered.set();self.assertTrue(release.wait(8))
        self.hook=block
        with ThreadPoolExecutor(1) as pool:
            pending=pool.submit(self.http,s,'POST',b+'/turns',body,w)
            self.assertTrue(entered.wait(5))
            ordinary=self.body();ordinary.pop('agent_mode')
            self.assertEqual(self.http(s,'POST',b+'/turns',ordinary,w)[0],409)
            self.assertEqual(self.http(s,'POST',b+'/turns',self.body(),w)[0],409)
            self.hook=None;release.set();self.assertEqual(pending.result()[1]['state'],'SUCCEEDED')
        self.assertEqual(self.fixture.token_calls,0)

    def test_grant_revoked_inside_backend_hides_tool_result(self):
        ws,cid,s,cap,r,w,b,root,wid=self.application()
        self.calls=[('read_file',{'path':'docs/sample.txt'})]
        original=self.legacy._agent_read_file
        def revoke(*args,**kwargs):
            answer=original(*args,**kwargs);self.binding.revoke(root,wid,cid);return answer
        with patch.object(self.legacy,'_agent_read_file',revoke):
            result=self.http(s,'POST',b+'/turns',self.body(),w)[1]
        self.assertNotEqual(result['state'],'SUCCEEDED')
        self.assertEqual(result['tools'][0]['status'],'REFUSED')
        self.assertIsNone(result['tools'][0]['result'])
