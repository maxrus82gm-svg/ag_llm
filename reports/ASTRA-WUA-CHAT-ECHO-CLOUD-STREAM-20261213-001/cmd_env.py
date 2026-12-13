"""Provide the local dependency set to the stock TEST CMD in a disposable copy only."""
import hashlib
import json
from pathlib import Path
import sys
import venv

root=Path.cwd().resolve()
folder=Path(sys.argv[1]).resolve()
assert __debug__ and sys.platform=="win32" and sys.version_info[:2]==(3,12)
assert folder.parent.parent==(root/'reports/_local').resolve() and folder.name=='turn'
current=root/'.venv'
assert Path(sys.prefix).resolve()==current
lib=current/'Lib/site-packages'
assert lib.is_dir()
pin=json.loads((Path(__file__).parent/'sources.json').read_bytes())
def verify():
    for path,ref in pin["files"].items():
        assert hashlib.sha256((folder/path).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==ref["lf_sha256"]
verify()
target=folder/'.venv'
assert not target.exists()
venv.EnvBuilder(with_pip=False,symlinks=False).create(target)
with (target/'Lib/site-packages/installed_dependencies.pth').open('x',encoding='utf8') as f:
    f.write('import site; site.addsitedir('+repr(str(lib))+')\n')
verify()
print("Isolated TEST interpreter",sys.version_info[:3],hashlib.sha256((target/'Scripts/python.exe').read_bytes()).hexdigest())
