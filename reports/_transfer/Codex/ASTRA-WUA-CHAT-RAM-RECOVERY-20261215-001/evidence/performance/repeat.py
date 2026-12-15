from pathlib import Path
src=Path(__file__).parent
out=src/'repeat'
out.mkdir(exist_ok=True)
for name in ['run_edge.py','measure.py','measure.cjs']:
    s=(src/name).read_text('utf8')
    if name=='run_edge.py':
        s=s.replace('here.parents[1].name','here.parents[2].name')
    if name=='measure.cjs':
        s=s.replace('if(data?.idempotency_key){',"""if(data?.idempotency_key){
       if(data.confirmed_bytes!=null||data.answer){
          (p.acks??=[]).push([performance.now()-start,data.confirmed_bytes??new TextEncoder().encode(data.answer).length]);
       }""")
        s=s.replace('p.changes.push(t)','p.changes.push(t);(p.sizes??=[]).push(new TextEncoder().encode(text.textContent).length)')
    if name=='measure.py':
        s=s.replace('tr=row()\n            stamp(tr,\'submit\')',"""tr=row()
            stamp(tr,'submit')""")
        s=s.replace('timed(service,"_chat_context","context")',"""timed(service,"_chat_context","context")
        timed(service,"_writable_workspace","access")
        timed(service,"chat_model","select")
        timed(OrdinaryCoreAdapter,"wire","serialize")
        timed(T,"_verify_offline_binding","binding")
        timed(T,"_execute","execute")
        timed(T,"_execute_bound","execution_lock")""")
        s=s.replace("if a[-1].strip():record('publish')","""if a[-1].strip():
                record('publish')
                tr=row()
                item=getattr(self,'_draft',None)
                if item and item.process:
                    mem=(ctypes.c_size_t*16)()
                    mem[0]=ctypes.sizeof(mem)
                    if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(item.process._handle)),ctypes.byref(mem),ctypes.sizeof(mem)):
                        tr['child_rss']=max(tr.get('child_rss',0),mem[2])""")
    (out/name).write_text(s,'utf8',newline='\n')
