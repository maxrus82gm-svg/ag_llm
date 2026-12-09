import pathlib, json, hashlib, ast, re, shutil
s=pathlib.Path(__file__).resolve().parent; src=s/'src'
history=json.loads((s/'pin_history.json').read_text(encoding='utf-8'))
def edit(path, fn):
    p=src/path; raw=p.read_bytes(); text=raw.decode('utf-8').replace('\r\n','\n'); new=fn(text)
    assert new!=text,path
    backup=s/'original'/path; backup.parent.mkdir(parents=True,exist_ok=True); backup.write_bytes(raw)
    p.write_bytes(new.replace('\n','\r\n' if b'\r\n' in raw else '\n').encode('utf-8'))
def once(text, old, new):
    assert text.count(old)==1, old[:100]
    return text.replace(old,new,1)
def recon(t):
    j=json.loads(t); old=dict(j['policy_gates'])
    for name in list(old):
        if name in history:
            actual=history[name]['current_ast']
            t=once(t,'"'+name+'": "'+old[name]+'"','"'+name+'": "'+actual+'"')
    name='web_alarm.standard_live'; line='"'+name+'": "'+history[name]['current_ast']+'"'
    new=line+',\n    "web_alarm.chat_sidebar": "'+history['web_alarm.chat_sidebar']['current_ast']+'",\n    "web_alarm.cloudru_transport": "'+history['web_alarm.cloudru_transport']['current_ast']+'"'
    t=once(t,line,new)
    parsed=json.loads(t)
    assert len(parsed['policy_gates'])==len(old)+2
    assert all(parsed['policy_gates'][n]==v['current_ast'] for n,v in history.items())
    assert {k:v for k,v in parsed.items() if k!='policy_gates'}=={k:v for k,v in j.items() if k!='policy_gates'}
    return t
edit('rt002_multimodel_reconciliation.json',recon)
def s2(t):
    a=t.index('# Reviewed #708 STANDARD Colibri')
    b=t.index('OFFLINE_GUARD_BOOTSTRAPS =',a)
    t=t[:a]+'''# H68: the exact effective gates live in the existing reconciliation JSON.
# H32/H35 historical name retained; pinning the import boundary does not certify
# REAL admission, budget calibration, deployment or the product release.
# The two new ledger-only consumers may import only these reviewed members:
# sidebar: bounded identity marker read; Cloud.ru: existing ledger recovery.
LEDGER_ONLY_IMPORTS = {
    "web_alarm.chat_sidebar": frozenset({"MARKER_NAME"}),
    "web_alarm.cloudru_transport": frozenset({"BudgetLedger", "LedgerDenied"}),
}
'''+t[b:]
    t=once(t,'            if module != "web_alarm.model_cards" and name in _PINNED_SPEC_INTERNALS:', '''            if module in LEDGER_ONLY_IMPORTS:
                if (name == "ultra_budget_ledger" or name.startswith("ultra_budget_ledger.")) and not (
                    (kind == "from" and name == "ultra_budget_ledger") or
                    (kind == "from-member" and name.removeprefix("ultra_budget_ledger.") in LEDGER_ONLY_IMPORTS[module])
                ):
                    issues.append((module, line, "LEDGER_ONLY_IMPORT_CHANGED:" + name))
            if module != "web_alarm.model_cards" and name in _PINNED_SPEC_INTERNALS:''')
    t=once(t,'                      if not (node in gates and target in {POLICY_MODULE, *capsules})]','''                      if not (node in gates and target in {POLICY_MODULE, *capsules}
                              and (node not in LEDGER_ONLY_IMPORTS or target in capsules))]''')
    t=once(t,'        # Historical test ID retained. H32 reconciles only sealed fake gates.','        # Historical test ID retained. Only exact reviewed authority/ledger edges are reconciled.')
    return t
edit('test_rt002_s2_budget_policy.py',s2)
def gates(t):
    t=once(t,'import unittest\n','import unittest\nfrom unittest.mock import patch\nimport hashlib\n')
    a=t.index('        found=set()\n',t.index('    def test_s1_exact_httpx_importer_inventory'))
    b=t.index('    def test_s2_real_unreviewed_policy_import_fails',a)
    t=t[:a]+'''        sources = [(path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf8"))
                   for path in s1._production_modules()]
        found = s1.httpx_importers(sources) - s1.NON_PRODUCTION_MODULES
        self.assertEqual(found, s1.EXPECTED_HTTPX_IMPORTERS)
        # No alias or duplicate basename can conceal an additional importer.
        for path, source in (("web_alarm/server.py", "import httpx as h"),
                             ("unreviewed.py", "from httpx import AsyncClient as AC")):
            with self.subTest(path=path):
                self.assertEqual(s1.httpx_importers(sources + [(path, source)])
                                 - s1.NON_PRODUCTION_MODULES - s1.EXPECTED_HTTPX_IMPORTERS,
                                 {path})

'''+t[b:]
    t=once(t,'        self.assertTrue(any("OFFLINE_ADMISSION_GATE_CHANGED" in issue[2] for issue in result["issues"]))','''        self.assertIn(("web_alarm.ordinary_provider", 0, "OFFLINE_ADMISSION_GATE_CHANGED"), result["issues"])
        self.assertTrue(any(issue[0] == "web_alarm.ordinary_provider" and
                            issue[2].startswith("PRODUCTION_REACHES_POLICY:") for issue in result["issues"]))''')
    marker='if __name__=="__main__":'
    new='''    def test_s2_direct_transitive_and_dynamic_unreviewed_imports_fail(self):
        sources, packages = s2.policy_isolation_sources()
        altered = dict(sources)
        altered.update({
            "unreviewed_direct": "import ultra_budget_policy",
            "unreviewed_ledger": "from ultra_budget_ledger import BudgetLedger",
            "unreviewed_outer": "import unreviewed_ledger",
            "unreviewed_dynamic": "import importlib\\\\ndef load(name): return importlib.import_module(name)",
        })
        result = s2.policy_import_audit(altered, packages=packages, required_entrypoints=s2.POLICY_ENTRYPOINTS)
        for name in ("unreviewed_direct", "unreviewed_ledger", "unreviewed_outer"):
            self.assertTrue(any(x[0] == name and x[2].startswith("PRODUCTION_REACHES_POLICY:")
                                for x in result["issues"]), name)
        self.assertTrue(any(x[0] == "unreviewed_dynamic" and x[2] == "UNKNOWN_DYNAMIC_IMPORT"
                            for x in result["issues"]))

    def test_s2_ledger_only_gate_changes_remain_red(self):
        sources, packages = s2.policy_isolation_sources()
        altered = dict(sources)
        sidebar, cloud = "web_alarm.chat_sidebar", "web_alarm.cloudru_transport"
        altered[sidebar] += "\\\\nimport ultra_budget_policy\\\\n"
        altered[cloud] += "\\\\nfrom ultra_budget_ledger import Receipt\\\\n"
        result = s2.policy_import_audit(altered, packages=packages, required_entrypoints=s2.POLICY_ENTRYPOINTS)
        for name in (sidebar, cloud):
            self.assertIn((name, 0, "OFFLINE_ADMISSION_GATE_CHANGED"), result["issues"])
        # Simulate a mistakenly refreshed full-module pin: exact edge constraints
        # must still reject the direct policy access and the extra ledger member.
        pins = {name: hashlib.sha256(ast.dump(ast.parse(altered[name]),
                            include_attributes=False).encode("utf-8")).hexdigest()
                for name in (sidebar, cloud)}
        with patch.dict(s2.OFFLINE_ADMISSION_GATES, pins):
            result = s2.policy_import_audit(altered, packages=packages, required_entrypoints=s2.POLICY_ENTRYPOINTS)
        self.assertTrue(any(x[0] == sidebar and x[2].startswith("PRODUCTION_REACHES_POLICY:")
                            for x in result["issues"]))
        self.assertTrue(any(x[0] == cloud and x[2] == "LEDGER_ONLY_IMPORT_CHANGED:ultra_budget_ledger.Receipt"
                            for x in result["issues"]))

'''
    # The template contains escaped literal newline sequences for the synthetic strings.
    new=new.replace('\\\\n','\\n')
    t=once(t,marker,new+marker)
    return t
edit('test_wua_666_gates.py',gates)
for p in ('test_rt002_s2_budget_policy.py','test_wua_666_gates.py'):
    ast.parse((src/p).read_bytes())
print('PATCH_CANDIDATE_READY',flush=True)
