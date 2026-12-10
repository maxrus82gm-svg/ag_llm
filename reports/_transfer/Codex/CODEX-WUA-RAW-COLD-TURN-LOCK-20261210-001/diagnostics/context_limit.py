"""Trace one refused Ordinary submit without changing the loader, admission, or its limits."""
import json,sys,runpy
from pathlib import Path
from unittest.mock import patch
import context_storage as cs
seen=[]
scan=cs._scan_directory
def watch(anchor,parts,limit,*args,**kwargs):
    try:return scan(anchor,parts,limit,*args,**kwargs)
    except cs.StorageReadError as exc:
        if parts[-1]=='messages':
            count=len(list(anchor.path(parts).glob('*.json')))
            seen.append(dict(limit=limit,files=count,code=exc.code))
        raise
sys.argv[:]=[str(Path(__file__).with_name('measure.py')),'ordinary','1024']
with patch.object(cs,'_scan_directory',watch):
    runpy.run_path(sys.argv[0],run_name='__main__')
print(json.dumps(seen))
assert any(x['limit']==256 and x['files']==1024 for x in seen)
