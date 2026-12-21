"""Route-boundary contracts shared by the inline and extracted dispatchers."""

import tempfile
import unittest
from unittest.mock import Mock, patch

from web_alarm.server import ApiError, WebAlarmApi


class ModelRouteTests(unittest.TestCase):
    def setUp(self):
        storage = self.enterContext(tempfile.TemporaryDirectory())
        self.api = WebAlarmApi(storage, tk_state_path=None)

    def assert_rejected(self, status, code, method, path, body=None, **options):
        with self.assertRaises(ApiError) as caught:
            self.api.dispatch(method, path, body, **options)
        self.assertEqual((caught.exception.status, caught.exception.code), (status, code))

    def test_empty_catalog_response_is_handled(self):
        with patch.object(self.api.ultra_connections, "catalog", return_value={}) as catalog:
            self.assertEqual(self.api.dispatch("GET", "/ultra/connections"), (200, {}))
        catalog.assert_called_once_with()

    def test_blank_or_repeated_role_is_rejected_before_selection(self):
        with patch.object(self.api.ultra_connections, "selection") as selection:
            for query in ("role=", "role=chat&role=chat"):
                with self.subTest(query=query):
                    self.assert_rejected(400, "invalid_query", "GET", "/ultra/connections/selection?" + query)
        selection.assert_not_called()

    def test_catalog_method_and_external_query_validation_keep_their_precedence(self):
        with (patch.object(self.api.model_cards, "catalog") as catalog,
              patch.object(self.api.model_cards, "external_api") as external):
            self.assert_rejected(405, "method_not_allowed", "PUT", "/ultra/model-cards?extra=1")
            self.assert_rejected(400, "invalid_model_card_request", "PUT",
                                 "/ultra/model-cards/external-api?extra=1")
        catalog.assert_not_called()
        external.assert_not_called()

    def test_catalog_refuses_boolean_revision_before_callback(self):
        callback = Mock(return_value={"models": []})
        path = "/ultra/model-cards/external-api"
        request = {"base_revision": True, "catalog_profile": "fixture-profile"}
        self.assert_rejected(403, "catalog_unavailable", "POST", path, request, cloudru_check=callback)
        callback.assert_not_called()
        request["base_revision"] = 1
        self.assertEqual(self.api.dispatch("POST", path, request, cloudru_check=callback),
                         (200, {"models": []}))
        callback.assert_called_once_with(profile_id="fixture-profile", revision=1)
