"""Start with the exact rollback tree. Apply only the two additions required to demonstrate the initial failures."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys

repo=Path.cwd()
here=Path(__file__).resolve().parent
box=Path(sys.argv[1]).resolve()
assert __debug__ and box.parent==(repo/'reports/_local').resolve()
base=box/'restored'
copy=box/'dev'
copy.mkdir()
refs=json.loads((here.parent/'ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001/sources.json').read_bytes())['files']
for f,ref in refs.items():
    data=(base/f).read_bytes()
    assert hashlib.sha256(data).hexdigest()==ref['bytes_sha256']
    (copy/f).parent.mkdir(exist_ok=True,parents=True)
    (copy/f).write_bytes(data)
runner=here.parent/"ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers/run.py"
receipts=json.loads((here/'evidence/runs.json').read_bytes())['entries']
for tag,file,append in [('redUI','test_web_alarm_ultra_chat_ui.js','ui-regressions.js.txt'),
                         ('redStream','test_web_alarm_ordinary_application.py','stream-regressions.py.txt')]:
    target=copy/file
    raw=target.read_bytes()
    added=(here/'evidence/early'/append).read_bytes().replace(b'\r\n',b'\n')
    if b'\r\n' in raw:
        added=added.replace(b'\n',b'\r\n')
    anchor=b'    def test_cloudru_stream_standard_turn_reopen_and_ledger(self):'
    if tag=='redStream':
        assert raw.count(anchor)==1
    target.write_bytes(raw+added if tag=='redUI' else raw.replace(anchor,added+anchor))
    row=receipts[tag]
    result=subprocess.run([sys.executable,'-B','-X','utf8',runner,box,tag,'dev',row['kind'],*row['args']])
    log=(box/'logs'/(tag+'.txt')).read_text('utf8')
    assert result.returncode==1
    if tag=='redUI':
        assert '# pass 90' in log and '# fail 4' in log
    else:
        assert "None != 'Начало 🌱'" in log and "unexpected keyword argument 'progress'" in log
    print(tag,"expected RED reproduced")
