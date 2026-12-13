"""Replay the three historical UI consumers against the original isolated HTTP observations."""
from pathlib import Path
import sys
import hashlib
import json
import subprocess
import shutil

repo=Path.cwd()
here=Path(__file__).resolve().parent
box=Path(sys.argv[1]).resolve()
assert __debug__ and box.parent==(repo/'reports/_local').resolve()
prev,green=[Path(str(box)+'_'+s) for s in ('prior','green')]
dst=Path(str(box)+'_cross')
runner=here.parent/"ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers/run.py"
pin=json.loads((here/'sources.json').read_bytes())
dst.mkdir()
tree=dst/"dev"
refs=json.loads((here/"evidence/fixture_pins.json").read_bytes())

def verify(path,h):
    assert hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h

for f,v in pin['files'].items():
    (tree/f).parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(repo/f,tree/f)
    verify(tree/f,v["lf_sha256"])
for path,h in refs.items():
    leaf=Path(path).name.removesuffix('.txt')
    if leaf in ("repeat.cjs","ui.cjs","reopen79.cjs","two.cjs"):
        file=(dst/leaf if leaf!="two.cjs" else tree/path)
        file.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(repo/path,file)
        verify(file,h)
for source,log in ((prev,"h78-loop"),(green,"green-projection79")):
    assert json.loads((source/"logs"/(log+".json")).read_bytes())["exit"]==0
    (dst/'logs').mkdir(exist_ok=True)
    shutil.copyfile(source/"logs"/(log+".txt"),dst/"logs"/(log+".txt"))
for label,args in (("final-h77",["../repeat.cjs"]),("final-h78-ui",["../ui.cjs","../logs/h78-loop.txt"]),
                   ("final-reopen79",["../reopen79.cjs","../logs/green-projection79.txt"])):
    subprocess.run([sys.executable,"-B","-X","utf8",runner,dst,label,"dev","direct","-c",
        "import subprocess,sys;sys.exit(subprocess.call(%r))" % ["node",*args]],check=True)
for f,v in pin['files'].items():
    verify(tree/f,v["lf_sha256"])
print('PASS UI replay',pin['source_sha256'])
