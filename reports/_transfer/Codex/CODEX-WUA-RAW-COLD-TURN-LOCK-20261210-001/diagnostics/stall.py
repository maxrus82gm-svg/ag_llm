"""Controlled cold phase. Hold the payload read until an independent writer finishes or hits its native timeout."""
from pathlib import Path
from unittest.mock import patch
import tempfile,sys,json,subprocess
import context_storage as cs
from web_alarm.turn_service import TurnService
runner='reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'

def seed(root,ch,n,auto):
    sample=cs.append_raw_message(root,ch,'user','x'*128)
    folder=Path(sample.pop('path')).parent
    for i in range(2,n+1):
        mid='msg_'+format(i,'032x')
        (folder/(mid+'.json')).write_bytes(cs._json_bytes(dict(sample,message_id=mid,raw_seq=i)))
    card=folder.parent/'metadata.json'
    meta=dict(json.loads(card.read_bytes()),raw_seq_reserved=n)
    if auto:meta['web_auto_title_pending']=True
    else:meta.pop('web_auto_title_pending',None)
    card.write_bytes(cs._json_bytes(meta))
    cs._raw_scans.clear()  # synthetic fixture only, discard even the empty seed observation
    return sum(a.stat().st_size for a in folder.glob('*.json'))

n=int(sys.argv[1])
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    wid=cs.ensure_workspace_storage(root)['workspace_id']
    ch=cs.create_chat(root)['chat_id']
    other=cs.create_chat(root)['chat_id']
    seed(root,ch,n,False)
    service=TurnService(test_roots=[root])
    seen=[]
    read=cs._read_file_bounded
    def pause(anchor,parts,limit):
        if not seen and 'messages' in parts:
            held=bool(cs._held_writer_locks())
            child=subprocess.run([sys.executable,'-B','-X','utf8',runner,'script',
                str(Path(__file__).with_name('measure.py')),'peer',str(root),other],input='go\n',
                capture_output=True,text=True,timeout=50,check=True)
            observed=json.loads(child.stdout.splitlines()[-1])
            seen.append(dict(n=n,held=held,peer=observed,timeout=cs.WRITER_LOCK_TIMEOUT_SECONDS))
        return read(anchor,parts,limit)
    with patch.object(cs,'_read_file_bounded',pause):
        result=service.submit(root,wid,ch,dict(idempotency_key='1'*32,text='q',
            model_ref='local-test:v1',context_ref='empty:v1',config_ref='test-only:v1'))
    assert result['state']=='SUCCEEDED' and len(seen)==1
    print(json.dumps(seen[0]),flush=True)
    assert not seen[0]['held'] and seen[0]['peer']['state']=='committed'
