"""Run only on a fresh synthetic m copy. Restore each mutant even on a failed oracle."""
import hashlib, json, subprocess, sys
from pathlib import Path
base = Path(sys.argv[1]).resolve()
assert base.is_relative_to((Path.cwd()/'reports/_local').resolve())
here = Path(__file__).resolve().parent
core = 'context_storage.py'
suite = 'test_ultra_chat_storage.PublicationOrderTests.test_'
sort = 'messages.sort(key=_raw_order)'
old = 'messages.sort(key=lambda m: (m["created_at"], m["message_id"]))'
def replace(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a,b)
def late(s):
    reserve = '    _replace_verified(writer.anchor, chat_parts + ("metadata.json",), payload)\n    return updated'
    publish = '                _publish_new_file(writer.anchor, target_parts, _json_bytes(message))'
    return replace(replace(s,reserve,'    return updated'),publish,publish+
        '\n                _replace_verified(writer.anchor, chat_parts + ("metadata.json",), _json_bytes(metadata))')
def process_local(s):
    return replace(s,'    updated = {**metadata, "raw_seq_reserved": max(reserved, highest) + 1}',
        '    n = getattr(_reserve_raw_seq, "next", 1)\n    _reserve_raw_seq.next = n + 1\n    updated = {**metadata, "raw_seq_reserved": n}')
cases = [
 ('tk',core,lambda s:s.replace(sort,old,1),suite+'equal_and_backwards_clocks_reopen_and_replay'),
 ('bounded',core,lambda s:old.join(s.rsplit(sort,1)),
  'test_web_alarm_ultra_chat.DataTests.test_pages_keep_publication_order_when_a_new_raw_arrives'),
 ('title',core,lambda s:replace(s,'updated = {**metadata, "title": title}','updated = {**metadata, "title": title, "raw_seq_reserved": 0}'),
  suite+'reservation_survives_title_rename_rollback_import_and_restore'),
 ('duplicate',core,lambda s:replace(s,'positions[seq] > 1','False'),
  'test_ultra_chat_read.HistoryTests.test_all_ambiguous_numbers_excluded_before_paging'),
 ('rollback',core,lambda s:replace(s,'max(reserved, highest) + 1','reserved + 1'),
  suite+'import_preserving_name_size_and_mtime_cannot_reuse_a_number'),
 ('local',core,process_local,'test_ultra_chat_storage.ConcurrencyTests.test_publication_trace_matches_both_readers_across_processes'),
 ('late',core,late,suite+'death_on_each_side_of_reserve_then_after_publication'),
 ('stale',core,lambda s:replace(s,'prior[0] == stamp','True'),suite+'cold_read_releases_workspace_and_rechecks_import_before_reserve'),
 ('resend','web_alarm/turn_service.py',lambda s:replace(s,'answer = self._imitate()', 'self._imitate()\n                answer = self._imitate()'),
  'test_web_alarm_ultra_chat_turn_service.TurnTests.test_result_fsync_lost_ack_recovers_without_second_execution'),
]
for label,name,change,test in cases:
    if sys.argv[2:] and label not in sys.argv[2:]: continue
    path = base/'m'/name
    data = path.read_bytes()
    assert data == (base/'g'/name).read_bytes() and not path.samefile(base/'g'/name)
    edited = change(data.decode().replace('\r\n','\n'))
    if b'\r\n' in data: edited = edited.replace('\n','\r\n')
    assert edited.encode() != data
    key = 'neg-'+label
    try:
        path.write_bytes(edited.encode())
        result = subprocess.run([sys.executable,'-B','-X','utf8',str(here/'run.py'),str(base),key,'m','tests',test])
        log = (base/'logs'/(key+'.txt')).read_text(encoding='utf8')
        assert result.returncode == 1 and 'FAIL:' in log and 'AssertionError' in log, log[-800:]
        print(key, next(x for x in log.splitlines() if 'AssertionError:' in x)[:160],flush=True)
    finally:
        path.write_bytes(data)
        assert path.read_bytes() == data
    dig = lambda x: hashlib.sha256(x).hexdigest()
    (base/'logs'/(key+'.mutation.json')).write_text(json.dumps(dict(path=name,selector=test,
        original=dig(data),mutant=dig(edited.encode()),restored=dig(path.read_bytes())),indent=2),encoding='utf8')
