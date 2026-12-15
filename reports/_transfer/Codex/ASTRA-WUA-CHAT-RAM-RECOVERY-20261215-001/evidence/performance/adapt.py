"""Prepare the H85 OFFLINE driver for fixed-rate samples. Run from repository root."""
from pathlib import Path
src=Path('reports/ASTRA-WUA-CHAT-FIRST-TEXT-STREAM-20261215-001')
dst=Path(__file__).parent
def adapt(name,changes):
    text=(src/name).read_text('utf8')
    for old,new in changes:
        assert old in text,old
        text=text.replace(old,new)
    (dst/name).write_text(text,'utf8',newline='\n')
adapt('run_edge.py',[
 ("box.parent == (repo / 'reports/_local').resolve()", '''(box.parent == (repo / 'reports/_local').resolve() or box.name=='ssd86' or (box.parent.name=='_ultra_agent_test' and box.name==here.parents[1].name))'''),
 ('str(box.relative_to(repo))','"<sandbox>"'),
 ('base = label.startswith("edgeRed")','base = False'),
 ('root = box/("base" if base else "dev")',"root = box / label.split('Bench')[0][4:]"),
 ('pin = json.loads((ref/"sources.json" if (ref/"sources.json").exists() else box/"dev-pin.json").read_bytes())', 'pin = json.loads((box/(root.name+".json")).read_bytes())'),
 ('here/("measure.py" if "Bench" in label else "switch.py" if "Switch" in label else "browser.py")','here/"measure.py"'),
])
adapt('measure.py',[
 ('data=messages(wid,cid,*args,**kwargs)', '''data=messages(wid,cid,*args,**kwargs)
            if Path.cwd().name=='render' and 'total_messages' in data:
                data['page'].update(offset=data['total_messages']-len(data['messages']),version=str(data['total_messages']))'''),
 ('for rep in range(1 if short else 2):','for rep in range(1):'),
 ('for filled in ([False] if short else [False,True]):','for filled in [False]:'),
 ('gate=i==0','gate=False'),
 ('record(\'first_byte\')',"""origin=clock()
        record('first_byte')"""),
 ("await asyncio.sleep(.115)","await asyncio.sleep(max(0,origin+.115-clock()))"),
 ("if i+1<len(contents(case)):await asyncio.sleep(.061)","if i+1<len(contents(case)):await asyncio.sleep(max(0,origin+.115+(i+1)*.061-clock()))"),
 ('record(\'last_content\')',"""record('last_content')
        tr['scheduled_last_ms']=115+(len(contents(case))-1)*61"""),
 ('publish=_TurnAdmission.publish_content',"""import run_store
        def count(obj,name):
            fn=getattr(obj,name)
            def observed(*args,**kw):
                t=clock()
                try:return fn(*args,**kw)
                finally:
                    if row():
                        n=row().setdefault("cost",{}).setdefault(name,[0,0])
                        n[0]+=1;n[1]+=round((clock()-t)*1000,3)
            replace(obj,name,staticmethod(observed) if obj is T and name=='_raw' else observed)
        for obj,names in [(core,['_read_file_bounded','read_chat_history_bounded']), (run_store,['_atomic_json','_read_bytes','load_run_summary','load_workspace_run_index','append_run_record']),(_TurnAdmission,['cancelled']), (T,['_load','_view','_records','_raw'])]:
            for n in names:
                if hasattr(obj,n):count(obj,n)
        publish=_TurnAdmission.publish_content"""),
 ('tr["final"]=result["state"]',"""tr["final"]=result["state"]
            import ctypes
            io=(ctypes.c_ulonglong*6)()
            ctypes.windll.kernel32.GetProcessIoCounters(ctypes.c_void_p(-1),ctypes.byref(io))
            tr['io_end']=list(io)
            tr['ram']=ram()
            tr['writer']=getattr(self,'_last_writer_metrics',None)"""),
 ('request = _JsonHandler._ultra_chat_request',"""import ctypes
        def ram():
            data=(ctypes.c_size_t*16)()
            data[0]=ctypes.sizeof(data)
            if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(data),ctypes.sizeof(data)):return data[2]
        request = _JsonHandler._ultra_chat_request"""),
 ('rows.append(tr)',"""io=(ctypes.c_ulonglong*6)()
                ctypes.windll.kernel32.GetProcessIoCounters(ctypes.c_void_p(-1),ctypes.byref(io))
                tr['io_start']=list(io)
                rows.append(tr)"""),
 ('print(job.stdout.decode',"""if job.returncode:print(job.stderr.decode('utf8','replace')[-350:])
        print(job.stdout.decode"""),
])
adapt('measure.cjs',[
 ('p=window.probe={ms,start,posts:0,gets:[],lengths:[]}', 'p=window.probe={ms,start,posts:0,gets:[],lengths:[],changes:[],maxCards:0,longFrames:0}'),
 ('const all=[...box', """const t=performance.now()-start;
    if(p.last&&t-p.last>50)p.longFrames++;
    p.last=t;p.maxCards=Math.max(p.maxCards,el('#chatHistory').querySelectorAll('[data-message]').length);
    p.heap=performance.memory.usedJSHeapSize;
    const all=[...box"""),
 ('p.lengths.push(text.textContent.length);','{p.lengths.push(text.textContent.length);p.changes.push(t)}'),
 ('const rows=[...el(\'#chatHistory\').children].map(n=>n.dataset.message);',"""const rows=[...el('#chatHistory').querySelectorAll('[data-message]')].map(n=>n.dataset.message);"""),
 ('if(c.gate)await shot(\'final\');',"""if(c.i===0)await shot('final');"""),
])

