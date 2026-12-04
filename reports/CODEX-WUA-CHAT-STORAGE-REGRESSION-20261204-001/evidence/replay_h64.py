"""Use the stored H64 sidebar bytes with the current test selectors."""
import hashlib
import importlib.util
from pathlib import Path
import sys
import unittest

source = Path(__file__).with_name("h64_chat_sidebar.py")
checksum = hashlib.sha256(source.read_bytes()).hexdigest()
if checksum != "a6450d4f19ae2e28dd00083a411423ca21a042295bd9089f591c813f46f4145f":
    raise SystemExit("H64 sidebar bytes did not match the stored author manifest")
name = "web_alarm.chat_sidebar"
spec = importlib.util.spec_from_file_location(name, source)
module = importlib.util.module_from_spec(spec)
sys.modules[name] = module
spec.loader.exec_module(module)
print(f"H64_SIDEBAR_SHA256={checksum}", flush=True)
suite = unittest.defaultTestLoader.loadTestsFromNames(sys.argv[1:])
result = unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.testsRun and result.wasSuccessful() else 1)
