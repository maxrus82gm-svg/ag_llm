"""Replay only normalized, redacted event data. Framing and [DONE] are synthetic."""
import asyncio,json
from pathlib import Path
from web_alarm import cloudru_transport as c

async def main():
    events=json.loads(Path(__file__).with_name("sample.json").read_text())
    async def frames():
        for event in events:
            yield b"data: "+json.dumps(event).encode()+b"\r\n\r\n"
        yield b"data: [DONE]\r\n\r\n"
    try:
        result=await c.stream_response(c.FakeReply(200,"text/event-stream",frames()),1048576,lambda:False,"OFFLINE-KEY")
    except c.InvalidStream as exc:
        print(exc.diagnostic)
        raise SystemExit(1)
    assert result["model"]==c.WIRE_MODEL and result["choices"][0]["message"]["content"]=="X"
    assert result["usage"]==dict(prompt_tokens=12,completion_tokens=83,total_tokens=95)
    print("PASS normalized events",len(events),result["model"],result["usage"])
asyncio.run(main())
