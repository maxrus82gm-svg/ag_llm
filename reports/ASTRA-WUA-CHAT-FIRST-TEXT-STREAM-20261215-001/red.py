"""Reproduce the product failures on H84, using only two added sets of tests."""
import json
import hashlib
from pathlib import Path
import subprocess
import sys

repo=Path.cwd()
here=Path(__file__).resolve().parent
box=Path(sys.argv[1]).resolve()
assert __debug__ and box.parent==(repo/'reports/_local').resolve()
base,copy=box/'restored',box/'red'
copy.mkdir()
refs=json.loads((here.parent/'ASTRA-WUA-CHAT-LOOKUP-NETWORK-20261215-001/sources.json').read_bytes())['files']
new=json.loads((here/'sources.json').read_bytes())['files']
js='test_web_alarm_ultra_chat_ui.js'
py='test_web_alarm_ordinary_application.py'
for name,ref in refs.items():
    expected=new[name] if name in (js,py) else ref
    source=box/'final' if name in (js,py) else base
    data=(source/name).read_bytes()
    assert hashlib.sha256(data).hexdigest()==expected['bytes_sha256']
    (copy/name).parent.mkdir(exist_ok=True,parents=True)
    (copy/name).write_bytes(data)
runner=here.parent/'ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers/run.py'
for label,mode,selectors in (
    ('redNode','js',['--test-name-pattern=H85',js]),
    ('redPython','tests',['test_web_alarm_ordinary_application.FirstTextStreamTests','test_web_alarm_ordinary_application.CloudFirstTextTests'])):
    code=subprocess.run([sys.executable,'-B','-X','utf8',str(runner),str(box),label,'red',mode,*selectors]).returncode
    result=(box/'logs'/(label+'.txt')).read_text('utf8')
    assert code==1 and ('# tests 8' in result if mode=='js' else 'Ran 8 tests' in result)
    if mode=='js':
        assert 'not ok 1 - H85 PROTOCOL_TEST' in result and 'not ok 4 - H85 confirmed 429' in result
    else:
        assert 'False is not True' in result and 'test_direct_non_json_429' in result and 'OFFLINE_NETWORK_DENIALS=0' in result
print('RED H84 both expected failures captured.')
