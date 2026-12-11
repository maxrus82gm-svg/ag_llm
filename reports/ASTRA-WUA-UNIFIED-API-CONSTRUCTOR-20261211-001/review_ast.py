"""Read the candidate and reviewed predecessor, print deltas without editing controls."""
import ast
import hashlib
import json
import sys
from pathlib import Path

before, after = map(Path, sys.argv[1:3])
before, after = before.resolve(), after.resolve()
sys.path.insert(0,str(after))
import test_rt002_s1_routes as s1
import test_rt002_s2_budget_policy as s2

def sha(tree):
    return hashlib.sha256(ast.dump(tree,include_attributes=False).encode()).hexdigest()

def named(tree):
    result = dict(s1._owners(tree))
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            result[node.name]=node
        if isinstance(node, (ast.Assign,ast.AnnAssign)):
            for target in node.targets if isinstance(node,ast.Assign) else [node.target]:
                if isinstance(target,ast.Name):
                    result[target.id]=node
    return result

result={"pins":{}, "references":{}, "policy_gates":{}, "unchanged_authority":{}}
for path in ("web_alarm/model_cards.py","web_alarm/cloudru_transport.py","web_alarm/turn_service.py",
             "web_alarm/ordinary_provider.py","web_alarm/server.py","model_registry.py","web_alarm/ultra_connections.py"):
    name=Path(path).name
    old,new=(ast.parse((r/path).read_text(encoding="utf-8-sig")) for r in (before,after))
    a,b=named(old),named(new)
    for symbol in s1.RECON_PINS.get(name,{}):
        if sha(a[symbol])!=sha(b[symbol]):
            result["pins"].setdefault(name,{})[symbol]=[sha(a[symbol]),sha(b[symbol])]
    if name in s1.RECON_REFERENCES:
        old_ref,new_ref=(s1._recon_reference_digest(v,name) for v in (old,new))
        if old_ref!=new_ref:
            result["references"][name]=[old_ref,new_ref]
    module=path[:-3].replace("/",".")
    if module in s2.OFFLINE_ADMISSION_GATES and sha(old)!=sha(new):
        result["policy_gates"][module]=[sha(old),sha(new)]
    for symbol in {
        "cloudru_transport.py":["CloudRuTransport.exchange","CloudRuTransport.completion","stream_response","CloudRuTransport.key"],
        "turn_service.py":["TurnService._verify_offline_binding","TurnService._ordinary_envelope",
                          "TurnService._ordinary_admit","TurnService._ordinary_recheck","TurnService._commit"],
        "ordinary_provider.py":["OrdinaryApplicationChatService._submit_cloudru","OrdinaryApplicationChatService._cloudru_ready"],
    }.get(name,[]):
        assert sha(a[symbol])==sha(b[symbol]),symbol
        result["unchanged_authority"][symbol]=sha(a[symbol])
print(json.dumps(result,indent=2))
