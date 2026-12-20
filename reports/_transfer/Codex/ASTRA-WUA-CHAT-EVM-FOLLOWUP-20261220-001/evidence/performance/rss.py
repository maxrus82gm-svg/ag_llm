"""Working sets for the dedicated browser's CDP process list after the measured action."""
import ctypes as c
import json
import sys
k=c.windll.kernel32
k.OpenProcess.restype=c.c_void_p
rss=[]
for pid in sys.argv[1:]:
    h=c.c_void_p(k.OpenProcess(0x1000,0,int(pid)))
    if not h:continue
    try:
        mem=(c.c_size_t*16)()
        mem[0]=c.sizeof(mem)
        if c.windll.psapi.GetProcessMemoryInfo(h,c.byref(mem),c.sizeof(mem)):
            rss.append(mem[2])
    finally:k.CloseHandle(h)
assert rss
print(json.dumps(dict(total=sum(rss),rss=rss)))

