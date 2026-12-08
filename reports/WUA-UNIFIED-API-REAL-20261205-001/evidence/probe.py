"""Explicit owner-only single synthetic generation, no retry or storage of response text."""
import asyncio, json, re, sys
from web_alarm.server import WebAlarmApi
from web_alarm.workspace_registry import default_storage_root
from web_alarm import cloudru_transport as c

async def main():
    cards = WebAlarmApi(default_storage_root(), tk_state_path=None).model_cards
    t = c.CloudRuTransport(None, cards.external_fixture_key, cards.external_pin())
    key = t.key()
    assert await t.catalog(25)
    body = json.dumps(dict(model=c.WIRE_MODEL, messages=[dict(role="user",content="Reply only OK.")],
                           stream=True, stream_options=dict(include_usage=True),max_tokens=128)).encode()
    async with t.exchange("POST","/chat/completions",key=key,body=body,accept="text/event-stream") as reply:
        print(reply.status,reply.media_type, c.WIRE_MODEL)
        raw=b"".join([x async for x in c.chunks(reply,1048576,lambda:False)])
        if reply.status != 200:
            # Only coarse classifications, no provider body, headers or IDs.
            msg=raw.lower()
            print("provider indicators", [k for k in ("quota","balance","limit","rate","overload","capacity","billing","tokens","insufficient","resource","retry") if k.encode() in msg])
            raise SystemExit(2)
        events=[json.loads(line[5:]) for line in raw.splitlines() if line.startswith(b'data:') and line[5:].strip()!=b'[DONE]']
        ids={x.get('model') for x in events}
        print('models', [s if isinstance(s,str) and re.fullmatch(r'[\w./:@+-]{1,160}',s) and key not in s else 'missing/other' for s in ids])
        print('events',len(events),'keys',sorted(set().union(*(x.keys() for x in events))))
        print('shape',set((tuple((v.get('delta') or {}).keys()),v.get('index'),v.get('finish_reason')) for x in events for v in x.get('choices',[])))
        print('usage events',sum(x.get('usage') is not None for x in events))
        safe=[]
        for x in events:
            y={k:x[k] for k in ("model","choices","usage") if k in x}
            for v in y.get("choices",[]):
                for k,val in (v.get("delta") or {}).items():
                    if val and k!="role": v["delta"][k]="X"
                for k in list(v):
                    if k not in ("delta","index","finish_reason"): del v[k]
            safe.append(y)
        sample=json.dumps(safe)
        if key not in sample:
            from pathlib import Path
            Path(__file__).with_name("sample.json").write_text(sample)
        async def replay():
            yield raw
        try:
            result=await c.stream_response(c.FakeReply(200,reply.media_type,replay()),1048576,lambda:False,key)
            print('validated',result['model'],result['usage'],result['choices'][0]['message']['content'].strip()=='OK')
        except Exception as exc:
            print(type(exc).__name__,getattr(exc,'diagnostic',None))
            raise SystemExit(1)
if __name__=='__main__' and sys.argv[1:]==['--owner-single-generation']:
    asyncio.run(main())
