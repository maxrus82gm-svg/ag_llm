"""Reproduce E3 against the capability method from the pinned task baseline."""
import ast
import subprocess
import unittest

import web_alarm.ordinary_provider as provider


baseline = "38d952f6e99bade7540bec6ddd1777926fb1a9aa"
source = subprocess.check_output(
    ["git", "show", f"{baseline}:web_alarm/ordinary_provider.py"]
).decode("utf-8")
module = ast.parse(source)
service = next(node for node in module.body if isinstance(node, ast.ClassDef)
               and node.name == "OrdinaryApplicationChatService")
method = next(node for node in service.body if isinstance(node, ast.FunctionDef)
              and node.name == "capability")
holder = ast.ClassDef(name="BaselineCapability", bases=[], keywords=[],
                      body=[method], decorator_list=[])
extracted = ast.fix_missing_locations(ast.Module(body=[holder], type_ignores=[]))
scope = provider.__dict__.copy()
exec(compile(extracted, baseline + ":web_alarm/ordinary_provider.py", "exec"), scope)
provider.OrdinaryApplicationChatService.capability = scope["BaselineCapability"].capability

cases = [
    "test_web_alarm_ordinary_application.CloudRuApplicationTests.test_external_and_local_catalogs_keep_independent_choices",
    "test_web_alarm_ordinary_application.CloudRuApplicationTests.test_disabled_external_model_is_not_offered_to_new_chat",
]
result = unittest.TextTestRunner(verbosity=2).run(
    unittest.defaultTestLoader.loadTestsFromNames(cases)
)
if result.testsRun != 2 or len(result.failures) != 2 or result.errors:
    raise SystemExit("BASELINE_RED_NOT_CONFIRMED")
print("BASELINE_RED_CONFIRMED: E2 offers disabled Cloud.ru, E3 drops Cloud.ru after local catalog")
