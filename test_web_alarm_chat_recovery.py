"""Synthetic drafts, process death, durable replay and real loopback Stop."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import httpx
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

    def test_retains_15_16_17_and_refuses_before_eviction(self):
        first = self.draft()
        first.publish('first 98')
        self.assertTrue(first.drain())
        pending = rw.Backlog(slots=17, capacity=4096)
        pending.remember(SimpleNamespace(key=self.key, parts=['first 98', ' next 2'], confirmed=8))
        for i in range(1,17):
            key = (*self.key[:-1], format(i, '064x'))
            pending.remember(SimpleNamespace(key=key,parts=['другой'],confirmed=0))
            if i>=14:
                self.assertEqual(pending.read(self.key), dict(draft_answer='first 98 next 2',
                                 confirmed_bytes=8,recovery_status='unsaved'))
                self.assertEqual(len(pending.items), i+1)
        with self.assertRaises(BufferError), pending.reserve(('new',), 1):
            self.fail('accepted without a slot')
        self.assertFalse(pending.evicted)
        pending.validate = lambda key: key == self.key
        pending.retry()
        self.assertEqual(rw.recover(self.key), ('first 98 next 2','ok'))
        self.assertEqual(pending.read(self.key)['confirmed_bytes'],15)
        self.assertEqual(len(pending.items),16)
        with pending.reserve(('new',), 16):
            with self.assertRaises(BufferError), pending.reserve(('other',), 2):
                self.fail('overbooked')

    def test_writer_allocates_for_actual_file_and_refuses_growth(self):
        import tempfile
        with tempfile.TemporaryFile() as f:
            with patch.object(rw.core,'_read_up_to',wraps=rw.core._read_up_to) as read:
                self.assertEqual(rw._read_existing(f.fileno()),b'')
                read.assert_called_once_with(f.fileno(),1)
            f.write(b'abc')
            f.seek(0)
            with patch.object(rw.core,'_read_up_to',wraps=rw.core._read_up_to) as read:
                self.assertEqual(rw._read_existing(f.fileno()),b'abc')
                read.assert_called_once_with(f.fileno(),4)
            with patch.object(rw.core,'_read_up_to',return_value=b'abcd'),self.assertRaisesRegex(ValueError,'draft_changed'):
                rw._read_existing(f.fileno())
            with patch.object(rw,'_MAX_FILE',2),self.assertRaisesRegex(ValueError,'oversized_draft'):
                rw._read_existing(f.fileno())

    def test_production_memory_boundary_never_discards_unconfirmed_tail(self):
        queue = rw.Backlog()
        self.assertEqual(queue.capacity, 8 * 1024 * 1024)
        number = queue.capacity - 1
        data = 'z' * number
        with queue.reserve(self.key[:4],number):
            queue.remember(SimpleNamespace(key=self.key,parts=[data],confirmed=0))
        with queue.reserve(('one',),1):
            with self.assertRaises(BufferError), queue.reserve(('another',),1):
                self.fail('accepted one more byte over memory budget')
        with self.assertRaises(BufferError),queue.reserve(('too-big',),2):
            self.fail('overbooked')
        self.assertEqual(queue.read(self.key)['draft_answer'],data)
        self.assertTrue(queue.unsaved())
        self.assertFalse(queue.evicted)

    def test_byte_budget_and_lost_receipt_after_fsync(self):
        b = rw.Backlog(capacity=10,slots=4)
        with b.reserve(self.key[:4],8):
            b.remember(SimpleNamespace(key=self.key,parts=['🌱','🌱'],confirmed=0))
            with self.assertRaises(BufferError), b.reserve(('large',),3):
                self.fail('overcommitted')
            with b.reserve(('small',),2):
                self.assertEqual(len(b.reserved),1)
        writer=self.draft(interval_ms=1)
        read=writer._receipt
        lost=[]
        def drop():
            number, proof=read()
            if number and not lost:
                lost.append(number)
                raise OSError('receipt lost')
            return number,proof
        with patch.object(writer,'_receipt',drop):
            writer.publish('🌱')
            writer.publish('🌱')
            self.assertTrue(writer.drain())
        self.assertEqual(len(lost),1)
        self.assertEqual(writer.metrics['restarts'],1)
        b.retry()
        self.assertFalse(b.unsaved())
        self.assertEqual(rw.recover(self.key),('🌱🌱','ok'))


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

    def test_bounded_admission_retains_confirmed_prefix_and_retries_only_disk(self):
        self.original = self.f.factory._cloudru_fixture
        server, read, write, base, root, wid, cid = self.fixture()
        f=self.f
        service=server.web_alarm_ultra_chat
        backlog=service._drafts
        backlog.slots=1
        gate=threading.Event()
        calls=[]
        def packet(value):
            obj=dict(model=WIRE_MODEL,choices=[dict(index=0,delta=dict(content=value))])
            return ('data: '+json.dumps(obj)+'\n\n').encode()
        async def chunks():
            yield packet('first 98')
            for _ in range(500):
                if gate.is_set():break
                await asyncio.sleep(.01)
            yield packet(' next 2')
            raise TimeoutError
        async def exchange(req):
            calls.append(req.method)
            return FakeReply(200,'text/event-stream',chunks())
        f.factory._cloudru_fixture=CloudRuFixture(f.key,exchange)
        body=f.body()
        by_key=base+'/turns/by-key/'+body['idempotency_key']
        with ThreadPoolExecutor(1) as pool:
            flight=pool.submit(f.http,server,'POST',base+'/turns',body,write,timeout=24)
            until(lambda:f.http(server,'GET',by_key,headers=read)[1].get('confirmed_bytes')==8,12)
            with service._owner_lock:
                owner=service._owners[(wid,cid)][1]
                writer=next(iter(owner._cloud_progress.values()))._draft
            with patch.object(rw.Draft,'_open',side_effect=OSError(28,'disk full')):
                writer.process.kill()
                gate.set()
                status,end=flight.result(12)
                self.assertEqual((status,end.get('state')), (200,'UNKNOWN'))
                self.assertEqual(rw.recover(writer.key),('first 98','ok'))
                self.assertEqual(end['draft_answer'],'first 98 next 2')
                self.assertTrue(backlog.unsaved())
                page=f.http(server,'GET',base+'/messages',headers=read)[1]
                row=page['messages'][0]
                self.assertEqual((row['draft_turn_id'],row['recovery_status']),(end['turn_id'],'unsaved'))
                self.assertNotIn('draft_answer',row)
                refused=f.http(server,'POST',base+'/turns',f.body(),write)
                self.assertEqual((refused[0],refused[1]['error']['code']), (409,'recovery_buffer_full'))
                self.assertEqual(f.http(server,'GET',by_key,headers=read)[1]['draft_answer'],'first 98 next 2')
            until(lambda:not backlog.unsaved(),12)
        self.assertEqual(calls,['POST'])
        self.assertEqual(len(BudgetLedger(root,wid).recover().attempts),1)
        self.assertEqual(rw.recover(writer.key),('first 98 next 2','ok'))
        self.assertEqual(len(core.read_chat_history_bounded(root,cid)['messages']),1)
        saved=f.http(server,'GET',by_key,headers=read)[1]
        self.assertEqual((saved['state'],saved['confirmed_bytes']),('UNKNOWN',15))

    def test_seventeen_failed_writes_over_http_then_disk_only_replay(self):
        self.original = self.f.factory._cloudru_fixture
        server, read, write, base, root, wid, cid = self.fixture()
        f=self.f
        f.truncate=True
        queue=server.web_alarm_ultra_chat._drafts
        keys=[]
        with patch.object(rw.Draft,'_open',side_effect=OSError(28,'disk full')):
            for count in range(1,18):
                body=f.body()
                code,turn=f.http(server,'POST',base+'/turns',body,write,timeout=30)
                self.assertEqual((code,turn.get('state')), (200,'UNKNOWN'))
                keys.append(body['idempotency_key'])
                if count>=15:
                    first=f.http(server,'GET',base+'/turns/by-key/'+keys[0],headers=read)[1]
                    self.assertEqual((first['draft_answer'],first['recovery_status']), ('Привет','unsaved'))
                    self.assertEqual(len(queue.items),count)
                    print('PRESSURE',count,'intact',first['confirmed_bytes'],flush=True)
        queue.retry()
        self.assertFalse(queue.unsaved())
        for key in keys:
            turn=f.http(server,'GET',base+'/turns/by-key/'+key,headers=read)[1]
            self.assertEqual((turn['draft_answer'],turn['confirmed_bytes'],turn['state']),('Привет',12,'UNKNOWN'))
        self.assertEqual(len([c for c in f.calls if c[0]=='POST']),17)
        self.assertEqual(len(BudgetLedger(root,wid).recover().attempts),17)
        self.assertEqual([m['role'] for m in core.read_chat_history_bounded(root,cid)['messages']], ['user']*17)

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


def register_standard(server):
    from web_alarm.server import UI_VERSION
    server.web_alarm_instance={'profile':'standard','ui_version':UI_VERSION}
    server.web_alarm_launch=SimpleNamespace(standard=True)


def crash_standard(folder, phase):
    """Crash once at the assistant publication boundary. Reuse the same registry on restart."""
    folder=Path(folder)
    tempfile.tempdir=str(folder)
    f=ordinary.CloudRuApplicationTests('test_standard_uses_configured_cloudru_through_shared_turn')
    f.setUp()
    def exchange(request):
        if request.method=='GET':
            return httpx.Response(200,json={'data':[{'id':WIRE_MODEL}]})
        assert request.method=='POST'
        with (folder/'calls').open('ab') as out:
            out.write(b'1')
        data=[dict(model=WIRE_MODEL,choices=[dict(index=0,delta=dict(content='Ответ 🌱'),finish_reason='stop')]),
              dict(choices=[],usage=dict(prompt_tokens=5,completion_tokens=7,total_tokens=12))]
        return httpx.Response(200,headers={'Content-Type':'text/event-stream'},
            text=''.join('data: '+json.dumps(x,ensure_ascii=False)+'\n\n' for x in data)+'data: [DONE]\n\n')
    with patch('web_alarm.cloudru_transport.httpx.AsyncHTTPTransport',side_effect=lambda **kw:httpx.MockTransport(exchange)):
        if phase=='again':
            reg,*_=json.loads((folder/'case').read_bytes())
            f.api=ordinary.WebAlarmApi(Path(reg))
            server=f.serve()
            with patch.object(TurnService,'_save',side_effect=lambda *a:os._exit(47)):
                register_standard(server)
            raise AssertionError('no repeat crash')
        server,_,write,base,ws,cid=f.app(factory=False)
        register_standard(server)
        f.api.model_cards.save_external_api(dict(base_revision=f.api.model_cards.external_api()['revision'],
            title='Synthetic STANDARD',api_key='SYNTHETIC-only-87',timeout_seconds=30))
        f.select(server,write,base)
        root,wid=server.web_alarm_ultra_chat._writable_workspace(core,ws)
        assert Path(root).resolve().is_relative_to(folder)
        body=f.body()
        (folder/'case').write_text(json.dumps([str(f.api.registry.storage_root),str(root),wid,cid,base,body]),'utf8')
        commit=TurnService._commit
        drafts=[]
        publish=rw.Draft.publish
        def capture(draft,text):
            publish(draft,text)
            drafts.append(draft)
        def crash(root,turn,role,text):
            if role!='assistant':
                return commit(root,turn,role,text)
            until(lambda:drafts and drafts[-1].confirmed==15)
            if phase=='post':
                commit(root,turn,role,text)
            os._exit(47)
        with patch.object(TurnService,'_commit',staticmethod(crash)),patch.object(rw.Draft,'publish',capture):
            f.http(server,'POST',base+'/turns',body,write,timeout=30)
        raise AssertionError('no publication')


@unittest.skipUnless(os.name=='nt','Windows STANDARD mock')
class StandardRestart(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name).resolve()
        self.f=ordinary.CloudRuApplicationTests('test_standard_uses_configured_cloudru_through_shared_turn')
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()
        guard=patch('web_alarm.cloudru_transport.httpx.AsyncHTTPTransport',side_effect=AssertionError('transport on restore'))
        self.no_sender=guard.start()
        self.addCleanup(guard.stop)

    def interrupt(self,phase):
        script='import sys;from test_web_alarm_chat_recovery import crash_standard;crash_standard(*sys.argv[1:])'
        result=subprocess.run([sys.executable,'-B','-c',script,str(self.folder),phase],timeout=45,capture_output=True)
        self.assertEqual(result.returncode,47,result.stderr[-700:])
        reg,root,self.wid,self.cid,self.base,self.body=json.loads((self.folder/'case').read_bytes())
        self.root=Path(root)
        self.assertTrue(self.root.is_relative_to(self.folder) and Path(reg).is_relative_to(self.folder))
        self.tid=identities(self.wid,self.cid,self.body['idempotency_key'])['turn_id']
        self.f.api=ordinary.WebAlarmApi(Path(reg))
        self.ledger=BudgetLedger(root,self.wid)
        self.assertEqual(self.ledger.recover().attempts[0].state,'KNOWN_TERMINAL')

    def start(self):
        server=self.f.serve()
        register_standard(server)
        return server

    def verify(self,server):
        def snapshot():
            return {f.relative_to(self.root):hashlib.sha256(f.read_bytes()).digest()
                    for f in self.root.rglob('*') if f.is_file()}
        state=snapshot()
        _,read,write=self.f.tokens(server)
        for path in ('/turns/by-key/'+self.body['idempotency_key'],'/turns/latest','/messages'):
            status,view=self.f.http(server,'GET',self.base+path,headers=read)
            self.assertEqual(status,200)
            if path=='/messages':
                self.assertEqual([x['text'] for x in view['messages']],[self.body['text'],'Ответ 🌱'])
                self.assertEqual(view['usage_summary']['attempts'],1)
                self.assertEqual(view['messages'][1]['outcome'],'completed')
            else:
                v=view.get('turn',view)
                self.assertEqual((v['state'],v['answer'],v['turn_id']),('SUCCEEDED','Ответ 🌱',self.tid))
                self.assertNotIn('draft_answer',v)
        self.assertEqual(snapshot(),state)
        result=self.f.http(server,'POST',self.base+'/turns',self.body,write)[1]
        self.assertEqual(result['state'],'SUCCEEDED')
        self.assertEqual((self.folder/'calls').read_bytes(),b'1')
        self.assertEqual(len(self.ledger.recover().attempts),1)
        self.no_sender.assert_not_called()

    def test_web56_recovered_ordinary_success_uses_original_terminal_time(self):
        from datetime import datetime, timezone
        self.interrupt("post")
        event = runs.load_stream_records(self.root, self.tid, "SERVER")[-1]
        self.assertEqual(event["event"], "turn_result")
        expected = datetime.fromtimestamp(event["timestamp"], timezone.utc).isoformat()
        server = self.start()
        self.verify(server)
        card = self.f.api.model_cards.card(self.body["model_ref"])
        self.assertEqual(card["api"]["last_success_at"], expected)
        self.assertTrue(card["api"]["verified"])
        self.verify(self.start())
        self.assertEqual(self.f.api.model_cards.card(self.body["model_ref"])["api"]["last_success_at"], expected)


    def test_pre_raw_second_crash_dual_restart_and_late_stop(self):
        self.interrupt('pre')
        self.assertEqual(len(core.read_chat_history_bounded(self.root,self.cid)['messages']),1)
        self.interrupt('again')
        before=self.ledger.recover()
        with ThreadPoolExecutor(2) as pool:
            servers=list(pool.map(lambda _:self.start(),range(2)))
        for server in servers:
            self.verify(server)
        self.verify(self.start())
        ts=TurnService(test_roots=[self.root])
        self.assertEqual(ts.cancel(self.root,self.wid,self.cid,self.tid,{})['state'],'SUCCEEDED')
        self.assertEqual(self.ledger.recover().attempts,before.attempts)

    def test_foreign_owner_and_bad_accounting_never_repair(self):
        from web_alarm.colibri_owner_lease import claim
        self.interrupt('post')
        def summary():return runs.load_run_summary(self.root,self.tid,self.cid)['turn']
        with claim(self.root,self.tid):
            self.start()
            self.assertEqual(summary()['state'],'ATTEMPTING')
            ts=TurnService(test_roots=[self.root])
            self.assertEqual(ts.cancel(self.root,self.wid,self.cid,self.tid,{})['state'],'UNKNOWN')
            self.assertFalse(summary()['cancel_requested'])
        receipt,envelope=self.ledger.reservation(summary()['attempt_id'])
        envelope['wire_utf8']+=' '
        with patch.object(BudgetLedger,'reservation',return_value=(receipt,envelope)):
            self.start()
            self.assertEqual(summary()['state'],'ATTEMPTING')
        self.verify(self.start())

    def test_corrupt_raw_never_overwritten(self):
        self.interrupt('post')
        mid=runs.load_run_summary(self.root,self.tid,self.cid)['turn']['assistant_message_id']
        target=self.root/'.ultra'/'chats'/self.cid/'messages'/(mid+'.json')
        raw=json.loads(target.read_bytes())
        raw['original_text']='changed'
        bad=json.dumps(raw).encode()
        target.write_bytes(bad)
        self.start()
        self.assertEqual(target.read_bytes(),bad)
        self.assertEqual(runs.load_run_summary(self.root,self.tid,self.cid)['turn']['state'],'ATTEMPTING')
        self.no_sender.assert_not_called()


class ChatDelivery(unittest.TestCase):
    def test_disconnect_during_evm_read_does_not_send_second_status(self):
        self._check_disconnect(('/ultra/connections', '/ultra/model-cards?refresh=1',
                                '/ultra/model-cards/external-api'))

    def test_disconnect_during_capability_reply_does_not_send_second_status(self):
        from web_alarm.ultra_chat import ULTRA_CHAT_CAPABILITY_PATH, ULTRA_CHAT_WRITE_CAPABILITY_PATH
        self._check_disconnect((ULTRA_CHAT_CAPABILITY_PATH, ULTRA_CHAT_WRITE_CAPABILITY_PATH))

    def _check_disconnect(self, paths):
        from unittest.mock import Mock
        from web_alarm.server import _JsonHandler
        for path in paths:
            for failed in ('body', 'headers'):
                with self.subTest(path=path, failed=failed):
                    handler = SimpleNamespace(server=SimpleNamespace(), path=path, command='GET',
                                              send_response=Mock(), send_header=Mock(),
                                              end_headers=Mock(), wfile=SimpleNamespace(write=Mock()),
                                              close_connection=False)
                    writer = handler.wfile.write if failed == 'body' else handler.end_headers
                    writer.side_effect = ConnectionAbortedError()
                    _JsonHandler._send_json(handler, 200, {})
                    self.assertTrue(handler.close_connection)
                    handler.send_response.assert_called_once_with(200)
                    writer.side_effect = OSError('unrelated')
                    with self.assertRaisesRegex(OSError, 'unrelated'):
                        _JsonHandler._send_json(handler, 200, {})
                    handler.path = '/unrelated'
                    writer.side_effect = ConnectionAbortedError()
                    with self.assertRaises(ConnectionAbortedError):
                        _JsonHandler._send_json(handler, 200, {})

    def test_windows_disconnect_codes_are_limited_to_get_routes(self):
        from unittest.mock import Mock
        from web_alarm.server import _JsonHandler
        paths = ('/ultra/connections', '/ultra/model-cards',
                 '/ultra/model-cards/external-api', '/ultra/model-cards?refresh=1',
                 '/status')
        for path in paths:
            for method in ('GET', 'POST'):
                # The actual refresh query is rejected with 400 by model_routes.
                status = 400 if '?' in path else 200
                for phase in ('headers', 'body'):
                    # A numeric winerror alone does not establish a disconnect.
                    for code in (10053, 10054, 5, None):
                        with self.subTest(path=path, method=method, phase=phase, winerror=code):
                            handler = SimpleNamespace(
                                server=SimpleNamespace(web_alarm_offline_chat=None),
                                path=path, command=method, send_response=Mock(),
                                send_header=Mock(), end_headers=Mock(),
                                wfile=SimpleNamespace(write=Mock()), close_connection=False)
                            error = OSError('synthetic socket write' if code in (10053, 10054) else 'unrelated IO')
                            if code is not None:
                                error.winerror = code
                            writer = handler.end_headers if phase == 'headers' else handler.wfile.write
                            writer.side_effect = error
                            if method == 'GET' and path != '/status' and code in (10053, 10054):
                                _JsonHandler._send_json(handler, status, {})
                                self.assertTrue(handler.close_connection)
                            else:
                                with self.assertRaises(OSError) as caught:
                                    _JsonHandler._send_json(handler, status, {})
                                self.assertIs(caught.exception, error)
                                self.assertFalse(handler.close_connection)
                            handler.send_response.assert_called_once_with(status)
                            writer.assert_called_once()
                            if phase == 'headers':
                                handler.wfile.write.assert_not_called()
