"""Second stage of audit.py. Use via offline_runner in replay.py's final/ directory."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import test_rt002_s1_routes as s1
import test_rt002_s2_budget_policy as s2

root=Path.cwd()
old=root.parent/'integrated'
turn='web_alarm/turn_service.py'
test='test_web_alarm_ordinary_application.py'
guard='rt002_multimodel_reconciliation.json'
module='web_alarm.turn_service'
assert __debug__ and root==s1.ROOT.resolve()

def parse(folder, file):
    return ast.parse((folder/file).read_bytes())

def methods(tree, name):
    cls,=[node for node in tree.body if isinstance(node,ast.ClassDef) and node.name==name]
    return {f.name:f for f in cls.body if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef))}

def tests(tree):
    return [(n.name,fn,s1._ast_hash(v)) for n in tree.body if isinstance(n,ast.ClassDef)
            for fn,v in methods(tree,n.name).items() if fn.startswith('test_')]

before,after=(parse(folder,turn) for folder in (old,root))
left,right=(methods(t,'TurnService') for t in (before,after))
changed=[k for k in left if s1._ast_hash(left[k])!=s1._ast_hash(right[k])]
assert left.keys()==right.keys() and changed==['_ordinary_terminal']
control,candidate=(json.loads((folder/guard).read_bytes()) for folder in (old,root))
previous=s1._ast_hash(before)
current=s1._ast_hash(after)
assert previous==control['policy_gates'][module] and previous!=current
control['policy_gates'][module]=current
assert candidate==control and not s1._reconciliation('turn_service.py',after)[2]
# Removing only the new exception translation must restore the entire previous module.
restored=copy.deepcopy(after)
body=methods(restored,'TurnService')['_ordinary_terminal'].body
i,=[i for i,n in enumerate(body) if isinstance(n,ast.Try)]
block=body[i]
handler,=block.handlers
assert not block.orelse and not block.finalbody and len(block.body)==1
assert ast.unparse(handler.type)=='chat.PreSendDenied'
assert ast.unparse(handler.body[0].test)=="exc.code != 'ordinary_binding_changed'"
assert len(handler.body)==2 and isinstance(handler.body[0].body[0],ast.Raise)
assert handler.body[0].body[0].exc is None and not handler.body[0].orelse
assert isinstance(handler.body[1],ast.Raise) and ast.unparse(handler.body[1].exc.func)=='UltraChatError'
assert [ast.literal_eval(a) for a in handler.body[1].exc.args[:2]]==[409,'ordinary_binding_changed']
body[i:i+1]=block.body
assert ast.dump(restored)==ast.dump(before)

t0,t1=(parse(folder,test) for folder in (old,root))
a,b=tests(t0),tests(t1)
assert len(a)==40 and len(b)==41 and set(a)<=set(b)
new,=set(b)-set(a)
assert new[:2]==('OrdinaryTerminalBindingTests','test_changed_binding_after_sent_keeps_liability_and_reopens_unknown')
t1.body=[n for n in t1.body if getattr(n,'name',None)!=new[0]]
assert ast.dump(t1)==ast.dump(t0)

sources,packages=s2.policy_isolation_sources()
def check(data):
    return s2.policy_import_audit(data,packages=packages,required_entrypoints=s2.POLICY_ENTRYPOINTS)

baseline=check(sources)
assert not baseline['issues']
graph=hashlib.sha256(json.dumps(baseline['graph'],sort_keys=True).encode()).hexdigest()
assert graph=='4b1f35b9dd42967144c159dc2c9a462c70943b1479ae51e944048e4324cc22fa'
rejected=[]
for fn in ('_session','_ordinary_terminal'):
    mutant=copy.deepcopy(after)
    methods(mutant,'TurnService')[fn].body.append(ast.Pass())
    data={**sources,module:ast.unparse(ast.fix_missing_locations(mutant))}
    issues=check(data)['issues']
    assert [v for v in issues if v[2]=='OFFLINE_ADMISSION_GATE_CHANGED']==[(module,0,'OFFLINE_ADMISSION_GATE_CHANGED')]
    rejected.append(fn)
print(json.dumps(dict(old=previous,current=current,changed=changed,restored_ast_equal=True,
                      prior_tests_preserved=len(a),new_test=new,denials=rejected,graph_sha256=graph),indent=2))
