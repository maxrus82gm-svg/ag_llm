"""Use archived source bytes exported from the pinned baseline, current tests."""
import sys,runpy,web_alarm
from pathlib import Path
web_alarm.__path__.insert(0,str(Path(sys.argv.pop(1)).resolve()))
sys.argv.pop(0)
runpy.run_path(sys.argv[0],run_name='__main__')
