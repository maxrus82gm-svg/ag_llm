"""Defensive oracles using only a disposable Windows profile and synthetic data."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, redirect_stderr
import http.client
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from web_alarm.server import ApiError, WebAlarmApi, create_server

URL = "/ultra/model-cards/external-api"
CANARY = "OFFLINE-SYNTHETIC-CLOUD-CANARY-8871"


class IndependentExternalApiTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.api = WebAlarmApi(self.root)

    def data(self, **extra):
        return {"base_revision": 0, "title": "Cloud demo", "api_key": CANARY,
                "timeout_seconds": 30, **extra}

    def save(self, **extra):
        return self.api.dispatch("POST", URL, self.data(**extra))[1]

    @contextmanager
    def http(self, **server_options):
        with create_server(self.api, port=0, **server_options) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            port = server.server_port
            origin = {"Origin": f"http://127.0.0.1:{port}"}

            def request(method, path=URL, headers=None, body=None):
                connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                try:
                    if isinstance(body, dict):
                        body = json.dumps(body)
                    connection.request(method, path, body, {"Content-Type": "application/json", **(headers or {})})
                    response = connection.getresponse()
                    return response.status, response.read()
                finally:
                    connection.close()

            try:
                access = json.loads(request("GET", "/ui/ultra-chat/write-capability")[1])["ultra_chat_write"]
                auth = {**origin, access["header"]: access["token"]}
                yield request, origin, auth
            finally:
                server.shutdown()
                thread.join(5)

    def test_local_write_capability(self):
        with self.http() as (request, origin, auth):
            wrong_token = dict(auth)
            wrong_token[next(key for key in auth if key != "Origin")] = "wrong"
            for headers in ({}, origin, wrong_token, {**auth, "Sec-Fetch-Site": "cross-site"},
                            {**auth, "Host": "example.invalid"}, {**auth, "Origin": "null"}):
                self.assertEqual(request("POST", headers=headers, body=self.data())[0], 403)
                self.assertFalse(self.api.model_cards.settings_path.exists())
            self.assertEqual(request("POST", headers=auth, body=self.data())[0], 200)

    def test_body_and_methods(self):
        with self.http() as (request, _, auth):
            for method in ("DELETE", "PUT", "PATCH"):
                self.assertEqual(request(method, headers=auth)[0], 405)
            self.assertEqual(request("POST", headers=auth, body="{broken")[0], 400)
            self.assertEqual(request("POST", headers=auth, body='{"base_revision":0,"base_revision":0}')[0], 400)
            self.assertEqual(request("POST", headers=auth, body=" " * 32769)[0], 413)
            self.assertEqual(request("POST", headers={**auth, "Content-Type": "text/plain"},
                                     body=self.data())[0], 415)
            self.assertNotEqual(request("GET", URL + "/key")[0], 200)
            self.assertFalse(self.api.model_cards.settings_path.exists())

    def test_stage5_test_profile_never_exposes_external_configuration(self):
        from web_alarm.ultra_chat import OfflineUltraChatService
        root = self.root / "test"
        root.mkdir()
        self.api = WebAlarmApi(root / "registry")
        offline = OfflineUltraChatService(self.api.registry, root)
        with self.http(offline_chat=offline) as (request, _, auth):
            self.assertEqual(request("GET")[0], 404)
            self.assertEqual(request("POST", headers=auth, body=self.data())[0], 404)
            self.assertFalse(self.api.model_cards.settings_path.exists())

    def test_no_plaintext(self):
        self.save()
        paths = [p for p in self.root.rglob("*") if p.is_file()]
        self.assertTrue(any(p.suffix == ".dpapi" for p in paths))
        self.assertTrue(all(CANARY.encode() not in p.read_bytes() for p in paths),
                        "canary appeared in durable storage")

    def test_no_response_or_diagnostic_echo(self):
        diagnostic = io.StringIO()
        with redirect_stderr(diagnostic), self.http() as (request, _, auth):
            status, payload = request("POST", headers=auth, body=self.data())
            self.assertEqual(status, 200)
            self.assertFalse(CANARY.encode() in payload, "canary appeared in response")
            self.assertFalse(CANARY.encode() in request("GET")[1], "canary appeared in metadata")
        self.assertFalse(CANARY in diagnostic.getvalue(), "canary appeared in diagnostics")

    def test_two_windows_only_one_revision_wins(self):
        with self.http() as (request, _, auth), ThreadPoolExecutor(2) as pool:
            outcomes = list(pool.map(lambda n: request("POST", headers=auth,
                                     body=self.data(title=f"Window {n}"))[0], (1, 2)))
        self.assertEqual(sorted(outcomes), [200, 409])
        self.assertEqual(len(list(self.root.rglob("*.dpapi"))), 1)

    def test_stale_revision_does_not_write(self):
        self.save()
        state = self.api.model_cards.settings_path.read_bytes()
        with self.assertRaises(ApiError) as error:
            self.save(api_key="SYNTHETIC-STALE-VALUE")
        self.assertEqual(error.exception.status, 409)
        self.assertEqual(self.api.model_cards.settings_path.read_bytes(), state)
        self.assertEqual(len(list(self.root.rglob("*.dpapi"))), 1)

    def test_failed_rotation_keeps_referenced_secret(self):
        from web_alarm.model_cards import ModelCardsStoreError
        self.save()
        settings = self.api.model_cards.settings_path
        before = settings.read_bytes()
        path = next(self.root.rglob("*.dpapi"))
        cipher = path.read_bytes()
        with patch.object(self.api.model_cards, "_write", side_effect=ModelCardsStoreError("synthetic write fault")):
            with self.assertRaises(ApiError):
                self.save(base_revision=1, api_key="SYNTHETIC-ROTATION-VALUE")
        self.assertTrue(path.exists(), "previous credential was removed before commit")
        self.assertEqual(path.read_bytes(), cipher)
        self.assertEqual(settings.read_bytes(), before)

    def test_cloud_connection_confers_no_generation(self):
        from web_alarm.cloudru_transport import CloudRuTransport

        with patch.object(CloudRuTransport, "exchange",
                          side_effect=AssertionError("metadata routes must not contact the provider")) as exchange:
            saved = self.save()
            self.assertIs(saved["generation_allowed"], False)
            self.assertTrue(saved["connection"]["enabled"])
            self.assertTrue(saved["connection"]["credential_present"])
            cards = self.api.model_cards.catalog()
            model = next(c for c in cards["cards"] if c["provider_id"] == "cloudru")
            model_id = model["model_id"]
            self.assertEqual(model["provider_model_id"], "GigaChat/GigaChat-4-708B-A41")
            self.assertTrue(model["enabled"])
            self.assertTrue(self.api.model_cards.is_enabled(model_id))
            self.assertFalse(model["registry_enabled"])
            for action, body in (("check", {}), ("enabled", {"base_revision": 1, "enabled": True})):
                with self.assertRaises(ApiError):
                    self.api.dispatch("POST", f"/ultra/model-cards/{model_id}/{action}", body)
            connections = self.api.ultra_connections.catalog()["columns"]["api"]["connections"]
            connection = next(row for row in connections if row["provider"] == "cloudru")
            self.assertEqual(connection["status"], "REGISTERED")
            self.assertFalse(connection["selectable"])

            with self.http() as (request, _, auth):
                status, body = request("GET", "/ui/ultra-chat/capability")
                self.assertEqual(status, 200)
                cap = json.loads(body)["turn_test"]
                self.assertFalse(cap["real_available"])
                model = next(row for row in cap["models"] if row["model_id"] == model_id)
                self.assertEqual(model["availability"], "NOT_APPROVED")
                status, _ = request("POST", f"/ultra/model-cards/{model_id}/check", headers=auth, body={})
                self.assertEqual(status, 409)

                status, body = request("POST", headers=auth, body={
                    "base_revision": saved["revision"], "enabled": False,
                })
                self.assertEqual(status, 200)
                self.assertFalse(json.loads(body)["connection"]["enabled"])
                self.assertFalse(self.api.model_cards.is_enabled(model_id))
                status, body = request("GET", "/ui/ultra-chat/capability")
                self.assertEqual(status, 200)
                self.assertNotIn(model_id, {row["model_id"] for row in json.loads(body)["turn_test"]["models"]})
            exchange.assert_not_called()

    def test_provider_destination_is_server_owned(self):
        with self.assertRaises(ApiError):
            self.save(base_url="https://example.invalid/v1")
        self.assertFalse(self.api.model_cards.settings_path.exists())
        self.assertEqual(self.save()["base_url"], "https://foundation-models.api.cloud.ru/v1")

    def test_corrupt_encrypted_blob_and_private_dacl(self):
        from web_alarm.colibri_bridge_transport import _windows_private_acl
        self.save()
        path = next(self.root.rglob("*.dpapi"))
        _windows_private_acl(path.parent)
        _windows_private_acl(path)
        path.write_bytes(b"offline-corrupt-blob")
        current = self.api.dispatch("GET", URL)[1]
        self.assertFalse(current["connection"]["credential_present"])
        self.assertEqual(current["connection"]["state"], "CREDENTIAL_REQUIRES_REVIEW")
        self.assertEqual(len(self.api.ultra_connections.catalog()["columns"]["api"]["connections"]), 7)

    def test_reparse_storage_refused_before_secret_write(self):
        import _winapi
        directory = self.api.model_cards.settings_path.parent
        directory.mkdir(parents=True)
        neighbor = self.root / "isolated-neighbor"
        neighbor.mkdir()
        _winapi.CreateJunction(str(neighbor), str(directory / "external-api-secrets"))
        with self.assertRaises(ApiError):
            self.save()
        self.assertEqual(list(neighbor.iterdir()), [])
        self.assertFalse(self.api.model_cards.settings_path.exists())

    def test_invalid_schema_and_identity_preserve_bytes(self):
        self.save()
        p = self.api.model_cards.settings_path
        original = json.loads(p.read_bytes())
        for change in ({"schema": "malformed"}, {"external_api": {**original["external_api"], "credential_id": "bad"}}):
            corrupt = json.dumps({**original, **change}).encode()
            p.write_bytes(corrupt)
            with self.assertRaises(ApiError):
                self.api.dispatch("GET", URL)
            with self.assertRaises(ApiError):
                self.save(base_revision=1)
            self.assertEqual(p.read_bytes(), corrupt)

    def test_cleanup_failure_is_reported_after_commit(self):
        self.save()
        original = next(self.root.rglob("*.dpapi"))
        unlink = Path.unlink

        def fail_old(path, *args, **kwargs):
            if path == original:
                raise PermissionError("synthetic cleanup error")
            return unlink(path, *args, **kwargs)

        with patch.object(Path, "unlink", fail_old):
            outcome = self.api.dispatch("POST", URL, {"base_revision": 1, "delete": True})[1]
        self.assertIsNone(outcome["connection"])
        self.assertFalse(outcome["old_credential_cleanup"])
        self.assertTrue(original.exists())
        self.assertFalse(CANARY.encode() in original.read_bytes())

    def test_s2_policy_boundary(self):
        import test_rt002_s2_budget_policy as s2
        self.maxDiff = None
        sources, packages = s2.policy_isolation_sources()
        result = s2.policy_import_audit(sources, packages=packages, required_entrypoints=s2.POLICY_ENTRYPOINTS)
        self.assertEqual(result["issues"], [])
