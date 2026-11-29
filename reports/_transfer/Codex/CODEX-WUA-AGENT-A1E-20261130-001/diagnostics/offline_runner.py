import os, sys
from pathlib import Path
ROOT=Path(r'M:/GitHub/ag_llm/_ultra_agent_test/AG0006_INTEGRATION')
RUNTIME=Path(__file__).resolve().parent/'runtime'
RUNTIME.mkdir(parents=True,exist_ok=True)
for key in ('TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA'):
 os.environ[key]=str(RUNTIME)
for key in list(os.environ):
 if key.startswith('GIGACHAT_'): os.environ.pop(key)
sys.path.insert(0,str(ROOT))
os.chdir(ROOT)
sys.stdout.reconfigure(encoding='utf-8');sys.stderr.reconfigure(encoding='utf-8')
def guard(event,args):
 if event=='socket.connect':
  address=args[1]
  if not isinstance(address,tuple) or address[0] not in ('127.0.0.1','::1','localhost'):
   raise RuntimeError('OFFLINE network denied')
 if event=='subprocess.Popen':
  command=str(args[0]).lower()
  if command.endswith(('git.exe','git','gh.exe','gh')): raise RuntimeError('Git subprocess denied in tests')
sys.addaudithook(guard)
import unittest
suite=unittest.defaultTestLoader.loadTestsFromNames(sys.argv[1:])
result=unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(not result.wasSuccessful())
