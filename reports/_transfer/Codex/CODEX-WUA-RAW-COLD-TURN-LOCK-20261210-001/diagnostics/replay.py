"""One recorded OFFLINE case, on a fresh layout created by prepare.py."""
from pathlib import Path
import json,sys,subprocess
here=Path(__file__).resolve().parent
scratch,group,name=sys.argv[1:]
assert group in ('before-ssd','before-hdd','after-ssd','after-hdd') and name.replace('-','').isalnum()
item=json.loads((here.parent/'evidence'/group/(name+'.json')).read_text(encoding='utf8'))
assert name==item['label'] and not name.startswith('neg-') and item['layout'] in ('s','g','m','r','a')
cmd=[sys.executable,'-B','-X','utf8',str(here/'run.py'),scratch,name,item['layout'],item['kind'],*item['args']]
code=subprocess.run(cmd).returncode
print('observed exit',code,'original exit',item['exit'])
sys.exit(code)
