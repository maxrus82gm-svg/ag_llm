"""Read-only comparison against the real S1/S2 selectors, or in-memory negative controls."""
import ast
import json
from pathlib import Path
import sys
import test_rt002_s1_routes as s1
import test_rt002_s2_budget_policy as s2

assert __debug__
pins = {'gigachat_runtime': ['ProviderSession','RealGigaChatTransport'],
        'web_alarm.ordinary_chat_bridge': ['OrdinaryCoreAdapter','_UsageCapture'],
        'web_alarm.cloudru_transport': ['CloudRuTransport','WireRequest','prepare','verify','bound_model','stream_response'],
        'web_alarm.turn_service': ['TurnService._verify_offline_binding'],
        'web_alarm.ordinary_provider':[], 'web_alarm.ultra_chat':[]}
report = {}
for module, names in pins.items():
    path = Path(module.replace('.','/')+'.py')
    tree = ast.parse(path.read_text('utf-8-sig'))
    check = report[module] = {'policy':s1._ast_hash(tree), 'expected_policy':s2.OFFLINE_ADMISSION_GATES[module],
                              'pins':{}, 'effective':{}, 'json':{}}
    if names:
        nodes = dict(s1._owners(tree))
        nodes.update({n.name:n for n in tree.body if isinstance(n,ast.ClassDef)})
        for key in names:
            check['pins'][key] = s1._ast_hash(nodes[key])
            check['effective'][key] = s1.RECON_PINS[path.name][key]
            check['json'][key] = s1._MVP_RECON['pins'][path.name][key]
        check['references'] = s1._recon_reference_digest(tree,path.name)
        check['expected_references'] = s1.RECON_REFERENCES[path.name]
        check['issues'] = s1._reconciliation(path.name,tree)[2]
        check['references_at'] = [(n.lineno,ast.unparse(n)[:120]) for n in s1._recon_reference_nodes(tree,path.name)]
    check['drift'] = check['policy']!=check['expected_policy'] or bool(check.get('issues'))
print('AST',json.dumps(report,ensure_ascii=False),flush=True)
if 'drift' in sys.argv:
    assert any(r['drift'] for r in report.values())
else:
    for r in report.values():
        assert not r['drift'] and r['pins']==r['json']==r['effective']
print('AST compare complete')

if 'controls' in sys.argv:
    sources,packages=s2.policy_isolation_sources()
    changes=[
      ('gigachat_runtime', 'or body.get(\'stream\') is not stream','or False', 'ProviderSession'),
      ('gigachat_runtime', 'admission.check(wire, self, physical=True)','pass','RealGigaChatTransport'),
      ('web_alarm.ordinary_chat_bridge', 'wire = self.adapter.wire(prepared)','wire = b""','_UsageCapture'),
      ('web_alarm.ordinary_chat_bridge', "payload = {**payload, 'stream': True}","payload = {**payload, 'stream': False}",'OrdinaryCoreAdapter'),
      ('web_alarm.cloudru_transport', 'if matched == len(key):','if False:', 'stream_response'),
      ('web_alarm.turn_service','if not (self.used and self.dispatched):','if False:',None),
      ('web_alarm.ordinary_provider', "if self._factory._fixture is None and not local:",'if False:',None),
      ('web_alarm.ultra_chat', 'and view.get("diagnostic_code") == "provider_http_429"', 'and True', None)]
    for name,before,after,owner in changes:
        orig=sources[name]
        assert orig.count(before)==1,(name,before)
        bad=orig.replace(before,after)
        if owner:
            issues=s1._reconciliation(name.split('.')[-1]+'.py',ast.parse(bad))[2]
            assert any(row[1:] == ('changed reconciliation AST',owner) for row in issues),issues
        issues=s2.policy_import_audit({**sources,name:bad},packages=packages,required_entrypoints=s2.POLICY_ENTRYPOINTS)['issues']
        assert (name,0,'OFFLINE_ADMISSION_GATE_CHANGED') in issues
        print('REJECTED',name,owner or 'S2 only',before,flush=True)
    print('PASS 8 in-memory negative controls')
