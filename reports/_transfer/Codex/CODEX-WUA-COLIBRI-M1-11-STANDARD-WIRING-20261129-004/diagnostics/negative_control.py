"""Expected RED: remove the server-side missing-grant refusal in memory."""
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from web_alarm.ordinary_provider import StandardColibriGrants
from test_web_alarm_colibri_standard_wiring import StandardWiringTests

TASK='CODEX-WUA-COLIBRI-M1-11-STANDARD-WIRING-20261129-004'
LOG=ROOT/'reports'/'_local'/TASK/'negative_control.log'
target='tgt_'+hashlib.sha256(json.dumps(['a'*32,'mgr1','slot-1','key-1'],
    separators=(',',':')).encode()).hexdigest()
grant=('a'*32,'b'*32,target,'1'*32,float('inf'),False)

def bypass(self,workspace_id,chat_id,f=None,*,consume=False):
    return grant

suite=unittest.defaultTestLoader.loadTestsFromName(
    'test_web_alarm_colibri_standard_wiring.StandardWiringTests.test_one_standard_turn_one_post_one_history_and_reopen')
LOG.parent.mkdir(parents=True,exist_ok=True)
with LOG.open('w',encoding='utf-8') as stream,patch.object(StandardColibriGrants,'check',bypass):
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    stream.write(f'EXPECTED_RED={len(result.failures)==1 and not result.errors}\n')
print(f'expected_red={len(result.failures)==1 and not result.errors} log={LOG.relative_to(ROOT)}')
raise SystemExit(0 if len(result.failures)==1 and not result.errors else 1)
