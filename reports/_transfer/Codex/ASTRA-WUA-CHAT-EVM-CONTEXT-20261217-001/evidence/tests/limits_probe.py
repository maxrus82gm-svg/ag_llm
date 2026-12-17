"""Synthetic reproduction on each pinned tree, never constructs an HTTP client."""
import json
from web_alarm.standard_live import standard_approval
from web_alarm.ordinary_chat_bridge import provider_limits
from ordinary_chat_service import prepare_request, LimitExceeded
from web_alarm.ultra_chat import _context_read_limits
a=standard_approval()
for model in ['gigachat_2_pro','gigachat_2_max']:
 c=next(x for x in a.contracts if x.model_id==model)
 limits=provider_limits(a,c,10000,30)
 def prepare(pairs,question):
  return prepare_request(model_id=model,context=pairs,user_text=question,context_ref='test',limits=limits)
 def check(pairs,question,name):
  try:
   value=prepare(pairs,question)
   print(model,name,"OK",len(json.dumps({**value.payload,'stream':True},ensure_ascii=False,separators=(',',':')).encode()))
  except LimitExceeded as e:print(model,name,'refused',e.kind,e.used,e.maximum)
 pair=[dict(role='user',content='a'),dict(role='assistant',content='b')]
 check([pair[0],dict(role='assistant',content='X'*3803)],'я'*6,'Qwen-3803/12')
 for target,n in ([(4817,14),(4841,38)] if model.endswith('pro') else [(4815,12),(4914,12)]):
  q='x'*n
  prev=pair*3
  base=len(json.dumps(prepare(prev,q).payload,ensure_ascii=False,separators=(',',':')).encode())
  prev=[dict(m,content='b'*(1+((target-base)//6 + (i<(target-base)%6)))) for i,m in enumerate(prev)]
  check(prev,q,'JSON-'+str(target))
 for n in (2047,2048,2049,4095,4096,4097,8191,8192,8193,200000,204800,1000001):check([],'x'*n,'input-'+str(n))
 for n in (15,16,51,1000):check(pair*n,'v','messages-'+str(2*n+1))
print('storage',vars(_context_read_limits()))
