"""Observe the unmodified S2 audit, including every issue. No substitution of expected values."""
import ast, hashlib, json
import test_rt002_s2_budget_policy as s2

sources, packages = s2.policy_isolation_sources()
audit = s2.policy_import_audit(sources, packages=packages, required_entrypoints=s2.POLICY_ENTRYPOINTS)
def digest(b):
    return hashlib.sha256(b).hexdigest()
pins = {n: dict(expected=v, observed=digest(ast.dump(ast.parse(sources[n]), include_attributes=False).encode()))
        for n,v in s2.OFFLINE_ADMISSION_GATES.items()}
graph = audit['graph']
print(json.dumps(dict(pins=pins, graph_sha256=digest(json.dumps(graph,sort_keys=True).encode()),
                      nodes=len(graph), edges=sum(map(len,graph.values())), issues=audit['issues'],
                      paths=audit['policy_paths'], turn=graph['web_alarm.turn_service'])))
