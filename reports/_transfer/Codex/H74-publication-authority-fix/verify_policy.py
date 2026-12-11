"""Observe the installed S2 policy on the fixed source and an inert AST control."""
import ast
import hashlib
import json
import sys

import test_rt002_s2_budget_policy as s2


def audit(sources, packages):
    return s2.policy_import_audit(sources, packages=packages, required_entrypoints=s2.POLICY_ENTRYPOINTS)


def main():
    mode, = sys.argv[1:]
    assert mode in ('before-pin', 'candidate')
    name = 'web_alarm.turn_service'
    sources, packages = s2.policy_isolation_sources()
    tree = ast.parse(sources[name])
    actual = s2._sha256(ast.dump(tree, include_attributes=False).encode())
    pin = s2.OFFLINE_ADMISSION_GATES[name]
    original = audit(sources, packages)
    graph = original['graph']
    graph_sha = hashlib.sha256(json.dumps(graph, sort_keys=True).encode()).hexdigest()
    assert graph_sha == '4b1f35b9dd42967144c159dc2c9a462c70943b1479ae51e944048e4324cc22fa'
    refused = (name, 0, 'OFFLINE_ADMISSION_GATE_CHANGED')
    observation = dict(mode=mode, observed_ast=actual, reference=pin, graph_sha256=graph_sha,
                       nodes=len(graph), edges=sum(map(len, graph.values())), issues=original['issues'])
    if mode == 'before-pin':
        assert actual != pin and refused in original['issues']
    else:
        assert actual == pin and not original['issues']
        modified = dict(sources)
        modified[name] += "\n'H74 policy sensitivity control'\n"
        rejected = audit(modified, packages)
        assert refused in rejected['issues'] and rejected['graph'] == graph
        observation['inert_literal_rejected'] = True
        observation['control_policy_paths'] = len(rejected['policy_paths'])
    print(json.dumps(observation, indent=2))


if __name__ == '__main__':
    main()
