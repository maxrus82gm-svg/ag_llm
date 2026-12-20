"""Additional independent account and model controls for the same 300,000-letter request."""
import json, hashlib, httpx
from uuid import uuid4
from dataclasses import replace
from model_registry import get_model_spec
from test_web_alarm_chat_context_limits import (StandardWindow, cc, protocol, ProviderSession,
    OrdinaryApplicationChatService, OrdinaryProviderFactory, UltraChatError, BudgetLedger)

assert __debug__
for mid,estimate in [('gigachat_2',128000),('gigachat_3_lightning',32768)]:
    account=uuid4().hex
    for limit in (None,32768,200000):
        fixture=StandardWindow()
        fixture.setUp()
        try:
            c=fixture.c
            entry=next(x for x in c.approval.contracts if x.model_id==mid)
            contract=replace(entry,context_tokens=estimate,output_tokens=128,use_catalog_window=True)
            profile=replace(c.approval,grant_id=uuid4().hex,account_id=account,contracts=(contract,),
                max_oauth=None,max_inference=None,max_catalog=1,max_liability_tokens=None,
                max_request_bytes=cc.transport_bytes(),user_turn_mode=True)
            item={'id':get_model_spec(mid).provider_model_id}
            if limit is not None:item['context_tokens']=limit
            async def handle(request):
                if str(request.url)==protocol.MODELS_URL:return httpx.Response(200,json={'data':[item]})
                return await c.handle(request)
            c.session=ProviderSession.offline(c.workspace,c.wid,profile,httpx.MockTransport(handle))
            fixture.addCleanup(c.session.close)
            c.app=OrdinaryApplicationChatService(c.registry,OrdinaryProviderFactory.for_session(c.registry,c.session))
            c.discover()
            c.app.chat_model(c.ws,c.cid,{'model_ref':mid})
            c.app.chat_preferences(c.ws,c.cid,{**cc.DEFAULTS,'context_tokens':200000,'answer_tokens':128})
            text='т'*300000
            caps=c.app.chat_preferences(c.ws,c.cid,measure={'text':text})['limits']
            p=caps['projection']
            assert caps['confirmed_window']==limit and caps['profile_estimate']==estimate
            assert p['input']+p['reserve']==150135
            body=c.body(text,mid)
            if limit==32768:
                with fixture.assertRaises(UltraChatError) as err:
                    c.app.submit_turn(c.ws,c.cid,body)
                assert (err.exception.status,err.exception.code)==(400,'limit_window') and body['text']==text
                assert not c.posts() and not BudgetLedger(c.workspace,c.wid).recover().attempts
                print(mid,estimate,limit,'REFUSED BEFORE CALL, 0 attempts',flush=True)
            else:
                result=c.app.submit_turn(c.ws,c.cid,body)
                assert result['state']=='SUCCEEDED',result.get('diagnostic_code')
                assert len(c.posts())==len(BudgetLedger(c.workspace,c.wid).recover().attempts)==1
                raw=c.posts()[0][2]
                assert p['wire_bytes']==len(raw) and json.loads(raw)['messages']==[{'role':'user','content':text}]
                assert c.app.messages(c.ws,c.cid,None,50)['messages'][0]['text']==text
                print(mid,estimate,limit,'SUCCESS',len(raw),hashlib.sha256(raw).hexdigest(),flush=True)
        finally:
            fixture.doCleanups()
