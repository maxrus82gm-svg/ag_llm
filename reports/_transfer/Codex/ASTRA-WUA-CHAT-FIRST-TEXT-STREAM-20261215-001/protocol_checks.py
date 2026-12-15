"""Independent OFFLINE protocol boundary checks, no HTTP client, credentials or filesystem data."""
import asyncio
import json
import os
from pathlib import Path
from web_alarm.cloudru_transport import FakeReply, InvalidStream, TruncatedStream, stream_response, WIRE_MODEL
from gigachat_runtime import response_model_allowed, ModelContract

assert __debug__ and Path.cwd().resolve().is_relative_to(Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve().parent)
all_tests=[]
def event(raw):
    return ('data: '+json.dumps(raw,ensure_ascii=False)+'\n\n').encode()
def part(model,content,finish=None):
    item=dict(choices=[dict(index=0,delta=dict(content=content),finish_reason=finish)])
    if model is not None:
        item['model']=model
    return event(item)
done=b'data: [DONE]\n\n'
async def try_case(title, packets, *, model='GigaChat-3-Ultra', direct=True, expected='hello', error=None, observed=None):
    async def data():
        for packet in packets:
            yield packet
    c=ModelContract('gigachat_ultra',32768,4096,(model,model+':1.0'),'offline')
    accept=(lambda name:response_model_allowed(c,name)) if direct else None
    pieces=[]
    try:
        answer=await stream_response(FakeReply(200,'text/event-stream',data()),524288,lambda:False,
              'SYNTHETIC-ECHO',expected=model,direct_model=accept,progress=pieces.append)
        assert not error and answer['choices'][0]['message']['content']==expected
    except (InvalidStream,TruncatedStream) as exc:
        assert type(exc) is error,(title,type(exc))
    if observed is not None:
        assert ''.join(pieces)==observed
    all_tests.append(title)

async def main():
    m='GigaChat-3-Ultra'
    await try_case('direct documented DONE without finish',[part(m,'hello'),done],observed='hello')
    await try_case('same direct check does not relax Cloud stop',[part(WIRE_MODEL,'hello'),done],
                   model=WIRE_MODEL,direct=False,error=TruncatedStream)
    await try_case('reject model change before publishing changed content',
                   [part(m,'first'),part(m+':1.0','changed','stop'),done],error=InvalidStream,observed='first')
    await try_case('no release when model never appears',[part(None,'hello','stop'),done],error=TruncatedStream,observed='')
    await try_case('codepoint split inside SSE intact',[bytes((x,)) for x in part(m,'🪶','eos')+done],
                   expected='🪶',observed='🪶')
    await try_case('data after DONE not final',[part(m,'hello','stop'),done,part(m,'more')],error=InvalidStream)
    await try_case('credential suffix deferred across blocks',[part(m,'helloSYN'),part(m,'THETIC-ECHO')],
                   error=InvalidStream,observed='hello')
    await try_case('empty heartbeat then missing termination',[b': hi\n\n',part(m,'hello','stop')],error=TruncatedStream)
    await try_case('named failure event',[event(dict(error='synthetic'))],error=InvalidStream,observed='')
    await try_case('duplicate fields',[b'data: {"model":"x","model":"y","choices":[]}\n\n'],error=InvalidStream,observed='')
    await try_case('only final may expose a legitimate incomplete prefix',[part(m,'helloSYN','stop'),done],
                   expected='helloSYN',observed='hello')
    print('PASS',len(all_tests),json.dumps(all_tests))
asyncio.run(main())
