"""In-process fault injection. Test roots and API keys are synthetic."""
from contextlib import redirect_stderr
import io
import unittest
from unittest.mock import patch

from test_independent_external_api import CANARY, URL
import test_independent_external_api as independent
from web_alarm.model_cards import ModelCards
from web_alarm.server import WebAlarmApi
from web_alarm.ultra_chat import UltraChatWriteAccess


class NegativeControls(unittest.TestCase):
    def expect_red(self, control, selector, mutation, reason):
        case = independent.IndependentExternalApiTests(selector)
        # A broken setup or an unrelated failure is an ERROR, not a success.
        baseline = unittest.TestResult()
        case.run(baseline)
        self.assertEqual((len(baseline.errors), len(baseline.failures)), (0, 0))
        result = unittest.TestResult()
        with mutation, redirect_stderr(io.StringIO()):
            independent.IndependentExternalApiTests(selector).run(result)
        self.assertEqual((len(result.failures), len(result.errors), len(result.skipped)), (1, 0, 0))
        failure = result.failures[0][1]
        self.assertIn(reason, failure)
        print(f"{control}: EXPECTED RED ({selector}: {reason})")

    def test_N01(self):
        self.expect_red("N01", "test_local_write_capability",
                        patch.object(UltraChatWriteAccess, "require", return_value=None), "200 != 403")

    def test_N02(self):
        self.expect_red("N02", "test_no_plaintext",
                        patch("web_alarm.external_api_secrets.protect_secret", return_value=CANARY.encode()),
                        "canary appeared in durable storage")

    def test_N03(self):
        dispatch = WebAlarmApi.dispatch

        def fault(api, method, path, body=None):
            code, payload = dispatch(api, method, path, body)
            return code, {**payload, "synthetic_fault": CANARY} if method == "POST" and path == URL else payload

        self.expect_red("N03", "test_no_response_or_diagnostic_echo",
                        patch.object(WebAlarmApi, "dispatch", fault), "canary appeared in response")

    def test_N04(self):
        save = ModelCards.save_external_api

        def fault(cards, body):
            current = cards._settings()["revision"]
            return save(cards, {**body, "base_revision": current})

        self.expect_red("N04", "test_stale_revision_does_not_write",
                        patch.object(ModelCards, "save_external_api", fault), "ApiError not raised")

    def test_N05(self):
        save = ModelCards.save_external_api

        def fault(cards, body):
            if body["base_revision"] == 1:
                next(cards.settings_path.parent.rglob("*.dpapi")).unlink()
            return save(cards, body)

        self.expect_red("N05", "test_failed_rotation_keeps_referenced_secret",
                        patch.object(ModelCards, "save_external_api", fault),
                        "previous credential was removed before commit")

    def test_N06(self):
        check = ModelCards.is_enabled

        def fault(cards, model_id):
            return model_id == cards.EXTERNAL_MODEL_ID or check(cards, model_id)

        self.expect_red("N06", "test_cloud_connection_confers_no_generation",
                        patch.object(ModelCards, "is_enabled", fault), "True is not false")

    def test_N07(self):
        save = ModelCards.save_external_api

        def fault(cards, body):
            arbitrary = body.get("base_url")
            cleaned = {key: value for key, value in body.items() if key != "base_url"}
            if arbitrary is not None:
                with patch.object(cards, "EXTERNAL_URL", arbitrary):
                    return save(cards, cleaned)
            return save(cards, cleaned)

        self.expect_red("N07", "test_provider_destination_is_server_owned",
                        patch.object(ModelCards, "save_external_api", fault), "ApiError not raised")

    def test_N08(self):
        import test_rt002_s2_budget_policy as s2
        census = s2.policy_isolation_sources

        def fault():
            sources, packages = census()
            sources["planner_runtime"] += "\nimport ultra_budget_policy\n"
            return sources, packages

        self.expect_red("N08", "test_s2_policy_boundary",
                        patch.object(s2, "policy_isolation_sources", fault),
                        "PRODUCTION_REACHES_POLICY:planner_runtime")
