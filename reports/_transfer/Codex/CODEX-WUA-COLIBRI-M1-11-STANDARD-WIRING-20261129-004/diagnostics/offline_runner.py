"""Task-local isolated unittest runner; no external sockets or Git process."""
from contextlib import redirect_stderr, redirect_stdout
import ipaddress
import os
from pathlib import Path
import sys
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RUNTIME=HERE/'runtime'
TASK='CODEX-WUA-COLIBRI-M1-11-STANDARD-WIRING-20261129-004'
LOG=ROOT/'reports'/'_local'/TASK/(
    'new_tests.log' if os.environ.get('COLIBRI_WIRING_NEW_TESTS')=='1' else 'affected.log')
for name,folder in {'TEMP':'temp','TMP':'temp','TMPDIR':'temp',
                    'LOCALAPPDATA':'local','APPDATA':'app'}.items():
    path=RUNTIME/folder
    path.mkdir(parents=True,exist_ok=True)
    os.environ[name]=str(path)
for name in ('GIGACHAT_CREDENTIALS','GIGACHAT_SCOPE','GIGACHAT_ACCESS_TOKEN'):
    os.environ[name]=''
sys.path.insert(0,str(ROOT))

def guard(event,args):
    if event in ('socket.connect','socket.getaddrinfo'):
        host=args[1][0] if event=='socket.connect' else args[0]
        if host not in (None,'localhost'):
            try:allowed=ipaddress.ip_address(host).is_loopback
            except ValueError:allowed=False
            if not allowed:raise RuntimeError('OFFLINE external network refused')
    if event=='subprocess.Popen':
        command=args[1]
        value=' '.join(command) if isinstance(command,(list,tuple)) else str(command)
        if {Path(word.strip('"')).stem.lower() for word in value.split()} & {'git','gh'}:
            raise RuntimeError('Git/GitHub refused')

sys.addaudithook(guard)
LOG.parent.mkdir(parents=True,exist_ok=True)
with LOG.open('w',encoding='utf-8') as stream:
    with redirect_stdout(stream),redirect_stderr(stream):
        result=unittest.main(module=None,argv=[sys.argv[0],*sys.argv[1:]],
                             exit=False,verbosity=2).result
        stream.write(f'\nRESULT tests={result.testsRun} failures={len(result.failures)} '
                     f'errors={len(result.errors)} skipped={len(result.skipped)}\n')
print(f'tests={result.testsRun} failures={len(result.failures)} '
      f'errors={len(result.errors)} skipped={len(result.skipped)} log={LOG.relative_to(ROOT)}')
raise SystemExit(0 if result.wasSuccessful() else 1)
