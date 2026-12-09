"""#666 source-only S1/S2/D8 negative controls: no real network or Manager."""
from __future__ import annotations
import ast
from pathlib import Path
import unittest
from unittest.mock import patch
import hashlib
import test_rt002_s1_routes as s1
import test_rt002_s2_budget_policy as s2

ROOT = Path(__file__).resolve().parent

class GateReview(unittest.TestCase):
    def test_history_adapter_model_catalog_is_pure(self):
        path=ROOT/"web_alarm/test_model_selector.py"
        tree=ast.parse(path.read_text(encoding="utf8"))
        imports=sorted(n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom))
        self.assertEqual(imports,["__future__","model_registry"])
        from web_alarm.test_model_selector import allowed_test_model_ids
        from model_registry import MODEL_REGISTRY
        self.assertEqual(allowed_test_model_ids(),[
            x.model_id for x in MODEL_REGISTRY.values()
            if x.enabled and x.provider=="gigachat" and not x.is_local])

    def test_s1_network_sources_remain_pinned(self):
        for f in ("web_alarm/launcher.py","web_alarm/model_cards.py"):
            observed=s1.analyze_module(Path(f).name,(ROOT/f).read_text(encoding="utf8"))
            self.assertEqual(observed["reconciliation_issues"],[])
            self.assertEqual(observed["unexplained"],[])
        src="import httpx\nasync def extra():\n return httpx.post('https://api.giga.chat/v1/chat/completions')\n"
        scanned=s1.scan_send_sites("synthetic.py",src)
        self.assertEqual(scanned[0]["traffic"],"UNKNOWN")
        self.assertNotIn(("synthetic.py","extra","httpx.post","UNKNOWN"),s1.EXPECTED_PRODUCTION_SITES)

    def test_s1_exact_httpx_importer_inventory(self):
        sources = [(path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf8"))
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

    def test_s2_real_unreviewed_policy_import_fails(self):
        sources,packages=s2.policy_isolation_sources()
        current=s2.policy_import_audit(sources,packages=packages,required_entrypoints=s2.POLICY_ENTRYPOINTS)
        self.assertEqual(current["issues"],[])
        altered=dict(sources)
        altered["web_alarm.ordinary_provider"]+="\nfrom ultra_budget_policy import evaluate_request\n"
        result=s2.policy_import_audit(altered,packages=packages,required_entrypoints=s2.POLICY_ENTRYPOINTS)
        self.assertIn(("web_alarm.ordinary_provider", 0, "OFFLINE_ADMISSION_GATE_CHANGED"), result["issues"])
        self.assertTrue(any(issue[0] == "web_alarm.ordinary_provider" and
                            issue[2].startswith("PRODUCTION_REACHES_POLICY:") for issue in result["issues"]))

    def test_s2_unlisted_external_import_is_rejected(self):
        sources,packages=s2.policy_isolation_sources()
        altered=dict(sources)
        altered["web_alarm.ordinary_provider"]+="\nimport unsafe_external666\n"
        issues=s2.policy_import_audit(altered,packages=packages,required_entrypoints=s2.POLICY_ENTRYPOINTS)["issues"]
        self.assertTrue(any("UNKNOWN_IMPORT_ROOT:unsafe_external666" in x[2] for x in issues))

    def test_s2_direct_transitive_and_dynamic_unreviewed_imports_fail(self):
        sources, packages = s2.policy_isolation_sources()
        altered = dict(sources)
        altered.update({
            "unreviewed_direct": "import ultra_budget_policy",
            "unreviewed_ledger": "from ultra_budget_ledger import BudgetLedger",
            "unreviewed_outer": "import unreviewed_ledger",
            "unreviewed_dynamic": "import importlib\ndef load(name): return importlib.import_module(name)",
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
        altered[sidebar] += "\nimport ultra_budget_policy\n"
        altered[cloud] += "\nfrom ultra_budget_ledger import Receipt\n"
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

if __name__=="__main__":
    unittest.main()
