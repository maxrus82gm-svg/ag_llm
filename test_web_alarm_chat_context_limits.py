"""STANDARD with an isolated account, explicit MockTransport and synthetic token windows."""
import hashlib
import json
import unittest
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
from uuid import uuid4

import context_storage as core
from gigachat_runtime import ProviderSession
import test_web_alarm_gigachat_multimodel as protocol
from web_alarm import chat_context_limits as cc
from web_alarm.ordinary_chat_bridge import ORDINARY_LIMITS
from web_alarm.ordinary_provider import OrdinaryApplicationChatService, OrdinaryProviderFactory
from web_alarm.ultra_chat import UltraChatError
from ultra_budget_ledger import BudgetLedger


class Projection(unittest.TestCase):
    def test_pairs_and_sizes(self):
        pair = [{'role':'user','content':'я'}, {'role':'assistant','content':'記'}]
        for n in (31,32,33,102,2000):
            context = [{'role':'system','content':'🌱'}]+pair*1000
            selected, stats=cc.select(context,'q',{**cc.DEFAULTS,'history_messages':n})
            self.assertEqual(selected,context[:1]+context[-(n//2*2):])
            self.assertEqual(stats['included'],n//2*2)
            self.assertEqual(stats['excluded_by_count'],2000-n//2*2)
        text='я"\\\n🙂'*40000
        ctx=[pair[0],{**pair[1],'content':text}]
        self.assertEqual(cc.select(ctx,'a',cc.DEFAULTS)[0],ctx)
        self.assertNotEqual(cc.estimate(text),len(text.encode()))
        self.assertIsNone(cc.select(ctx,'a',cc.DEFAULTS)[1]['window'])
        with self.assertRaises(ValueError):
            cc.select(pair[:1],'a',cc.DEFAULTS)
        self.assertEqual(ORDINARY_LIMITS.max_message_bytes,2048)

    def test_settings_and_recent(self):
        pair=[{'role':'user','content':'abc'},{'role':'assistant','content':'d'}]
        settings={**cc.DEFAULTS,'context_tokens':100,'answer_tokens':20,'context_policy':'recent'}
        for key,bad in [('context_tokens',True),('history_messages',-1),('answer_tokens',0),
                        ('thinking','bad'),('context_policy',False),('unknown_key',1),('show_statistics',1)]:
            self.assertFalse(cc.valid_settings({**settings,key:bad}))
        selected, info=cc.select(pair*2,'q',settings,window=40,counter=len)
        self.assertEqual(selected,pair)
        self.assertEqual(info['remaining'],0)
        self.assertEqual(info['excluded_by_window'],2)
        self.assertEqual(cc.select(pair,'q',{**settings,'history_messages':0})[0],[])
        self.assertIn('issue',cc.select(pair*2,'q',{**settings,'context_policy':'all'},window=40,counter=len)[1])
        self.assertIn('issue',cc.select([],'q'*14,settings,window=40,counter=len)[1])

    def test_boundaries_not_utf8(self):
        for size in (128000,200000,1000000,1500000):
            for delta in (-1,0,1):
                for char in ('a','ю','🙂'):
                    req=char*(size+delta-7-128)
                    m,v=cc.select([],req,dict(cc.DEFAULTS,answer_tokens=128),window=size,counter=len)
                    self.assertEqual(v['input']+v['reserve'],size+delta)
                    self.assertEqual('issue' in v,delta>0)
                    self.assertFalse(v['estimate'])
                    self.assertEqual(m,[])


class StandardWindow(unittest.TestCase):
    def setUp(self):
        c=self.c=protocol.ProtocolTests()
        c.setUp()
        self.addCleanup(c.doCleanups)
        c.session.close()
        (Path(c.workspace)/core.ULTRA_DIRNAME/core.PROJECT_CONTEXT_NAME).write_text('',encoding='utf8')

    def connect(self,size):
        c=self.c
        contract=replace(c.approval.contracts[0],context_tokens=size, output_tokens=128)
        self.model=contract.model_id
        a=replace(c.approval,grant_id=uuid4().hex,contracts=(contract,),max_oauth=None,
                  max_inference=None,max_catalog=1,max_liability_tokens=None,
                  max_request_bytes=cc.transport_bytes(),user_turn_mode=True)
        c.session=ProviderSession.offline(c.workspace,c.wid,a,c.transport)
        self.addCleanup(c.session.close)
        c.app=OrdinaryApplicationChatService(c.registry, OrdinaryProviderFactory.for_session(c.registry,c.session))
        c.discover()
        c.app.chat_model(c.ws,c.cid,{'model_ref':self.model})

    def connect_catalog(self, window):
        import httpx
        from model_registry import get_model_spec
        c = self.c
        spec = next(x for x in c.approval.contracts if x.model_id == 'gigachat_2_pro')
        contract = replace(spec, context_tokens=128000, output_tokens=128, use_catalog_window=True)
        self.model = contract.model_id
        profile = replace(c.approval, grant_id=uuid4().hex, contracts=(contract,), max_oauth=None,
                          max_inference=None, max_catalog=1, max_liability_tokens=None,
                          max_request_bytes=cc.transport_bytes(), user_turn_mode=True)
        item = {'id': get_model_spec(self.model).provider_model_id}
        if window is not None:
            item['context_tokens'] = window

        async def handler(request):
            if str(request.url) == protocol.MODELS_URL:
                return httpx.Response(200, json={'data': [item]})
            return await c.handle(request)

        c.session = ProviderSession.offline(c.workspace, c.wid, profile, httpx.MockTransport(handler))
        self.addCleanup(c.session.close)
        c.app = OrdinaryApplicationChatService(c.registry, OrdinaryProviderFactory.for_session(c.registry, c.session))
        c.discover()
        c.app.chat_model(c.ws, c.cid, {'model_ref': self.model})
        c.app.chat_preferences(c.ws, c.cid, {**cc.DEFAULTS, 'answer_tokens': 128, 'context_tokens': 200000})

    def catalog_case(self, window):
        self.connect_catalog(window)
        c = self.c
        question = 'т' * 300000
        limits = c.app.chat_preferences(c.ws, c.cid, measure={'text': question})['limits']
        projection = limits['projection']
        self.assertEqual(projection['input'] + projection['reserve'], 150135)
        self.assertEqual(limits['confirmed_window'], window)
        body = c.body(question, self.model)
        if window is not None and window < 150135:
            with self.assertRaises(UltraChatError) as err:
                c.app.submit_turn(c.ws, c.cid, body)
            self.assertEqual((err.exception.status,err.exception.code),(400,'limit_window'))
            self.assertEqual(body['text'],question)
            self.assertEqual(c.posts(),[])
            self.assertEqual(BudgetLedger(c.workspace,c.wid).recover().attempts,())
            return
        result = c.app.submit_turn(c.ws, c.cid, body)
        self.assertEqual(result['state'],'SUCCEEDED')
        self.assertEqual((projection['window'],projection['model_window']),(200000,window))
        self.assertEqual(len(c.posts()),1)
        raw = c.posts()[0][2]
        self.assertEqual(projection['wire_bytes'],len(raw))
        self.assertEqual(json.loads(raw)['messages'],[{'role':'user','content':question}])
        self.assertEqual(c.app.messages(c.ws,c.cid,None,50)['messages'][0]['text'],question)

    def test_web56_unknown_window(self):
        self.catalog_case(None)

    def test_web56_smaller_confirmed_window(self):
        self.catalog_case(128000)

    def test_web56_matching_window(self):
        self.catalog_case(200000)

    def test_web56_nineteen_pairs_and_restart(self):
        self.connect_catalog(1000000)
        c = self.c
        c.app.chat_preferences(c.ws,c.cid,{**cc.DEFAULTS,'context_tokens':1000000,'answer_tokens':4096})
        history = []
        ids = []
        for i, size in enumerate([2049,4097,8193,200000,204801]+[18]*13+[12]):
            question = 'я'*(size//2)+'x'*(size%2)
            c.answer_text = 'a'*3803 if i == 17 else 'answer '+str(i)
            turn = c.app.submit_turn(c.ws,c.cid,c.body(question,self.model))
            self.assertEqual(turn['state'],'SUCCEEDED')
            raw = c.posts()[-1][2]
            history.append(dict(role='user',content=question))
            self.assertEqual(json.loads(raw)['messages'],history)
            self.assertEqual(len(json.loads(raw)['messages']),2*i+1)
            history.append(dict(role='assistant',content=c.answer_text))
            ids.extend([turn['user_message_id'],turn['assistant_message_id']])
            print('PAIR',i+1,size,len(raw),hashlib.sha256(raw).hexdigest(),flush=True)
        app = OrdinaryApplicationChatService(c.registry,OrdinaryProviderFactory.for_session(c.registry,c.session))
        rows = app.messages(c.ws,c.cid,None,50)['messages']
        self.assertEqual([x['message_id'] for x in rows],ids)
        self.assertEqual([dict(role=x['role'],content=x['text']) for x in rows],history)
        self.assertEqual((len(set(ids)),len(c.posts()),len(BudgetLedger(c.workspace,c.wid).recover().attempts)),(38,19,19))


    def run_window(self,n,delta):
        self.connect(n)
        c=self.c
        settings={**cc.DEFAULTS, 'answer_tokens':128,'history_messages':None,
                  'context_tokens':n*2,'show_statistics':False,'context_policy':'all'}
        c.app.chat_preferences(c.ws,c.cid,settings)
        content=('код🌱"\n'*((n//6)+1))[:n-128-7+delta]
        with patch.object(cc,'estimate',len):
            p=c.app.chat_preferences(c.ws,c.cid,measure={'text':content})['limits']['projection']
            self.assertEqual(p['remaining'],-delta)
            self.assertEqual(p['window'],n)
            if delta>0:
                with self.assertRaises(UltraChatError) as err:
                    c.send(self.model,content)
                self.assertEqual(err.exception.code,'limit_window')
                self.assertFalse(c.posts())
                self.assertFalse(core.load_chat_messages(c.workspace,c.cid))
                return
            body=c.body(content,self.model)
            t=c.app.submit_turn(c.ws,c.cid,body)
            self.assertEqual(t['state'],'SUCCEEDED',str(t.get('diagnostic_code')))
            self.assertEqual(len(c.posts()),1)
            raw=c.posts()[0][2]
            self.assertEqual(p['wire_bytes'],len(raw))
            self.assertEqual(json.loads(raw)['messages'],[{'role':'user','content':content}])
            self.assertEqual(t,c.app.submit_turn(c.ws,c.cid,body))
            self.assertEqual(len(c.posts()),1)
            # Reopen through a fresh service, preserving all RAW and server facts.
            c.app=OrdinaryApplicationChatService(c.registry,OrdinaryProviderFactory.for_session(c.registry,c.session))
            self.assertEqual(c.app.chat_preferences(c.ws,c.cid)['settings'],settings)
            first=c.app.messages(c.ws,c.cid,None,50)['messages']
            self.assertEqual([x['text'] for x in first],[content,c.answer_text])
            # Explicitly change the policy. Full history must survive the projection.
            settings.update(context_policy='recent')
            c.app.chat_preferences(c.ws,c.cid,settings)
            t2=c.app.submit_turn(c.ws,c.cid,c.body('далее',self.model))
            self.assertEqual(t2['state'],'SUCCEEDED')
            rows=c.app.messages(c.ws,c.cid,None,50)['messages']
            self.assertEqual([x['text'] for x in rows],[content,c.answer_text,'далее',c.answer_text])
            self.assertEqual([x['message_id'] for x in first],[x['message_id'] for x in rows[:2]])
            self.assertEqual(len({x['message_id'] for x in rows}),4)
            self.assertEqual(json.loads(c.posts()[1][2])['messages'],[{'role':'user','content':'далее'}])
            self.assertEqual(len(BudgetLedger(c.workspace,c.wid).recover().attempts),2)
            print('WINDOW',n,delta,len(raw),hashlib.sha256(raw).hexdigest(),
                  hashlib.sha256(content.encode()).hexdigest(),[x['message_id'] for x in rows])

    def test_catalog_values_are_bound_to_this_profile_only(self):
        import asyncio
        import httpx
        from web_alarm.standard_live import standard_approval
        from model_registry import get_model_spec
        c=self.c
        native=standard_approval()
        spec=native.contracts[0]
        wire=get_model_spec(spec.model_id).provider_model_id
        c.session=ProviderSession.offline(c.workspace,c.wid,
            replace(native,account_id=uuid4().hex),c.transport)
        self.addCleanup(c.session.close)
        async def handler(request):
            if str(request.url)==protocol.MODELS_URL:
                return httpx.Response(200,json={'data':[{'id':wire,'context_tokens':1000000,'max_output_tokens':777},
                      {'id':'unrelated','context_tokens':True}]})
            return await c.handle(request)
        c.session._transport=httpx.MockTransport(handler)
        asyncio.run(c.session.discover_models())
        self.assertEqual(c.session.model_limits(spec),(1000000,777))
        self.assertEqual(c.session.model_limits(replace(spec,use_catalog_window=False)),
                         (spec.context_tokens,spec.output_tokens))
        smaller=native.contracts[-1]
        self.assertEqual(c.session.model_limits(smaller),(None,smaller.output_tokens))
        self.assertEqual(c.session.model_limits(replace(smaller, use_catalog_window=False)),
                         (smaller.context_tokens,smaller.output_tokens))
        self.assertEqual(c.posts(),[])

    def test_qwen_3803_and_large_system(self):
        c=self.c
        self.connect(128000)
        system=('Программа\\\n' * 3100)
        (Path(c.workspace)/core.ULTRA_DIRNAME/core.PROJECT_CONTEXT_NAME).write_bytes(system.encode())
        c.answer_text='x'*3803
        first=c.send(self.model,'one')
        self.assertEqual(first['state'],'SUCCEEDED')
        self.assertEqual(c.send(self.model,'я'*6)['state'],'SUCCEEDED')
        sent=json.loads(c.posts()[-1][2])['messages']
        self.assertEqual([m['content'] for m in sent],[system,'one',c.answer_text,'я'*6])
        self.assertEqual(len(BudgetLedger(c.workspace,c.wid).recover().attempts),2)


for _n in (128000,200000,1000000):
    for _d in (-1,0,1):
        setattr(StandardWindow, f'test_window_{_n}_{_d+1}',lambda self,n=_n,d=_d:self.run_window(n,d))
