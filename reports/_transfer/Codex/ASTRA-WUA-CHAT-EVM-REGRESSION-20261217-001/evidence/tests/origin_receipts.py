"""Invoke the unchanged test and independently record both ends. Never log headers, bodies or access tokens."""
import os, unittest
from pathlib import Path
from unittest.mock import patch
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler
from test_web_alarm_external_api import ExternalApiTests
assert __debug__ and Path.cwd().parent == Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve().parent
send = BaseHTTPRequestHandler.send_response
receive = HTTPConnection.getresponse
expected = [200,403,403,403,403,200,200]
failed = []
for number in range(1,11):
    case=ExternalApiTests("test_http_requires_origin_and_write_token")
    states=[]
    client=[]
    def record(handler,code,*args,**kwargs):
        states.append(int(code))
        return send(handler,code,*args,**kwargs)
    def answer(connection,*args,**kwargs):
        assert connection.host == "127.0.0.1"
        try:
            response=receive(connection,*args,**kwargs)
        except OSError as exc:
            client.append(getattr(exc,'winerror',type(exc).__name__))
            raise
        client.append(response.status)
        return response
    with patch.object(BaseHTTPRequestHandler,"send_response",record),patch.object(HTTPConnection,"getresponse",answer):
        result=case.run()
    ok=result.wasSuccessful() and not result.skipped and states==client==expected
    print("PAIR",number,"server",states,"client",client,"PASS" if ok else "FAIL",flush=True)
    if not ok:
        failed.append(number)
        for obj,tb in result.errors+result.failures:
            print("error",tb.splitlines()[-1].partition(":")[0])
assert not failed, failed
