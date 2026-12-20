"""Read-only pins, reference census and negative controls. Run in an isolated source tree."""
import ast
import json
from pathlib import Path
import sys
import test_rt002_s1_routes as s1
import test_rt002_s2_budget_policy as s2

base = Path.cwd().parent / 'base'
assert base.is_dir() and __debug__
modules = ['gigachat_runtime', 'web_alarm.ordinary_provider','web_alarm.ordinary_chat_bridge',
           'web_alarm.turn_service','web_alarm.ultra_chat','web_alarm.chat_sidebar',
           'web_alarm.cloudru_transport','ordinary_chat_service','web_alarm.standard_live','web_alarm.chat_sidebar','web_alarm.model_cards']
result = {}
for name in modules:
    f=Path(name.replace('.','/')+'.py')
    old,tree = (ast.parse(p.read_text('utf-8-sig')) for p in (base/f,f))
    def emit(section,key,a,b):
        if a!=b:
            result.setdefault(section, {})[key] = [a,b]
    if name in s2.OFFLINE_ADMISSION_GATES:
        emit('policy_gates', name,s2.OFFLINE_ADMISSION_GATES[name],s1._ast_hash(tree))
    if f.name in s1.RECON_PINS:
        nodes=dict(s1._owners(tree))
        nodes.update({n.name:n for n in tree.body if isinstance(n,ast.ClassDef)})
        nodes.update({t.id:n for n in tree.body if isinstance(n,ast.Assign) for t in n.targets if isinstance(t,ast.Name)})
        for k,h in s1.RECON_PINS[f.name].items():
            emit('pins',f.name+':'+k,h,s1._ast_hash(nodes[k]))
        if f.name in s1.RECON_REFERENCES:emit('references',f.name,s1.RECON_REFERENCES[f.name],s1._recon_reference_digest(tree,f.name))
        for tag,t in [('before',old),('after',tree)]:
            print('REFERENCES',f.name,tag,json.dumps([[n.lineno,ast.unparse(n)[:120]]
                        for n in s1._recon_reference_nodes(t,f.name)],ensure_ascii=False))
print('DIFF',json.dumps(result,sort_keys=True))
if 'red' in sys.argv:
    assert result
    sys.exit(0)
assert not result
sources,packages=s2.policy_isolation_sources()
for name in modules:
    if name not in s2.OFFLINE_ADMISSION_GATES:continue
    original=sources[name]
    mutant=original+'\nUNREVIEWED = True\n'
    issues=s2.policy_import_audit({**sources,name:mutant},packages=packages,required_entrypoints=s2.POLICY_ENTRYPOINTS)['issues']
    assert (name,0,'OFFLINE_ADMISSION_GATE_CHANGED') in issues
    print('REJECTED policy',name)
for f,keys in [('turn_service.py',['TurnService._verify_offline_binding']),
               ('cloudru_transport.py',['CloudRuTransport','prepare','stream_response']),
               ('gigachat_runtime.py',['ModelContract','ProviderSession','RealGigaChatTransport']),
               ('ordinary_chat_bridge.py',['OrdinaryCoreAdapter','_UsageCapture'])]:
    path=Path(f) if f=='gigachat_runtime.py' else Path('web_alarm')/f
    for key in keys:
        tree=ast.parse(path.read_text('utf8'))
        nodes=dict(s1._owners(tree))
        nodes.update({n.name:n for n in tree.body if isinstance(n,ast.ClassDef)})
        nodes[key].body.append(ast.Pass())
        issues=s1._reconciliation(f,tree)[2]
        assert any(row[1:] == ('changed reconciliation AST',key) for row in issues),issues
        print('REJECTED symbol',f,key)
    tree=ast.parse(path.read_text('utf8')+'\nfrom model_registry import CLOUDRU_BASE_URL as UnreviewedEndpoint\n')
    assert s1._recon_reference_digest(tree,f)!=s1.RECON_REFERENCES[f]
    print('REJECTED caller',f)



