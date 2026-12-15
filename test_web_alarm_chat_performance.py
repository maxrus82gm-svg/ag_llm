"""Independent clock, synthetic frames. Output contains measurements, never text or keys."""
import ctypes
import hashlib
import json
import os
import subprocess
import sys
import time
import unittest

import test_web_alarm_chat_recovery as fixture
from web_alarm import chat_recovery_writer as rw


def working_set(process):
    if os.name == 'nt':
        data = (ctypes.c_size_t*16)()
        data[0] = ctypes.sizeof(data)
        handle = ctypes.c_void_p(int(process._handle))
        if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(data), ctypes.sizeof(data)):
            return data[2]


class WriterPerformance(unittest.TestCase):
    def setUp(self):
        self.case = fixture.Recovery()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)

    def test_intervals_and_early_flush(self):
        for interval in (250, 500, 1000):
            for rep in range(3):
                draft = self.case.draft(interval_ms=interval)
                expected = []
                started = time.monotonic()
                samples = []
                for i in range(100):
                    time.sleep(max(0, started + .022*i - time.monotonic()))
                    text = f'{i} 🌱' + ('тест'*10) + '\n'
                    expected.append(text)
                    draft.publish(text)
                    samples.append([round((time.monotonic()-started)*1000),draft.size,draft.confirmed])
                rss = working_set(draft.process) if draft.process else None
                self.assertTrue(draft.drain())
                actual,status = rw.recover(self.case.key)
                self.assertEqual((actual,status), (''.join(expected),'ok'))
                self.assertEqual(draft.acked,len(expected))
                print('INTERVAL',json.dumps(dict(interval=interval,rep=rep,**draft.metrics,
                    rss=rss, samples=samples,sha256=hashlib.sha256(actual.encode()).hexdigest())),flush=True)
                self.assertTrue(rw.discard(self.case.key))
        draft = self.case.draft(interval_ms=10000)
        draft.publish('x'*rw.BATCH_BYTES)
        fixture.until(lambda:draft.acked == 1)
        self.assertEqual(rw.recover(self.case.key), ('x'*rw.BATCH_BYTES,'ok'))
        self.assertTrue(draft.drain())

    def test_process_death_mid_write(self):
        # The child uses the actual writer and lock. Trap the second write
        # inside FileIO and exit after a partial frame reaches the OS.
        code = """
import os,sys
from web_alarm import chat_recovery_writer as rw
original=os.fdopen
class Torn:
    count=0
    def __init__(self,*a,**kw):self.file=original(*a,**kw)
    def __enter__(self):return self
    def __exit__(self,*a):self.file.close()
    def __getattr__(self,k):return getattr(self.file,k)
    def write(self,data):
        self.count+=1
        if self.count==2:
            self.file.write(data[:12])
            os.fsync(self.file.fileno())
            os._exit(47)
        return self.file.write(data)
os.fdopen=Torn
rw._serve(sys.stdin.buffer,sys.stdout.buffer)
"""
        key = self.case.key
        first = rw._frame(1, b'good', rw._seed(key))
        second = rw._frame(2, b'suffix', first[-32:])
        wire = json.dumps(key).encode()+b'\n'+b''.join(len(x).to_bytes(4,'big')+x for x in (first,second))
        child = subprocess.run([sys.executable,'-B','-c',code],input=wire,capture_output=True,timeout=10)
        self.assertEqual(child.returncode,47,child.stderr)
        self.assertEqual(child.stdout[36:], (1).to_bytes(4,'big')+first[-32:])
        self.assertEqual(rw.recover(key), ('good','tail'))
        draft = self.case.draft()
        draft.publish('good')
        draft.publish('suffix')
        self.assertTrue(draft.drain())
        self.assertEqual(rw.recover(key), ('goodsuffix','ok'))
        self.assertEqual(self.case.path.read_bytes(), first+second)

