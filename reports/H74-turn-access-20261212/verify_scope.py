"""Verify the stored reference, policy graph and sensitivity of both affected gates."""
import ast
import hashlib
import json
from pathlib import Path
import sys

import test_rt002_s1_routes as s1
import test_rt002_s2_budget_policy as s2

mode, = sys.argv[1:]
assert mode in ('before', 'after')
sources, packages = s2.policy_isolation_sources()
names = ('web_alarm.turn_service', 'gigachat_runtime')
ast_hash = lambda n: hashlib.sha256(ast.dump(n, include_attributes=False).encode()).hexdigest()
pins = json.loads(Path('rt002_multimodel_reconciliation.json').read_bytes())
session = next(n for n in ast.parse(sources['gigachat_runtime']).body if getattr(n, 'name', '') == 'ProviderSession')
actual = {'ProviderSession': s1._ast_hash(session), **{n: ast_hash(ast.parse(sources[n])) for n in names}}
stored = {'ProviderSession': pins['pins']['gigachat_runtime.py']['ProviderSession'], **{n: pins['policy_gates'][n] for n in names}}
assert all((actual[n] == stored[n]) == (mode == 'after') for n in actual)

def audit(src):
    return s2.policy_import_audit(src, packages=packages, required_entrypoints=s2.POLICY_ENTRYPOINTS)

result = audit(sources)
issues = set(map(tuple, result['issues']))
def expect_denial(observed, gates):
    required = {(n, 0, 'OFFLINE_ADMISSION_GATE_CHANGED') for n in gates}
    assert {i for i in observed if i[2] == 'OFFLINE_ADMISSION_GATE_CHANGED'} == required
    dependent = observed - required
    assert dependent and all(i[2].startswith('PRODUCTION_REACHES_POLICY:') and
                             any(g in i[2].split(':', 1)[1].split(' -> ') for g in gates) for i in dependent)

if mode == 'before':
    expect_denial(issues, names)
else:
    assert not issues
graph_hash = hashlib.sha256(json.dumps(result['graph'], sort_keys=True).encode()).hexdigest()
assert graph_hash == '4b1f35b9dd42967144c159dc2c9a462c70943b1479ae51e944048e4324cc22fa'
controls = []
if mode == 'after':
    for name in names:
        changed = dict(sources)
        changed[name] += "\n'H74 identity check'\n"
        expect_denial(set(map(tuple, audit(changed)['issues'])), (name,))
        controls.append(name)
print(json.dumps(dict(mode=mode, actual=actual, stored=stored, issues=sorted(issues),
                      graph_sha256=graph_hash, inert_changes_rejected=controls), indent=2))

