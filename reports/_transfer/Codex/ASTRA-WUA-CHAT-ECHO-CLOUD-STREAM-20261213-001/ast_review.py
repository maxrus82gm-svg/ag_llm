"""Read-only comparison or negative controls. Run via offline_runner from a frozen tree."""
import ast
import json
import sys
from pathlib import Path
import test_rt002_s1_routes as s1
import test_rt002_s2_budget_policy as s2

assert __debug__
report = {}
negative = 'controls' in sys.argv
for name in ('cloudru_transport', 'turn_service'):
    file = name + '.py'
    dotted = 'web_alarm.'+name
    source = (Path('web_alarm')/file).read_text('utf8')
    tree = ast.parse(source)
    entry = report[name] = dict(policy=s1._ast_hash(tree), issues=s1._reconciliation(file, tree)[2])
    if name == 'cloudru_transport':
        nodes = {v.name:v for v in tree.body if hasattr(v,'name')}
        entry['pins'] = {k:s1._ast_hash(nodes[k]) for k in ('CloudRuTransport','stream_response')}
        entry['references'] = s1._recon_reference_digest(tree,file)
        entry['sensitive'] = [dict(line=n.lineno, node=ast.unparse(n)) for n in s1._recon_reference_nodes(tree, file)]
        entry['other_pins'] = {k:s1._ast_hash(nodes[k]) for k in ('WireRequest','prepare','verify','bound_model')}
    if negative:
        assert not entry['issues'] and s2.OFFLINE_ADMISSION_GATES[dotted]==entry['policy']
print('AST',json.dumps(report,ensure_ascii=False),flush=True)
if negative:
    sources,packages=s2.policy_isolation_sources()
    for name,before,after in (
        ('cloudru_transport','expected=prepared.model.provider_model_id','expected=WIRE_MODEL'),
        ('cloudru_transport','if matched == len(key):','if False:'),
        ('cloudru_transport','guard.check(wire, self, physical=True)','pass'),
        ('turn_service',"and not turn['cancel_requested'] and terminal is None:",'and terminal is None:'),
        ('turn_service',"if not (self.used and self.dispatched):",'if False:')):
        module='web_alarm.'+name
        original=sources[module]
        assert original.count(before)==1
        changed=original.replace(before,after)
        s1_errors=s1._reconciliation(name+'.py',ast.parse(changed))[2]
        if name=='cloudru_transport':
            assert any(row[1]=='changed reconciliation AST' for row in s1_errors)
        issues=s2.policy_import_audit({**sources,module:changed},packages=packages,required_entrypoints=s2.POLICY_ENTRYPOINTS)['issues']
        assert (module,0,'OFFLINE_ADMISSION_GATE_CHANGED') in issues
        print("REJECTED",module,before, s1_errors, "OFFLINE_ADMISSION_GATE_CHANGED",flush=True)
    print("PASS 5 independent in-memory mutations")
