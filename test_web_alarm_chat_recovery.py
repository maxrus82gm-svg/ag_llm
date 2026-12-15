"""Synthetic drafts, process death, durable replay and real loopback Stop."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from uuid import uuid4

import context_storage as core
import run_store as runs
import test_web_alarm_ordinary_application as ordinary
from ultra_budget_ledger import BudgetLedger
from web_alarm import chat_recovery_writer as rw
from web_alarm.cloudru_transport import CloudRuFixture, FakeReply, WIRE_MODEL
from web_alarm.turn_service import TurnService, identities


def until(predicate, seconds=6):
    deadline = time.monotonic() + seconds
    while not predicate():
        if time.monotonic() > deadline:
            raise AssertionError("deadline")
        time.sleep(.015)


class Recovery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        wid = core.ensure_workspace_storage(self.root)['workspace_id']
        cid = core.create_chat(self.root)['chat_id']
        ids = identities(wid, cid, uuid4().hex)
        runs.create_run_summary(self.root, wid, cid, ids['task_block_id'], ids['run_id'])
        self.key = rw.identity(self.root, dict(workspace_id=wid, chat_id=cid, binding_sha256='e'*64, **ids))
        self.path = runs.run_storage_dir(self.root, cid, ids['run_id']) / rw._NAME

    def draft(self, **kw):
        draft = rw.Draft(self.key, **kw)
        self.addCleanup(draft.drain)
        return draft

    def test_writer_death_before_flush_restart_and_98_confirmed(self):
        draft = self.draft(interval_ms=450)
        stream = [f"Строка {i} 🌱\n" for i in range(100)]
        for text in stream[:98]:
            draft.publish(text)
        until(lambda: draft.process and self.path.exists())
        draft.process.kill()
        until(lambda: draft.acked == 98)
        self.assertGreater(draft.metrics['restarts'], 0)
        self.assertEqual(rw.recover(self.key), (''.join(stream[:98]), 'ok'))
        draft.process.kill()
        for text in stream[98:]:
            draft.publish(text)
        self.assertTrue(draft.drain())
        saved, state = rw.recover(self.key)
        self.assertEqual(state, "ok")
        self.assertEqual(hashlib.sha256(saved.encode()).digest(), hashlib.sha256(''.join(stream).encode()).digest())
        self.assertEqual(draft.confirmed, len(saved.encode()))

    def test_partial_tail_replay_corruption_and_no_other_binding(self):
        first = rw._frame(1, 'аб'.encode(), rw._seed(self.key))
        second = rw._frame(2, '🌱'.encode(), first[-32:])
        for cut in range(1, len(second)):
            self.assertEqual(rw._scan(first+second[:cut], self.key)[::3], (['аб'], 'tail'))
        for bad in (first, second[:-1]+bytes([second[-1]^1]), rw._frame(3,b'b',first[-32:])):
            self.assertEqual(rw._scan(first+bad, self.key)[::3], (['аб'], 'corrupt'))
        self.path.write_bytes(first+second[:15])
        self.assertEqual(rw.recover((*self.key[:-1],'2'*64)), ('','corrupt'))
        draft = self.draft()
        draft.publish('аб')
        draft.publish('🌱')
        self.assertTrue(draft.drain())
        self.assertEqual(self.path.read_bytes(), first+second)
        self.assertTrue(rw.discard(self.key))
        self.assertFalse(self.path.exists())

    def test_one_owner_disk_full_and_queue_pressure(self):
        first = self.draft(interval_ms=10)
        first.publish('first')
        until(lambda:first.acked == 1)
        second = self.draft()
        second.publish('foreign')
        self.assertFalse(second.drain())
        self.assertEqual(rw.recover(self.key), ('first', 'ok'))
        self.assertTrue(first.drain())
        rw.discard(self.key)
        backlog = rw.Backlog()
        with patch.object(rw.Draft, '_open', side_effect=OSError(28, 'no space')):
            small = self.draft(capacity=4)
            small.publish('🙂')
            with self.assertRaises(BufferError):
                small.publish('.')
            self.assertFalse(small.drain())
        backlog.remember(small)
        self.assertTrue(backlog.unsaved())
        self.assertEqual(backlog.read(self.key), dict(draft_answer='🙂',confirmed_bytes=0,recovery_status='unsaved'))
        self.assertEqual(backlog.read((*self.key[:-1], '1'*64)), {})
        self.assertEqual(small.status()['recovery_status'], 'unsaved')
        self.assertFalse(self.path.exists())

    def test_link_and_hardlink_fail_closed(self):
        other = self.root/'outside'
        other.write_bytes(b'constant')
        os.link(other, self.path)
        draft = self.draft()
        draft.publish('refuse')
        self.assertFalse(draft.drain())
        self.assertFalse(rw.discard(self.key))
        self.assertEqual(other.read_bytes(), b'constant')
        self.assertEqual(rw.recover(self.key), ('', 'unavailable'))


@unittest.skipUnless(os.name=='nt', 'Windows synthetic profile')
class HttpRecovery(unittest.TestCase):
    def setUp(self):
        self.f = ordinary.CloudRuApplicationTests('test_cloudru_stream_standard_turn_reopen_and_ledger')
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()

    def fixture(self):
        f = self.f
        f.factory._cloudru_fixture = self.original
        server, read, write, base, ws, cid = f.app()
        f.select(server, write, base)
        root = Path(f.api.registry.get(ws).workspace_root)
        wid = core.read_workspace_identity_bounded(root)['workspace_id']
        return server, read, write, base, root, wid, cid

    def test_stop_cross_process_headers_body_pause_done_and_final_first(self):
        self.original = self.f.factory._cloudru_fixture
        for phase in ('headers','before_text','pause','done','final'):
            with self.subTest(phase=phase):
                self.stop_case(phase)

    def stop_case(self, phase):
        server, read, write, base, root, wid, cid = self.fixture()
        f = self.f
        body = f.body()
        hits = []
        paused = threading.Event()
        async def hold(name):
            if phase == name:
                paused.set()
                await asyncio.sleep(10)  # Stop must interrupt the transport, not await this sleep.
        async def data():
            await hold('before_text')
            yield ('data: '+json.dumps(dict(model=WIRE_MODEL,choices=[dict(index=0,
                   delta=dict(content='Ответ 🌱'), finish_reason='stop')]))+'\n\n').encode()
            await hold('pause')
            yield b'data: {"choices":[],"usage":{"prompt_tokens":5,"completion_tokens":7,"total_tokens":12}}\n\ndata: [DONE]\n\n'
            await hold('done')
        async def exchange(req):
            hits.append(req.method)
            await hold('headers')
            return FakeReply(200,'text/event-stream',data())
        f.factory._cloudru_fixture = CloudRuFixture(f.key,exchange)
        tid = identities(wid,cid,body['idempotency_key'])['turn_id']
        by_key = base+'/turns/by-key/'+body['idempotency_key']
        expected = 'SUCCEEDED' if phase == 'final' else 'UNKNOWN'
        with ThreadPoolExecutor(1) as pool:
            future = pool.submit(f.http, server,'POST',base+'/turns',body,write,timeout=24)
            if phase == 'final':
                self.assertEqual(future.result(20)[1]['state'], 'SUCCEEDED')
            else:
                self.assertTrue(paused.wait(15))
            if phase in ('pause','done'):
                until(lambda:f.http(server,'GET',by_key,headers=read)[1].get('confirmed_bytes') == len('Ответ 🌱'.encode()))
            start = time.monotonic()
            if phase == 'pause':
                # Independent interpreter, no shared owner objects. No sender in this process.
                code = ("from pathlib import Path; import sys; from web_alarm.turn_service import TurnService; "
                        "root=Path(sys.argv[1]); t=TurnService(test_roots=[root]); "
                        "assert t.cancel(root,*sys.argv[2:],{})['state']=='UNKNOWN'")
                subprocess.run([sys.executable,'-B','-c',code,str(root),wid,cid,tid],check=True,timeout=8)
            else:
                status, result = f.http(server,'POST',base+'/turns/'+tid+'/cancel',{},write)
                self.assertEqual((status,result.get('state')), (200,expected))
            status, end = future.result(6)
            print("STOP",phase,round((time.monotonic()-start)*1000,1),status,end.get('state'),flush=True)
            self.assertEqual((status,end.get('state')), (200,expected))
        reopened = TurnService(test_roots=[root]).get(root,wid,cid,tid)
        replay = f.http(server,'POST',base+'/turns',body,write)[1]
        for view in (end,reopened,replay):
            self.assertEqual(view['state'], expected)
            if phase in ('pause','done'):
                self.assertEqual(view['draft_answer'], 'Ответ 🌱')
                self.assertIsNone(view['answer'])
        self.assertEqual(hits,['POST'])
        self.assertEqual(len(BudgetLedger(root,wid).recover().attempts),1)
        self.assertEqual([x['role'] for x in core.read_chat_history_bounded(root,cid)['messages']],
                         ['user','assistant'] if phase == 'final' else ['user'])
        if phase=='final':
            self.assertFalse((runs.run_storage_dir(root,cid,tid)/rw._NAME).exists())

    def test_crash_after_final_raw_before_cleanup(self):
        self.original = self.f.factory._cloudru_fixture
        server, read, write, base, root, wid, cid = self.fixture()
        body = self.f.body()
        with patch.object(rw, 'discard', return_value=False):
            status, result = self.f.http(server,'POST',base+'/turns',body,write)
        self.assertEqual((status,result['state']), (200,'SUCCEEDED'))
        tid = result['turn_id']
        path = runs.run_storage_dir(root,cid,tid)/rw._NAME
        self.assertTrue(path.is_file())
        path.write_bytes(b'corrupt')
        fresh = TurnService(test_roots=[root]).get(root,wid,cid,tid)
        self.assertEqual(fresh['answer'], 'Привет')
        self.assertNotIn('draft_answer',fresh)
        self.assertEqual(len(core.read_chat_history_bounded(root,cid)['messages']),2)
        self.assertEqual(len(BudgetLedger(root,wid).recover().attempts),1)

    def test_disk_fault_preserves_text_across_lookup_and_warns_on_exit(self):
        self.original = self.f.factory._cloudru_fixture
        server, read, write, base, root, wid, cid = self.fixture()
        self.f.truncate = True
        body = self.f.body()
        with patch.object(rw.Draft, '_open', side_effect=OSError(28, 'no space')):
            status, end = self.f.http(server, 'POST', base+'/turns', body, write, timeout=24)
        self.assertEqual((status, end['state']), (200,'UNKNOWN'))
        by_key = base+'/turns/by-key/'+body['idempotency_key']
        self.assertEqual(self.f.http(server, 'GET', by_key)[0],403)
        for view in (end, self.f.http(server, 'GET', by_key, headers=read)[1],
                     self.f.http(server, 'POST', base+'/turns', body, write)[1]):
            self.assertEqual(view['draft_answer'], 'Привет')
            self.assertEqual((view['confirmed_bytes'],view['recovery_status']), (0,'unsaved'))
            self.assertIsNone(view['answer'])
        self.assertEqual(len(BudgetLedger(root,wid).recover().attempts),1)
        self.assertEqual(len([x for x in self.f.calls if x[0]=='POST']),1)
        status, response = self.f.http(server,'POST','/ui/shutdown',{'confirmation':'SHUTDOWN WEB ALARM'},write)
        self.assertEqual((status,response['error']['code']), (409,'chat_recovery_unsaved'))
        self.assertFalse(server.web_alarm_shutdown_tracker['stopping'])
        self.assertEqual(self.f.http(server,'GET',by_key,headers=read)[1]['draft_answer'],'Привет')

    def test_studio_waits_for_last_ack(self):
        self.original = self.f.factory._cloudru_fixture
        server, read, write, base, root, wid, cid = self.fixture()
        entered, release = threading.Event(), threading.Event()
        ack = rw.Draft._ack
        def held(draft,n,proof):
            if n:
                entered.set()
                release.wait(5)
            return ack(draft,n,proof)
        with patch.object(rw.Draft, '_ack', held), ThreadPoolExecutor(2) as pool:
            post = pool.submit(self.f.http,server,'POST',base+'/turns',self.f.body(),write,timeout=24)
            try:
                self.assertTrue(entered.wait(17))
                stop = pool.submit(self.f.http,server,'POST','/ui/shutdown',{'confirmation':'SHUTDOWN WEB ALARM'},write)
                until(lambda:server.web_alarm_shutdown_tracker['active']>=2)
                self.assertFalse(stop.done())
            finally:
                release.set()
            self.assertEqual(post.result()[1]['state'],'SUCCEEDED')
            self.assertEqual(stop.result()[0],202)
        self.assertEqual(len(core.read_chat_history_bounded(root,cid)['messages']),2)
        self.assertEqual(len(BudgetLedger(root,wid).recover().attempts),1)



def crash_owner(folder, point):
    """Run only as a synthetic child of CrashOwner. Never call a real provider."""
    folder = Path(folder)
    tempfile.tempdir = str(folder)
    f = ordinary.CloudRuApplicationTests('test_cloudru_stream_standard_turn_reopen_and_ledger')
    f.setUp()
    server, read, write, base, ws, cid = f.app()
    f.select(server, write, base)
    root = Path(f.api.registry.get(ws).workspace_root)
    wid = core.read_workspace_identity_bounded(root)['workspace_id']
    body = f.body()
    (folder/'case.json').write_text(json.dumps([str(root),wid,cid,body]), 'utf8')

    def crash():
        (folder/'posts').write_text(str(sum(x[0]=='POST' for x in f.calls)),'ascii')
        os._exit(46)

    if point == 'final':
        rw.discard = lambda key: crash()
    else:
        original = rw.Draft.publish
        def interrupted(draft,text):
            if point == 'before':
                crash()
            original(draft,text)
            until(lambda:draft.acked==1)
            (folder/'proof').write_bytes(text.encode())
            crash()
        rw.Draft.publish = interrupted
    f.http(server,'POST',base+'/turns',body,write,timeout=24)
    raise AssertionError('missing crash')


@unittest.skipUnless(os.name=='nt','Windows synthetic profile')
class CrashOwner(unittest.TestCase):
    def test_owner_exit_before_batch_after_ack_and_before_cleanup(self):
        for point in ['before','ack','final']:
            with self.subTest(point=point), tempfile.TemporaryDirectory() as name:
                folder = Path(name).resolve()
                code = ('import sys; from test_web_alarm_chat_recovery import crash_owner; '
                        'crash_owner(*sys.argv[1:])')
                child = subprocess.run([sys.executable,'-B','-c',code,str(folder),point],
                                       capture_output=True,timeout=45)
                self.assertEqual(child.returncode,46,child.stderr[-450:])
                root,wid,cid,body = json.loads((folder/'case.json').read_bytes())
                root = Path(root)
                self.assertTrue(root.is_relative_to(folder))
                key = body['idempotency_key']
                tid = identities(wid,cid,key)['turn_id']
                turns = TurnService(test_roots=[root])
                recovered = turns.lookup(root,wid,cid,key)
                replay = turns.recover_existing_ordinary(root,wid,cid,body,provider_mode='CLOUDRU_OFFLINE')
                self.assertEqual((folder/'posts').read_text('ascii'),'1')
                attempts = BudgetLedger(root,wid).recover().attempts
                self.assertEqual(len(attempts),1)
                rows = core.read_chat_history_bounded(root,cid)['messages']
                for view in (recovered,replay):
                    self.assertEqual(view['state'],'SUCCEEDED' if point=='final' else 'UNKNOWN')
                    if point=='final':
                        self.assertEqual(view['answer'],'Привет')
                        self.assertNotIn('draft_answer',view)
                        self.assertEqual([x['role'] for x in rows],['user','assistant'])
                        self.assertEqual(attempts[0].state,'KNOWN_TERMINAL')
                    else:
                        self.assertEqual([x['role'] for x in rows],['user'])
                        self.assertIsNone(view['answer'])
                        self.assertEqual(attempts[0].state,'SENT')
                        if point=='ack':
                            self.assertEqual(view['draft_answer'].encode(),(folder/'proof').read_bytes())
                        else:
                            self.assertFalse(view.get('draft_answer'))
                print('CRASH',point,recovered['state'],attempts[0].state,'posts=1','rows',len(rows),flush=True)
