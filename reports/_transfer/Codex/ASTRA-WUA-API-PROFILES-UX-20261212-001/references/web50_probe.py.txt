import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
from test_web_alarm_ordinary_application import PublicationAuthorityTests, core, chat, runs, BudgetLedger

class IndependentColdRevoke(PublicationAuthorityTests):
    def test_close_contends_on_first_physical_read_and_denies_second(self):
        seeds={Path(core.append_raw_message(self.root,self.cid,'user','independent seed '+str(i))['path']) for i in range(2)}
        with core._raw_scan_lock:
            core._raw_scans.clear()
        session=self.fixture.session
        gate=session._turn_lock
        access=session.turn_access
        read=core._read_file_bounded
        contended=threading.Event()
        finished=threading.Event()
        revoked=threading.Event()
        reads=[]
        future=[]
        class ObservedGate:
            def __enter__(self):
                if not gate.acquire(blocking=False):
                    contended.set()
                    gate.acquire()
                return self
            def __exit__(self,*exc):
                gate.release()
        @contextmanager
        def observe_access():
            with access():
                yield
            if finished.is_set() and not revoked.is_set():
                future[0].result(timeout=10)
                self.assertTrue(session._closed)
                revoked.set()
        def observe_read(anchor,parts,limit):
            if anchor.path(parts) not in seeds or core._held_writer_locks():
                return read(anchor,parts,limit)
            reads.append(anchor.path(parts))
            self.assertFalse(revoked.is_set(),'physical RAW read after completed revocation')
            if len(reads)==1:
                future.append(pool.submit(session.close))
                self.assertTrue(contended.wait(10),'close did not contend with actual physical RAW read')
                self.assertFalse(future[0].done(),'close returned while RAW access was admitted')
                data=read(anchor,parts,limit)
                finished.set()
                return data
            return read(anchor,parts,limit)
        with ThreadPoolExecutor(1) as pool, patch.object(session,'_turn_lock',ObservedGate()), patch.object(session,'turn_access',observe_access), patch.object(core,'_read_file_bounded',observe_read):
            outcome=self.observe_admission()
        self.assertTrue(revoked.is_set())
        self.assertEqual(outcome,'provider_session_inactive')
        self.assertEqual(len(reads),1)
        self.assertEqual(len(core.load_chat_messages(self.root,self.cid)),2)
        self.assertEqual(self.fixture.calls,[])
        self.assertEqual(BudgetLedger(self.root,self.wid).recover().attempts,())
        self.assertIsNone(runs.load_run_summary(self.root,self.tid,self.cid))
