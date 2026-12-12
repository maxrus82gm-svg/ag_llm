"""Make a disposable venv for the unchanged physical TEST launcher in layout a."""
from pathlib import Path
import sys,venv
a=Path(sys.argv[1]).resolve()
assert a.is_relative_to((Path.cwd()/'reports/_local').resolve()) and a.name=='a'
assert (a/'Start_WebAlarm_Test.cmd').is_file() and not (a/'.venv').exists()
venv.EnvBuilder(with_pip=False).create(a/'.venv')
packages=Path(sys.prefix)/'Lib/site-packages'
assert packages.is_dir()
(a/'.venv/Lib/site-packages/task_deps.pth').write_text('import site; site.addsitedir('+repr(str(packages))+')\n',encoding='utf8')
