# Временные проверки WEB_50

Использованы в изолированной копии исходников. Вызывать только именованные методы из [журнала](checks.json) через штатный OFFLINE runner. Полный запуск производного класса также запустит унаследованные проверки.

## review_h76.py

~~~python
"""Independent, temporary OFFLINE checks. No credentials, network or user storage."""
from types import SimpleNamespace as NS
from unittest.mock import patch
import unittest
import httpx
import test_web_alarm_gigachat_transport as g
from web_alarm.turn_service import TurnService
from web_alarm.ultra_chat import UltraChatError, OrdinaryCoreChatService
from ultra_budget_ledger import BudgetLedger
import ultra_budget_policy as policy
import ordinary_chat_service as chat

class CommitBoundary(g.HTTPTransportTests):
    def test_synthetic_reply_received_before_binding_change(self):
        ws,cid,root,wid,ledger=self.project()
        body=self.body('changing after one synthetic reply')
        sent=[]
        real=httpx.MockTransport.handle_async_request
        async def late(mock,request):
            result=await real(mock,request)
            sent.append(ledger.recover().attempts[0])
            self.service._owners[(wid,cid)][1]._offline_adapter._transport=object()
            return result
        with patch.object(httpx.MockTransport,'handle_async_request',late):
            with self.assertRaises(UltraChatError) as e:
                self.service.submit_turn(ws,cid,body)
        self.assertEqual((e.exception.status,e.exception.code),(409,'ordinary_binding_changed'))
        self.assertEqual(len(sent),1)
        self.assertEqual(sent[0].state,policy.SENT)
        self.assertGreater(sent[0].liability_tokens,0)
        restored=OrdinaryCoreChatService(self.registry,self.root,http_fixture=self.fixture)
        for _ in range(2):
            self.assertEqual(restored.submit_turn(ws,cid,body)['state'],'UNKNOWN')
        self.assertEqual(ledger.recover().attempts,tuple(sent))
        self.assertEqual([r['role'] for r in g.core.load_chat_messages(root,cid)],['user'])
        self.assertEqual((self.fixture.token_calls,len(self.fixture.requests)),(1,1))

    def test_unrelated_refusal_keeps_identity(self):
        ws,cid,root,wid,ledger=self.project()
        refusal=chat.PreSendDenied('fixture_transport_changed')
        def deny(*a):raise refusal
        instance=NS(_offline_adapter=NS(wire=lambda p:b''),_ordinary_envelope=deny)
        with patch.object(BudgetLedger,'reservation',return_value=(NS(record=NS(state=policy.SENT)),{})),patch.object(BudgetLedger,'terminal') as settle:
            with self.assertRaises(chat.PreSendDenied) as caught:
                TurnService._ordinary_terminal(instance,root,wid,{'attempt_id':'fixture'},None,None)
            self.assertIs(caught.exception,refusal)
            settle.assert_not_called()

    def test_reserved_is_not_sent(self):
        ws,cid,root,wid,ledger=self.project()
        with patch.object(BudgetLedger,'reservation',return_value=(NS(record=NS(state=policy.RESERVED)),{})),patch.object(BudgetLedger,'terminal') as settle:
            with self.assertRaisesRegex(ValueError,'no committed SENT'):
                TurnService._ordinary_terminal(NS(),root,wid,{'attempt_id':'fixture'},None,None)
            settle.assert_not_called()
    def test_not_started_skips_terminal(self):
        with patch.object(BudgetLedger,'reservation') as lookup,patch.object(BudgetLedger,'terminal') as settle:
            TurnService._ordinary_terminal(NS(),None,None,None,None,NS(execution=chat.Execution.NOT_STARTED))
            lookup.assert_not_called()
            settle.assert_not_called()
~~~

## check_http.py

~~~python
import json,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
import test_web_alarm_gigachat_transport as g

class BrowserBoundary(unittest.TestCase):
    def test_policy_change_on_loopback(self):
        h=g.old_bridge_tests.CoreBridgeHttpTests()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            api=g.WebAlarmApi(root/'registry')
            fixture=g.transport.OfflineHTTPFixture(body=json.dumps(g.reply(g.USAGE)).encode())
            s=g.OrdinaryCoreChatService(api.registry,root,http_fixture=fixture)
            server=g.create_server(api,port=0,offline_chat=s)
            th=threading.Thread(target=server.serve_forever)
            th.start()
            try:
                cap,read,write=h.tokens(server)
                self.assertFalse(cap['real_available'])
                _,ws=h.http(server,'POST','/ultra/chat/workspaces',{'title':'api fixture'},write)
                target=ws['wa_workspace_id']
                base='/ultra/chat/workspaces/'+target+'/chats'
                cid='chat_'+uuid4().hex
                self.assertEqual(h.http(server,'POST',base,{'chat_id':cid,'initialize_workspace':True},write)[0],201)
                path=base+'/'+cid+'/turns'
                body=g.s5.Fixture.body('check HTTP error')
                token=g.transport.OfflineHTTPFixture.token
                changed=g.bridge.offline_policy()
                changed['revision_label']='after admission'
                change=patch.object(g.bridge,'offline_policy',return_value=changed)
                async def flip(f):
                    x=await token(f)
                    change.start()
                    return x
                try:
                    with patch.object(g.transport.OfflineHTTPFixture,'token',flip):
                        code,result=h.http(server,'POST',path,body,write)
                finally:
                    change.stop()
                self.assertEqual(code,409)
                self.assertEqual(result['error']['code'],'ordinary_binding_changed')
                self.assertNotIn('Traceback',str(result))
                for _ in range(2):
                    state=h.http(server,'POST',path,body,write)[1]['state']
                    self.assertEqual(state,'UNKNOWN')
                self.assertEqual((fixture.token_calls,fixture.requests),(1,[]))
                self.assertEqual([m['role'] for m in h.http(server,'GET',base+'/'+cid+'/messages',headers=read)[1]['messages']],['user'])
            finally:
                server.shutdown()
                server.server_close()
                th.join()
~~~

## link_diagnostic.py

~~~python
"""Observe refusal classification on Linux, without changing the expected result of the original test."""
import errno,os
from unittest.mock import patch
import test_ultra_chat_storage as suite
class InspectLink(suite.ReplaceHardeningTests):
    def test_link_boundary(self):
        root,_,_,outside=self.fixture()
        context=root/'.ultra'/'project_context.md'
        context.unlink()
        os.symlink(outside/'keep.txt',context)
        before=suite.tree(outside)
        history=suite.tree(root/'.ultra'/'project_context_history')
        events=[]
        real_open=suite.cs._open_file_no_follow
        def trace(path):
            try: return real_open(path)
            except OSError as e:
                if path==context: events.append(e.errno)
                raise
        with patch.object(suite.cs,'_open_file_no_follow',trace):
            with self.assertRaises(suite.cs.StorageWriteError) as caught:
                suite.cs.save_project_context(root,'fixture')
        self.assertEqual(before,suite.tree(outside))
        self.assertEqual(history,suite.tree(root/'.ultra'/'project_context_history'))
        self.assertTrue(context.is_symlink())
        self.assertEqual(events,[errno.ELOOP])
        print('ELOOP',caught.exception.code,'outside, history and symlink preserved')
~~~
