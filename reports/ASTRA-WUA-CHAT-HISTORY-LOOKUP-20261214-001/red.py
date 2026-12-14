"""Replay all added Node cases on the restored H82 application. No source edits in the checkout."""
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
refs = json.loads((here.parent/'ASTRA-WUA-CHAT-ECHO-PAGINATION-20261214-001/sources.json').read_bytes())['files']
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
cmd = [sys.executable,'-B','-X','utf8',str(runner),str(box),'redReplay','red','js','--test-name-pattern=H83',test]
receipt = subprocess.run(cmd)
log = (box/'logs/redReplay.txt').read_text('utf8')
assert receipt.returncode==1 and '# tests 15' in log and '# fail 12' in log and '# pass 3' in log
assert set(re.findall(r"^not ok (\d+) - H83 ",log,re.M))==set('1 2 3 4 5 6 8 9 10 12 14 15'.split())
rows=re.findall(r'^# H83 before manual refresh (\d+) (.+)$',log,re.M)
assert [n for n,_ in rows]==['404','503']
for _,value in rows:
    fact=json.loads(value)
    assert fact==dict(oldVisible=0,older=False,title='Загружаем историю…',draft=True,locked=True,pending=True,posts=1)
print('EXPECTED RED verified, both F5 scenarios failed on H82 before refresh.')
