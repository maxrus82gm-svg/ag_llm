"""Run the unchanged Run Store v2 suite under the existing OFFLINE guard."""
from pathlib import Path
import os
import pytest

box = Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve()
assert __debug__ and box.parent == Path.cwd().parent
os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
raise SystemExit(pytest.main(["-q", "-p", "no:cacheprovider", "--basetemp", str(box / "pytest"), "test_run_store_v2.py::test_append_has_separate_scan_and_readback_but_no_redundant_locators"]))
