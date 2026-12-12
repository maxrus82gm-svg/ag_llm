"""Compare an integrated verification tree with the manifest-checked inputs.
Run via the OFFLINE runner in a tree adjacent to base, 779 and 780. No files are edited.
"""
import ast
import copy
import hashlib
import json
from pathlib import Path
import test_rt002_s1_routes as s1
import test_rt002_s2_budget_policy as s2

root = Path.cwd()
box = root.parent
base, constructor, security = [box / n for n in ('base', '779', '780')]
assert __debug__ and root == s1.ROOT.resolve()
control = 'rt002_multimodel_reconciliation.json'
old, left, right, final = [json.loads((p / control).read_bytes()) for p in (base, constructor, security, root)]
output = {'pins': {}, 'references': {}, 'policy_gates': {}, 'unchanged': {}, 'denials': []}


def parse(folder, file):
    return ast.parse((folder / file).read_text(encoding='utf-8-sig'))


def named(tree):
    table = dict(s1._owners(tree))
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            table[node.name] = node
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            for t in (node.targets if isinstance(node, ast.Assign) else [node.target]):
                if isinstance(t, ast.Name):
                    table[t.id] = node
    return table


def tests(folder, file='test_web_alarm_ordinary_application.py'):
    result = {}
    for cls in parse(folder, file).body:
        if isinstance(cls, ast.ClassDef):
            for node in cls.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith('test_'):
                    key = cls.name + '.' + node.name
                    assert key not in result, key
                    result[key] = s1._ast_hash(node)
    return result


before, a, b, now = map(tests, [base, constructor, security, root])
assert len(before) == 35 and before.items() <= a.items() and before.items() <= b.items()
assert a.items() <= now.items() and b.items() <= now.items()
assert tests(constructor, 'test_web_alarm_api_constructor.py').items() <= tests(root, 'test_web_alarm_api_constructor.py').items()
output['ordinary_test_asts'] = dict(preserved=len(before), from_779=sorted(a.keys() - before.keys()),
    from_780=sorted(b.keys() - before.keys()), integration=sorted(now.keys() - (a.keys() | b.keys())), total=len(now))
for file, names in {
    'web_alarm/turn_service.py': ['TurnService._verify_offline_binding', 'TurnService._ordinary_envelope',
        'TurnService._ordinary_admit', 'TurnService._ordinary_recheck', 'TurnService._commit'],
    'web_alarm/cloudru_transport.py': ['CloudRuTransport.exchange', 'CloudRuTransport.completion',
        'stream_response', 'CloudRuTransport.key'],
    'web_alarm/ordinary_provider.py': ['OrdinaryApplicationChatService._submit_cloudru',
        'OrdinaryApplicationChatService._cloudru_ready'],
}.items():
    first, last = (named(parse(folder, file)) for folder in (base, root))
    for key in names:
        assert s1._ast_hash(first[key]) == s1._ast_hash(last[key]), key
        output['unchanged'][key] = s1._ast_hash(last[key])

# Only three methods of TurnService changed. Their exact ASTs are inherited, not spliced inside a method.
turn = 'web_alarm/turn_service.py'
first, last = (named(parse(folder, turn)) for folder in (base, root))
changed = {k for k in first if k.startswith('TurnService.') and s1._ast_hash(first[k]) != s1._ast_hash(last[k])}
assert changed == {'TurnService._session', 'TurnService._producer', 'TurnService.submit'}, changed
for method in sorted(changed):
    source = security if method.endswith('._session') else constructor
    assert s1._ast_hash(last[method]) == s1._ast_hash(named(parse(source, turn))[method])
    output.setdefault('turn_methods', {})[method] = source.name
for file in ('context_storage.py', 'gigachat_runtime.py'):
    assert (root / file).read_bytes() == (security / file).read_bytes()
expected = copy.deepcopy(old)
for path in ('gigachat_runtime.py', 'web_alarm/model_cards.py', 'web_alarm/cloudru_transport.py'):
    file = Path(path).name
    first, last = (parse(folder, path) for folder in (base, root))
    assert not s1._reconciliation(file, last)[2]
    for symbol in s1.RECON_PINS[file]:
        prior, current = [s1._ast_hash(named(t)[symbol]) for t in (first, last)]
        if prior == current:
            continue
        assert current == (right if file == 'gigachat_runtime.py' else left)['pins'][file][symbol]
        expected['pins'][file][symbol] = current
        output['pins'][symbol] = [prior, current]
        mutant = copy.deepcopy(last)
        node = named(mutant)[symbol]
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            node.value = ast.Constant(None)
        else:
            node.body.append(ast.Pass())
        assert (file, 'changed reconciliation AST', symbol) in s1._reconciliation(file, mutant)[2]
        output['denials'].append('S1 definition ' + symbol)
    prior, current = [s1._recon_reference_digest(t, file) for t in (first, last)]
    if prior != current:
        assert current == left['references'][file] and prior == old['references'][file]
        expected['references'][file] = current
        output['references'][file] = [prior, current]
        mutant = copy.deepcopy(last)
        ref = 'BUILTIN_PROVIDERS' if file == 'model_cards.py' else 'CloudRuTransport'
        mutant.body.append(ast.Expr(ast.Name(id=ref, ctx=ast.Load())))
        assert (file, 'unreviewed reconciliation reference/caller') in s1._reconciliation(file, mutant)[2]
        output['denials'].append('S1 reference ' + file)

sources, packages = s2.policy_isolation_sources()


def audit(data):
    return s2.policy_import_audit(data, packages=packages, required_entrypoints=s2.POLICY_ENTRYPOINTS)


audit_result = audit(sources)
assert not audit_result['issues'], audit_result['issues']
output['graph_sha256'] = hashlib.sha256(json.dumps(audit_result['graph'], sort_keys=True).encode()).hexdigest()
for name, prior in old['policy_gates'].items():
    current = s1._ast_hash(ast.parse(sources[name]))
    if prior == current:
        continue
    path = name.replace('.', '/') + '.py'
    assert prior == s1._ast_hash(parse(base, path))
    expected['policy_gates'][name] = current
    if name == 'web_alarm.turn_service':
        assert current not in (left['policy_gates'][name], right['policy_gates'][name])
    else:
        assert current == (right if name == 'gigachat_runtime' else left)['policy_gates'][name]
    output['policy_gates'][name] = [prior, current]
    mutant = dict(sources)
    mutant[name] += "\n'identity control'\n"
    findings = audit(mutant)['issues']
    assert [issue for issue in findings if issue[2] == 'OFFLINE_ADMISSION_GATE_CHANGED'] == [
        (name, 0, 'OFFLINE_ADMISSION_GATE_CHANGED')], findings
    output['denials'].append('S2 ' + name)
assert expected == final
assert [len(output[k]) for k in ('pins', 'references', 'policy_gates', 'denials')] == [5, 2, 4, 11]
print(json.dumps(output, indent=2))
