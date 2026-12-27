"""Two installed Windows Clients. Close K1's HTTP view before the first answer."""
import json
import socket
import sqlite3
import time
import urllib.request
from unittest.mock import patch

import deferred_checks as t


class StreamingEngine(t.Engine):
    def __init__(self,name):
        super().__init__(name)
        def stream(handler):
            body=json.loads(handler.rfile.read(int(handler.headers['Content-Length'])))
            t.must(body['stream'] is True,'expected SSE generation')
            self.count+=1
            self.busy+=1
            self.enter.set()
            try:
                if not self.reply.wait(90):return handler.send_error(503)
                handler.send_response(200)
                handler.send_header('Content-Type','text/event-stream')
                handler.end_headers()
                for fragment in ['Проверка ',self.name,' — ','ответ',' сохранён']:
                    raw=json.dumps({'choices':[{'delta':{'content':fragment}}]},ensure_ascii=False)
                    handler.wfile.write(('data: '+raw+'\n\n').encode())
                    handler.wfile.flush()
                    time.sleep(.15)
                handler.wfile.write(b'data: [DONE]\n\n')
            except (ConnectionError,OSError):
                return
            finally:self.busy-=1
        self.server.RequestHandlerClass.do_POST=stream


class StreamView(t.Client):
    def post(self,path,body):
        if path!='/api/chat/send':return super().post(path,body)
        req=urllib.request.Request(self.url+'/api/chat/stream',data=json.dumps(body).encode(),
            headers={'Origin':self.url,'Content-Type':'application/json','X-Ultra-CSRF':self.csrf})
        with t.OPENER.open(req,timeout=90) as response:
            first=json.loads(response.readline())
            t.must(first['type']=='meta','expected stream headers')
            if self.name=='K2':
                rest=[json.loads(line) for line in response]
                t.must(rest[-1]['type']=='done' and rest[-1].get('maintenance_ack')=='delivered','no durable ACK')
                return 200,{'reply':''.join(x['text'] for x in rest if x['type']=='delta')}
            # Only close our own consumer socket. The Client service stays alive.
            response.fp.raw._sock.shutdown(socket.SHUT_RDWR)
        print('K1 HTTP stream disconnected after metadata',flush=True)
        dbpath=self.profile/'chat_history.sqlite3'
        def committed():
            with sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro',uri=True) as db:
                row=db.execute('SELECT state FROM chat_requests WHERE request_id=?',(body['request_id'],)).fetchone()
                if row and row[0] in ('failed','cancelled'):raise AssertionError('K1 '+row[0])
                if row==('complete',):
                    return db.execute("SELECT content FROM messages WHERE role='assistant'").fetchone()
            return None
        return 200,{'reply':t.wait(committed,45)[0]}


def check():
    t.matrix(('Manager','Client'))
    with patch.object(t,'Engine',StreamingEngine),patch.object(t,'Client',StreamView):
        return t.real_case(check_duplicate=True)


if __name__=='__main__':
    t.must(not (t.REPORT/'deferred-results.json').exists(),'fresh W61D_TEST_REPORT_DIR required')
    t.case('closing K1 stream preserves both transactions','MIXED',check)
    raise SystemExit(int(t.ROWS[0]['status']!='PASS'))
