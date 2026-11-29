"""Mutation probe: omitting pinned launch verification must make the test RED."""

from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from web_alarm.colibri_bridge_transport import StandardColibriTransport, Contract, _discover
from test_web_alarm_colibri_bridge_transport import ReadOnlyCatalogTests

LOG = ROOT / "reports" / "_local" / "CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003" / "negative_control.log"
LOG.parent.mkdir(parents=True, exist_ok=True)
name = "test_standard_execution_primitive_requires_pinned_launch_and_private_discovery"
suite = unittest.TestSuite([ReadOnlyCatalogTests(name)])


def unsafe_fresh(self):
    descriptor = _discover(self.profile, self.expected)
    if self._descriptor is None:
        self.contract = Contract()
        self._descriptor = descriptor
    return descriptor  # Mutation: omit expected launch comparison.


with LOG.open("w", encoding="utf-8") as stream:
    with redirect_stdout(stream), redirect_stderr(stream):
        with patch.object(StandardColibriTransport, "_fresh", unsafe_fresh):
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        stream.write("EXPECTED_RED=" + str(not result.wasSuccessful()) + "\n")
print(f"negative_control_expected_red={not result.wasSuccessful()} log={LOG.relative_to(ROOT)}")
raise SystemExit(0 if not result.wasSuccessful() and result.testsRun == 1 else 1)
