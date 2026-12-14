"""Replay all added Node cases on the restored H83 application. No source edits in the checkout."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

repo = Path.cwd()
here = Path(__file__).resolve().parent
box = Path(sys.argv[1]).resolve()
assert __debug__ and box.parent == (repo / 'reports/_local').resolve()
base, copy = box/'restored', box/'red'
copy.mkdir()
refs = json.loads((here.parent/'ASTRA-WUA-CHAT-HISTORY-LOOKUP-20261214-001/sources.json').read_bytes())['files']
new = json.loads((here/'sources.json').read_bytes())['files']
test = "test_web_alarm_ultra_chat_ui.js"
for name, ref in refs.items():
    expected = new[name] if name == test else ref
    source = box/'final' if name == test else base
    data = (source/name).read_bytes()
    assert hashlib.sha256(data).hexdigest() == expected['bytes_sha256']
    (copy/name).parent.mkdir(exist_ok=True, parents=True)
    (copy/name).write_bytes(data)
runner = here.parent/'ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers/run.py'
cmd = [sys.executable,'-B','-X','utf8',str(runner),str(box),'redReplay','red','js','--test-name-pattern=H84',test]
receipt = subprocess.run(cmd)
log = (box/'logs/redReplay.txt').read_text('utf8')
assert receipt.returncode==1 and '# tests 23' in log and '# fail 14' in log and '# pass 9' in log
assert set(re.findall(r"^not ok (\d+) - H84 ",log,re.M))==set('1 2 3 4 5 6 7 11 12 14 15 17 20 23'.split())
rows=re.findall(r'^# H84 (A[1-4]) (.+)$',log,re.M)
assert [n for n,_ in rows]==['A1','A2','A3','A4']
for tag,value in rows:
    facts=json.loads(value)
    assert [facts[t]['old'] for t in ('initial','manual','refresh')]==([50,50,50] if tag=='A4' else [0,0,50])
    assert all(facts[t]['posts']==[1,0] and facts[t]['pending'] and facts[t]['draft'] and facts[t]['locked'] for t in ('initial','manual','refresh'))
print('EXPECTED RED verified on the exact H83 application with H84 tests.')
