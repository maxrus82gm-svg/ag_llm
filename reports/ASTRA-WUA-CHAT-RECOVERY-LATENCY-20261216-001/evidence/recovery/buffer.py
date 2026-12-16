import json, tempfile
from pathlib import Path
from types import SimpleNamespace
from test_web_alarm_chat_recovery import Recovery
from web_alarm import chat_recovery_writer as rw
test=Recovery()
test.setUp()
try:
 assert test.root.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
 b=rw.Backlog()
 d=test.draft(interval_ms=50)
 d.publish('first 98')
 assert d.drain() and d.confirmed==8
 assert rw.recover(test.key)==('first 98','ok')
 b.remember(SimpleNamespace(key=test.key,parts=['first 98',' next 2'],confirmed=d.confirmed))
 for n in range(16):
  b.remember(SimpleNamespace(key=(*test.key[:-1],format(n+1,'064x')),parts=['other synthetic'],confirmed=0))
  if n in [14,15]:
   print('UNSAVED TURNS',n+2,'first',b.read(test.key),'global',b.unsaved(),'evicted',b.evicted)
finally:test.doCleanups()
