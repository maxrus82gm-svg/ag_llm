"""Restore an imported file with preserved length, name and last-write time in a hot process."""
import context_storage as c,json,os,tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    ch=c.create_chat(root)['chat_id']
    first=c.append_raw_message(root,ch,'user','one')
    c.append_raw_message(root,ch,'assistant','two')
    f=Path(first['path'])
    st=f.stat()
    old=f.read_bytes()
    new=old.replace(b'"raw_seq": 1',b'"raw_seq": 3')
    assert old!=new and len(new)==len(old)
    f.write_bytes(new)
    os.utime(f,ns=(st.st_atime_ns,st.st_mtime_ns))
    print('same_mtime',st.st_mtime_ns==f.stat().st_mtime_ns,'same_ctime',st.st_ctime_ns==f.stat().st_ctime_ns)
    item=c.append_raw_message(root,ch,'user','three')
    print('assigned',item['raw_seq'],'expected',4)
    assert item['raw_seq']==4
