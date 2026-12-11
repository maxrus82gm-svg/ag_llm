"""Observe the existing S2 policy audit on original inputs and an inert AST control."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import test_rt002_s2_budget_policy as s2

root = Path.cwd()
old_path = Path(sys.argv[1])
expected_state = sys.argv[2]
assert expected_state in ('shipped', 'hypothesis')
module = 'web_alarm.turn_service'
sources, packages = s2.policy_isolation_sources()
old = old_path.read_text(encoding='utf-8-sig')
def fingerprint(text):
    return s2._sha256(ast.dump(ast.parse(text), include_attributes=False).encode('utf-8'))
def audit(texts):
    return s2.policy_import_audit(texts, packages=packages, required_entrypoints=s2.POLICY_ENTRYPOINTS)

original, observed = fingerprint(old), fingerprint(sources[module])
assert original == '4dd412b5bdb80a870b1f26f075d73323ec0de86d75c33272cfc188dada350f96'
assert observed == '89316971735b71034850a3bd0ab6eaafebf7ee40e6f708cd29816dc102db9585'
pinned = s2.OFFLINE_ADMISSION_GATES[module]
assert pinned == (original if expected_state == 'shipped' else observed)
current = audit(sources)
issues = [row[2] for row in current['issues']]
if expected_state == 'shipped':
    assert (module, 0, 'OFFLINE_ADMISSION_GATE_CHANGED') in current['issues']
    assert len(issues) == 32 and sum(i.startswith('PRODUCTION_REACHES_POLICY:') for i in issues) == 31
else:
    assert not issues

result = dict(label=expected_state, baseline_ast=original, observed_ast=observed, reference=pinned,
              source=hashlib.sha256(sources[module].encode()).hexdigest(),
              graph_sha256=s2._sha256(json.dumps(current['graph'], sort_keys=True).encode()),
              nodes=len(current['graph']), edges=sum(map(len,current['graph'].values())), issues=current['issues'])
if expected_state == 'hypothesis':
    # Change only a harmless literal in a string copy. No module is imported from this copy.
    changed = {**sources, module: sources[module] + "\n'H74 AST negative control'\n"}
    control = audit(changed)
    assert control['graph'] == current['graph']
    assert (module, 0, 'OFFLINE_ADMISSION_GATE_CHANGED') in control['issues']
    assert len(control['policy_paths']) > 0
    result.update(control_ast=fingerprint(changed[module]), control_issue='OFFLINE_ADMISSION_GATE_CHANGED',
                  control_paths=len(control['policy_paths']), clean_before=True)
print(json.dumps(result, indent=2))
