"""Additional explicit boundary measurements in prepared and stream JSON (both byte lengths)."""
import hashlib, json
from web_alarm.standard_live import standard_approval
from web_alarm.ordinary_chat_bridge import provider_limits
from ordinary_chat_service import prepare_request

assert __debug__
approval=standard_approval()
def pack(value):
    return json.dumps(value,ensure_ascii=False,separators=(',',':')).encode('utf-8')
for mid in ('gigachat_2_pro','gigachat_2_max'):
    contract=next(x for x in approval.contracts if x.model_id==mid)
    limits=provider_limits(approval,contract,10000,30)
    for count in (31,32,33,103):
        hist=([dict(role='system',content='система')] if count%2==0 else [])+[dict(role='user',content='a'),dict(role='assistant',content='b')]*((count-1)//2)
        assert len(hist)+1==count
        q='короткий 🌱'
        def prepared():
            return prepare_request(model_id=mid,context=hist,user_text=q,context_ref='test',limits=limits).payload
        body=prepared()
        assert body['messages']==hist+[dict(role='user',content=q)]
        print(mid,'verified messages',len(body['messages']))
    for stream in (False,True):
        for target in (4817,4841):
            hist=[dict(role='user',content='a'),dict(role='assistant',content='b')]*3
            def size():
                data=prepared()
                return pack({**data,'stream':True} if stream else data)
            hist[-1]=dict(role='assistant',content='b'+'x'*(target-len(size())))
            actual=size()
            assert len(actual)==target and json.loads(actual)['messages']==hist+[dict(role='user',content=q)]
            print(mid,'stream' if stream else 'payload',len(actual),hashlib.sha256(actual).hexdigest())
