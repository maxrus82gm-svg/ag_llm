"""Each mutant lives only in disposable x. Check both exit status and the cause."""
from pathlib import Path
import json, hashlib, subprocess, sys
scratch=Path(sys.argv[1]).resolve()
assert scratch.is_relative_to((Path.cwd()/'reports/_local').resolve())
here=Path(__file__).resolve().parent
core='context_storage.py'
turn='web_alarm/turn_service.py'
suite='test_web_alarm_ultra_chat_turn_service.TurnTests.test_'
stmt='        prepared = _prefetch_raw_positions(root, expected_id, chat_id)'
again='                answer = self._imitate()'
cases=[
 ('lock',core,stmt,'        with _existing_workspace_writer(root, expected_id):\n    '+stmt,
  suite+'cold_turn_allows_other_process_to_publish_before_read_resumes','peer observed occupied Workspace byte lock'),
 ('stale',core,'if prefetch and prior is not None and prior[0][0] == hint:',
  'if prior is not None and prior[0][0] == hint:',
  'test_ultra_chat_storage.PublicationOrderTests.test_duplicate_import_after_preparation_refuses_before_reserving','StorageWriteError not raised'),
 ('dispatch',turn,again,again+'\n'+again,suite+'assistant_recovery_prepares_again_without_dispatch_after_reserve','([2], 2)'),
 ('evict',core,'if prepared is not None and prepared.key == key:', 'if False:',
  suite+'eviction_and_changed_raw_between_preparation_and_acceptance','eviction caused a cold locked read'),
 ('agent','web_alarm/agent_loop.py',', publish=state == "SUCCEEDED"', '',
  'test_web_alarm_agent_chat.AgentChatTests.test_agent_terminal_recovers_after_raw_publication_without_reexecution','False, True, False'),
]
digest=lambda b:hashlib.sha256(b).hexdigest()
for name,path,old,new,selector,reason in cases:
    if sys.argv[2:] and name not in sys.argv[2:]:continue
    dest=scratch/'x'/path
    src=scratch/'g'/path
    data=dest.read_bytes()
    assert data==src.read_bytes() and not dest.samefile(src)
    before=data.decode().replace('\r\n','\n')
    assert before.count(old)==1
    mutant=before.replace(old,new).replace('\n','\r\n' if b'\r\n' in data else '\n').encode()
    key='neg-'+name
    try:
        dest.write_bytes(mutant)
        rc=subprocess.run([sys.executable,'-B','-X','utf8',str(here/'run.py'),str(scratch),key,'x','tests',selector]).returncode
        log=(scratch/'logs'/(key+'.txt')).read_text(encoding='utf8')
        assert rc==1 and 'FAIL:' in log and 'AssertionError' in log and reason in log, log[-900:]
    finally:
        dest.write_bytes(data)
        assert dest.read_bytes()==src.read_bytes()
    record=dict(path=path,before=digest(data),mutant=digest(mutant),restored=digest(dest.read_bytes()),selector=selector,reason=reason)
    (scratch/'logs'/(key+'.mutation.json')).write_text(json.dumps(record,indent=2),encoding='utf8')
