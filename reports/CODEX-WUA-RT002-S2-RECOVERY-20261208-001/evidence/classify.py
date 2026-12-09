import pathlib,json,hashlib,sys
s=pathlib.Path(__file__).resolve().parent; src=s/'src'
def one(path):
    a=list(path.rglob('result.json')); assert len(a)==1, a; return a[0]
red=one(s/'env'); green=one(s/'runs/s2-green')
old=json.loads(red.read_text(encoding='utf-8')); new=json.loads(green.read_text(encoding='utf-8'))
x=old['observations']['policy_import_isolation']; y=new['observations']['policy_import_isolation']
print('BASELINE_ISSUES',len(x['issues']),'PATHS',len(x['policy_paths']),'FINAL_ISSUES',len(y['issues']),'GRAPH_IDENTICAL',x['graph']==y['graph'])
assert x['graph']==y['graph'] and len(x['policy_paths'])==31 and not y['issues']
h=json.loads((s/'pin_history.json').read_text(encoding='utf-8'))
j=json.loads((src/'rt002_multimodel_reconciliation.json').read_text(encoding='utf-8'))
gates=j['policy_gates']; c=set(y['offline_capsules'])
classes=[]
for path in x['policy_paths']:
    cut=[(a,b) for a,b in zip(path,path[1:]) if a in gates and (b in c or b=='ultra_budget_policy' and a not in ('web_alarm.chat_sidebar','web_alarm.cloudru_transport'))]
    assert cut,path
    classes.append({'path':path,'cut_edge':list(cut[0])})
(s/'path_classification.json').write_text(json.dumps({'original_issue_count':len(x['issues']),'final_issue_count':len(y['issues']),'same_graph':True,'all_31_paths':classes,'baseline':x,'candidate':y},indent=2),encoding='utf-8')
from collections import Counter
print(Counter(' -> '.join(z['cut_edge']) for z in classes))
print('S1/S2',new['gate'],new['counts'],new['isolation_violations'])
