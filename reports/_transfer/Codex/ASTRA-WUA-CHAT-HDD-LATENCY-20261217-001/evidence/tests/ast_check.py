"""Verify the two changed admission digests and the unchanged policy edges."""
import ast
import json
from pathlib import Path
import sys
import test_rt002_s1_routes as s1
import test_rt002_s2_budget_policy as s2

current = Path.cwd()
before = current.parent / "before"
assert __debug__ and before.is_dir()
project = Path(__file__).parent.parent
changes = json.loads((project / "ast-keys.json").read_bytes())
reference = json.loads((before / "rt002_multimodel_reconciliation.json").read_bytes())
effective = json.loads((current / "rt002_multimodel_reconciliation.json").read_bytes())
contents, packages = s2.policy_isolation_sources()
for name, record in changes.items():
    source = name.replace(".", "/") + ".py"
    assert record["old"] == s1._ast_hash(ast.parse((before / source).read_text("utf-8-sig")))
    assert record["old"] == reference["policy_gates"][name]
    assert record["new"] == s1._ast_hash(ast.parse((current / source).read_text("utf-8-sig")))
    assert record["new"] == effective["policy_gates"][name]
    reference["policy_gates"][name] = record["new"]
assert reference == effective
for name in ("test_rt002_s1_routes.py", "test_rt002_s2_budget_policy.py", "ultra_budget_ledger.py", "ultra_budget_policy.py"):
    assert (current / name).read_bytes() == (before / name).read_bytes(), name
def run(sources):
    return s2.policy_import_audit(sources, packages=packages, required_entrypoints=s2.POLICY_ENTRYPOINTS)
assert not run(contents)["issues"]
for name in changes:
    original = contents[name]
    mutant = original + "\nUNREVIEWED = True\n"
    report = run({**contents, name: mutant})
    assert (name, 0, "OFFLINE_ADMISSION_GATE_CHANGED") in report["issues"], report["issues"]
    print("REJECTED changed gate", name, flush=True)
ledger = contents["ultra_budget_ledger"] + "\nUNREVIEWED = True\n"
assert run({**contents, "ultra_budget_ledger": ledger})["issues"]
print("REJECTED changed ledger capsule")
print("PASS two exact gate changes, unchanged policy, ledger and S1/S2 rules")
