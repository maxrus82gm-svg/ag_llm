"""Isolated test instrument. Record counters inside the writer, not the Windows venv launcher."""
import ctypes as c
import json
from pathlib import Path
import runpy
import sys
import time

_, target, trace=sys.argv
assert Path(target).name=='chat_recovery_writer.py' and Path(target).resolve().parents[1]==Path.cwd().resolve()
sys.argv=[target]
try:
    runpy.run_path(target,run_name='__main__')
finally:
    proc=c.c_void_p(-1)
    mem=(c.c_size_t*16)()
    mem[0]=c.sizeof(mem)
    io=(c.c_ulonglong*6)()
    assert c.windll.psapi.GetProcessMemoryInfo(proc,c.byref(mem),c.sizeof(mem))
    assert c.windll.kernel32.GetProcessIoCounters(proc,c.byref(io))
    result=dict(rss=mem[2],peak=mem[1],io=list(io),cpu_ms=round(time.process_time()*1000,3))
    with open(trace,'x',encoding='ascii') as f:json.dump(result,f)

