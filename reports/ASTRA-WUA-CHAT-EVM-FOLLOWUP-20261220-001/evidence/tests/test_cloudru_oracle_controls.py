"""Synthetic counterexamples for the two directions of the Cloud.ru contract."""
import unittest
from unittest.mock import patch

from test_web_alarm_external_api import CloudRuAuthorityTests
from test_web_alarm_ordinary_application import CloudRuApplicationTests
from web_alarm.ordinary_provider import OrdinaryApplicationChatService


class CloudRuOracleControls(unittest.TestCase):
    def expect_red(self, name, selector, fault, message):
        baseline = unittest.TestResult()
        CloudRuAuthorityTests(selector).run(baseline)
        self.assertEqual((baseline.testsRun, baseline.failures, baseline.errors, baseline.skipped), (1, [], [], []))
        result = unittest.TestResult()
        with fault:
            CloudRuAuthorityTests(selector).run(result)
        self.assertEqual((result.testsRun, len(result.failures), result.errors, result.skipped), (1, 1, [], []))
        self.assertIn(message, result.failures[0][1])
        print(name, "EXPECTED RED", selector)

    def test_unexpected_dispatch_in_mock_trace_is_detected(self):
        check = CloudRuApplicationTests.check_model

        def checked_with_extra_observation(case, server, write):
            status, result = check(case, server, write)
            if status == 200:
                case.calls.append(("POST", "synthetic-observation-only", b""))
            return status, result

        self.expect_red("CATALOG_NO_POST", "test_catalog_probe_does_not_authorize_a_turn",
                        patch.object(CloudRuApplicationTests, "check_model", checked_with_extra_observation),
                        "['GET', 'POST'] != ['GET']")

    def test_artificial_hold_is_detected(self):
        self.expect_red("STANDARD_NOT_HELD", "test_registered_standard_sends_selected_cloudru_without_catalog_preflight",
                        patch.object(OrdinaryApplicationChatService, "_cloudru_ready", return_value=None),
                        "'NOT_APPROVED' != 'AVAILABLE'")
