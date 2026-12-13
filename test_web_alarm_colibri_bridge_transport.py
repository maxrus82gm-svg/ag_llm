"""Independent WUA-side tests, no network or live profile."""
import hashlib
import json
import os
import threading
import time
import unittest
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

import httpx

from web_alarm.colibri_bridge_transport import (
    BridgeFault, Contract, SSEDecoder, OfflineColibriTransport, ReadOnlyColibriTransport,
    StandardColibriTransport,
    strict_json, canonical,
    _discover,
)


def windows_process_user():
    import win32api
    import win32con
    import win32security as acl

    token = acl.OpenProcessToken(win32api.GetCurrentProcess(), win32con.TOKEN_QUERY)
    try:
        return acl.GetTokenInformation(token, acl.TokenUser)[0]
    finally:
        token.Close()


def protect(path, *, public=False):
    """Make the actual fixture ACL match the consumer's production requirements."""
    if os.name != "nt":
        path.chmod((0o700 if path.is_dir() else 0o600) | (0o004 if public else 0))
        return
    import win32con
    import win32security as acl

    # Elevated Windows tokens may create files with a group as the default owner.
    # Discovery requires TokenUser both as owner and as the private DACL grantee.
    actor = windows_process_user()
    dacl = acl.ACL()
    dacl.AddAccessAllowedAce(acl.ACL_REVISION, win32con.GENERIC_ALL, actor)
    if public:
        everyone = acl.CreateWellKnownSid(acl.WinWorldSid, None)
        dacl.AddAccessAllowedAce(acl.ACL_REVISION, win32con.GENERIC_READ, everyone)
    acl.SetNamedSecurityInfo(str(path), acl.SE_FILE_OBJECT,
                             acl.OWNER_SECURITY_INFORMATION | acl.DACL_SECURITY_INFORMATION
                             | acl.PROTECTED_DACL_SECURITY_INFORMATION, actor, None, dacl, None)


class DecodeTests(unittest.TestCase):
    def test_split_utf8_multiline_comments_crlf(self):
        text = ': heartbeat\r\nevent: delta\r\nid: 1\r\ndata: {"type":"delta",\r\ndata: "text":"Привет 🌊","sequence":1}\r\n\r\n'
        dec = SSEDecoder()
        events = []
        for b in text.encode("utf-8"):
            events.extend(dec.feed(bytes([b])))
        dec.eof()
        self.assertEqual(events, [("delta", "1", {"type":"delta","text":"Привет 🌊","sequence":1})])

    def test_malformed_and_truncated_refuse(self):
        for raw in (b'event: meta\nevent: delta\nid: 0\ndata: {}\n\n',
                    b'event: delta\nid: 0\ndata: {"a":1,"a":2}\n\n',
                    b'event: delta\nid: 0\ndata: \xff\n\n',
                    b'event: delta\nid: 0\ndata: {}\n'):
            with self.subTest(raw=raw), self.assertRaises(BridgeFault):
                d = SSEDecoder()
                list(d.feed(raw))
                d.eof()

    def test_usage_raw_nullable_and_derived(self):
        c = Contract()
        u = dict(status="partial",source="provider_and_derived_total",prompt_basis="unknown",
                 prompt_tokens=0,completion_tokens=7,total_tokens=7,reasoning_tokens=None,cached_prompt_tokens=None)
        self.assertEqual(c.check("Usage",u),u)
        for bad in ({**u,"total_tokens":8}, {**u,"status":"reported"},
                    {**u,"reasoning_tokens":8}, {**u,"prompt_tokens":True}):
            with self.subTest(bad=bad), self.assertRaises(BridgeFault):
                c.check("Usage",bad)
        raw = {**u,"source":"unavailable","status":"unavailable",**{k:None for k in
            ("prompt_tokens","completion_tokens","total_tokens","reasoning_tokens","cached_prompt_tokens")}}
        self.assertEqual(c.check("Usage",raw),raw)

    def test_discovery_strict_loopback_and_expected_identity(self):
        with TemporaryDirectory() as td:
            p = Path(td).resolve()
            protect(p)
            token = p/"bridge-wua.token"
            token.write_text("X"*64,encoding="ascii")
            protect(token)
            d = p/"bridge-discovery.json"
            value=dict(bridge_id="a"*32,protocol_version="1.0.0",origin="http://127.0.0.1:12345",
                       credential_ref="bridge-wua.token",launch_identity="b"*32)
            for delta in ({"origin":"http://localhost:12345"},{"origin":"http://127.0.0.1:12345@evil.test"},
                          {"origin":"http://127.0.0.1:65536"},{"bridge_id":"c"*32},
                          {"protocol_version":"2.0.0"},{"credential_ref":"../token"},
                          {"launch_identity":"not-an-id"}):
                d.write_bytes(canonical({**value,**delta}));protect(d)
                with self.subTest(delta=delta),self.assertRaises(BridgeFault):
                    _discover(p,"a"*32)
            d.write_bytes(canonical(value))
            self.assertNotIn("X"*64,repr(_discover(p,"a"*32)))
        with self.assertRaises(BridgeFault):
            OfflineColibriTransport(Path(__file__).parent,expected_bridge_id="a"*32)


class ReadOnlyCatalogTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(prefix="colcat_")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.profile = self.root / "profile"
        self.profile.mkdir()
        protect(self.profile)
        self.bridge_id = "a" * 32
        self.token = self.profile / "bridge-wua.token"
        self.token.write_text("X" * 64, encoding="ascii")
        protect(self.token)
        self.discovery = {"bridge_id": self.bridge_id, "protocol_version": "1.0.0",
                          "origin": "http://127.0.0.1:12345", "credential_ref": self.token.name,
                          "launch_identity": "b" * 32}
        self.write_discovery()
        self.transport = ReadOnlyColibriTransport(self.profile, expected_bridge_id=self.bridge_id)
        contract = Contract()
        schemas = contract.components["schemas"]
        self.targets = []
        for n in ("1", "2"):
            t = dict(bridge_id=self.bridge_id, manager_id="mgr" + n, manager_name="Manager " + n,
                     slot_id="slot-" + n, model_key="key-" + n, model_id="engine-" + n, instance_id=n * 32,
                     model_revision=None, display_name="Shared model", status="READY",
                     execution_mode="CPU", engine=None, engine_version=None, allowed_operations=["chat"],
                     capabilities={k: "unsupported" for k in schemas["Capabilities"]["required"]},
                     limits=dict.fromkeys(schemas["Limits"]["required"]),
                     launch_configuration=dict.fromkeys(schemas["LaunchConfiguration"]["required"]))
            t["capabilities"]["streaming"] = "supported"
            t["launch_configuration"]["configuration_lab"] = "unsupported"
            identity = [self.bridge_id, t["manager_id"], t["slot_id"], t["model_key"]]
            t["target_id"] = "tgt_" + hashlib.sha256(json.dumps(identity, separators=(",", ":")).encode()).hexdigest()
            contract.check("Target", t)
            self.targets.append(t)
        self.calls = []
        self.offline = False
        self.respond = None
        physical = httpx.Client

        def client(**kwargs):
            self.assertFalse(kwargs["follow_redirects"])
            self.assertFalse(kwargs["trust_env"])
            return physical(transport=httpx.MockTransport(self.handle), **kwargs)

        mock = patch("web_alarm.colibri_bridge_transport.httpx.Client", side_effect=client)
        self.addCleanup(mock.stop)
        mock.start()

    def write_discovery(self, **changes):
        path = self.profile / "bridge-discovery.json"
        path.write_bytes(canonical({**self.discovery, **changes}))
        protect(path)

    def test_standard_execution_primitive_requires_pinned_launch_and_private_discovery(self):
        launch = (self.discovery["origin"], self.discovery["launch_identity"])
        protect(self.profile / "bridge-discovery.json")
        with self.assertRaisesRegex(BridgeFault, "identity_mismatch"):
            StandardColibriTransport(self.profile, expected_bridge_id=self.bridge_id,
                                     expected_launch=(launch[0], "c" * 32))
        self.assertEqual(self.calls, [])
        self.respond = lambda: self._wire_catalog_response(health={"permissions": ["read"]})
        with self.assertRaisesRegex(BridgeFault, "chat_permission_required"):
            StandardColibriTransport(self.profile, expected_bridge_id=self.bridge_id,
                                     expected_launch=launch)
        self.assertEqual(self.calls, [("GET", "/bridge/v1/health")])
        self.calls.clear()
        self.respond = None
        transport = StandardColibriTransport(self.profile, expected_bridge_id=self.bridge_id,
                                             expected_launch=launch)
        self.assertEqual(self.calls, [("GET", "/bridge/v1/health")])
        self.assertTrue(callable(transport.prepare) and callable(transport.run))
        self.calls.clear()
        with self.assertRaisesRegex(BridgeFault, "model_disabled"):
            transport.prepare(request_id="d" * 32, target_id=self.targets[0]["target_id"],
                              messages=[{"role": "user", "content": "offline"}],
                              conversation_id="chat-id", turn_id="turn-id", enabled_targets=set())
        self.assertEqual(self.calls, [])
        with self.assertRaisesRegex(BridgeFault, "stale_instance"):
            transport.prepare(request_id="d" * 32, target_id=self.targets[0]["target_id"],
                              messages=[{"role": "user", "content": "offline"}],
                              conversation_id="chat-id", turn_id="turn-id",
                              enabled_targets={self.targets[0]["target_id"]},
                              expected_instance_id="f" * 32)
        self.assertEqual(self.calls, [("GET", "/bridge/v1/health"), ("GET", "/bridge/v1/models")])
        self.calls.clear()
        self.write_discovery(launch_identity="c" * 32)
        protect(self.profile / "bridge-discovery.json")
        with self.assertRaisesRegex(BridgeFault, "identity_mismatch"):
            transport.catalog()
        self.assertEqual(self.calls, [])
        self.write_discovery()
        protect(self.profile / "bridge-discovery.json")
        protect(self.token, public=True)
        try:
            with self.assertRaisesRegex(BridgeFault, "unsafe_discovery"):
                transport.catalog()
        finally:
            protect(self.token)
        self.assertEqual(self.calls, [])
    def handle(self, request):
        self.calls.append((request.method, request.url.path))
        self.assertEqual(request.url.host, "127.0.0.1")
        self.assertEqual(request.headers["Authorization"], "Bearer " + "X" * 64)
        self.assertEqual(request.read(), b"")
        self.assertEqual(request.method, "GET")
        if self.offline:
            raise httpx.ConnectError("synthetic disconnect")
        if self.respond is not None:
            return self.respond()
        common = dict(bridge_id=self.bridge_id, protocol_version="1.0.0", catalog_revision="mock-r1")
        if request.url.path == "/bridge/v1/health":
            value = {**common, "status": "READY", "permissions": ["read", "chat"],
                     "capabilities": dict.fromkeys(("detached_generation", "replay", "model_control"), "unsupported")}
        else:
            self.assertEqual(request.url.path, "/bridge/v1/models")
            value = {**common, "targets": self.targets}
        return httpx.Response(200, headers={"content-type": "application/json"},
                              stream=httpx.ByteStream(canonical(value)))

    def test_only_health_and_models_get_with_empty_body(self):
        for name in ("prepare", "run", "status", "cancel", "start", "stop"):
            self.assertFalse(hasattr(self.transport, name), name)
        for path, schema, body in (("/health", "Health", {}), ("/models", "Catalog", b""),
                                   ("/health?x=1", "Health", None),
                                   ("/requests/id", "RequestStatus", None), ("/chat/cancel", "CancelResponse", {}),
                                   ("/models", "Health", None), ("/chat/stream", "Event", None)):
            with self.subTest(path=path), self.assertRaisesRegex(BridgeFault, "readonly_route_refused"):
                self.transport._json(path, schema, body)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.transport.catalog()["targets"], self.targets)
        self.assertEqual(self.calls, [("GET", "/bridge/v1/health"), ("GET", "/bridge/v1/models")])

    def _wire_catalog_response(self, *, health=None, catalog=None):
        # Real transport + pinned schema; only the HTTP boundary is synthetic.
        common = dict(bridge_id=self.bridge_id, protocol_version="1.0.0",
                      catalog_revision="mock-r1")
        if self.calls[-1][1] == "/bridge/v1/health":
            value = dict(common, status="READY", permissions=["read", "chat"],
                         capabilities=dict.fromkeys(("detached_generation", "replay", "model_control"), "unsupported"))
            value.update(health or {})
        else:
            self.assertEqual(self.calls[-1][1], "/bridge/v1/models")
            value = dict(common, targets=self.targets)
            value.update(catalog or {})
        return httpx.Response(200, headers={"content-type": "application/json"},
                              stream=httpx.ByteStream(canonical(value)))

    def test_bridge_v1_rejects_injected_occupancy_at_wire_boundary(self):
        # READY is not an occupancy proof; raw scheduler fields are not Bridge v1.
        for route in ("health", "models"):
            for field in ("active", "queued", "capacity", "active_request_count", "queued_request_count"):
                with self.subTest(route=route, field=field):
                    self.calls.clear()
                    self.respond = lambda: self._wire_catalog_response(
                        health={field: 0} if route == "health" else None,
                        catalog={field: 0} if route == "models" else None)
                    with self.assertRaisesRegex(BridgeFault, "^protocol_error$"):
                        self.transport.catalog()
                    expected = [("GET", "/bridge/v1/health")]
                    if route == "models":
                        expected.append(("GET", "/bridge/v1/models"))
                    self.assertEqual(self.calls, expected)

    def test_catalog_refuses_missing_read_grant_before_models(self):
        self.respond = lambda: self._wire_catalog_response(health={"permissions": ["chat"]})
        with self.assertRaisesRegex(BridgeFault, "^identity_mismatch$"):
            self.transport.catalog()
        self.assertEqual(self.calls, [("GET", "/bridge/v1/health")])

    def test_catalog_refuses_chat_without_chat_grant(self):
        self.respond = lambda: self._wire_catalog_response(health={"permissions": ["read"]})
        with self.assertRaisesRegex(BridgeFault, "^identity_mismatch$"):
            self.transport.catalog()
        self.assertEqual(self.calls, [("GET", "/bridge/v1/health"), ("GET", "/bridge/v1/models")])

    def test_catalog_refuses_duplicate_target(self):
        self.respond = lambda: self._wire_catalog_response(catalog={"targets": [self.targets[0], self.targets[0]]})
        with self.assertRaisesRegex(BridgeFault, "^identity_mismatch$"):
            self.transport.catalog()
        self.assertEqual(self.calls, [("GET", "/bridge/v1/health"), ("GET", "/bridge/v1/models")])

    def test_catalog_refuses_target_key_not_bound_to_identity(self):
        forged = dict(self.targets[0], manager_id="another-manager")
        self.respond = lambda: self._wire_catalog_response(catalog={"targets": [forged]})
        with self.assertRaisesRegex(BridgeFault, "^identity_mismatch$"):
            self.transport.catalog()
        self.assertEqual(self.calls, [("GET", "/bridge/v1/health"), ("GET", "/bridge/v1/models")])

    def test_degraded_health_may_include_ready_targets(self):
        # Other Managers can be offline while a specific target is READY.
        self.respond = lambda: self._wire_catalog_response(health={"status": "DEGRADED"})
        self.assertEqual(self.transport.catalog()["targets"], self.targets)
        self.assertEqual(self.calls, [("GET", "/bridge/v1/health"), ("GET", "/bridge/v1/models")])

    @unittest.skipUnless(os.name == "nt", "Windows security descriptors")
    def test_windows_fixture_owner_and_protected_dacl_match_process_user(self):
        import win32security as acl

        actor = windows_process_user()
        flags = acl.OWNER_SECURITY_INFORMATION | acl.DACL_SECURITY_INFORMATION
        for path in (self.profile, self.profile / "bridge-discovery.json", self.token):
            with self.subTest(file=path.name):
                descriptor = acl.GetNamedSecurityInfo(str(path), acl.SE_FILE_OBJECT, flags)
                self.assertEqual(descriptor.GetSecurityDescriptorOwner(), actor)
                self.assertTrue(descriptor.GetSecurityDescriptorControl()[0] & acl.SE_DACL_PROTECTED)
                dacl = descriptor.GetSecurityDescriptorDacl()
                self.assertEqual(dacl.GetAceCount(), 1)
                ace, _, grantee = dacl.GetAce(0)
                self.assertEqual(ace, (acl.ACCESS_ALLOWED_ACE_TYPE, 0))
                self.assertEqual(grantee, actor)

    @unittest.skipUnless(os.name == "nt", "Windows security descriptors")
    def test_windows_foreign_owner_is_refused_with_an_otherwise_private_dacl(self):
        import win32security as acl

        foreign = acl.CreateWellKnownSid(acl.WinBuiltinAdministratorsSid, None)
        self.assertNotEqual(foreign, windows_process_user())
        read_security_info = acl.GetNamedSecurityInfo
        for subject in (self.profile, self.profile / "bridge-discovery.json", self.token):
            def read_with_foreign_owner(name, kind, flags):
                descriptor = read_security_info(name, kind, flags)
                if Path(name) != subject:
                    return descriptor
                # Restricted Windows accounts cannot assign a foreign owner to
                # a file. Change only the owner in a native descriptor with the
                # real on-disk DACL, leaving production's decisions intact.
                alternate = acl.SECURITY_DESCRIPTOR()
                alternate.SetSecurityDescriptorOwner(foreign, False)
                alternate.SetSecurityDescriptorDacl(True, descriptor.GetSecurityDescriptorDacl(), False)
                return alternate

            with self.subTest(file=subject.name), patch.object(
                    acl, "GetNamedSecurityInfo", side_effect=read_with_foreign_owner):
                with self.assertRaisesRegex(BridgeFault, "unsafe_discovery"):
                    self.transport.catalog()
                self.assertEqual(self.calls, [])

    def test_discovery_acl_origin_and_launch_identity_refuse_before_http(self):
        with self.assertRaisesRegex(BridgeFault, "unsafe_profile"):
            ReadOnlyColibriTransport("relative", expected_bridge_id=self.bridge_id)
        for changes, code in (({"bridge_id": "c" * 32}, "identity_mismatch"),
                              ({"origin": "http://10.1.2.3:12345"}, "unsafe_origin")):
            self.write_discovery(**changes)
            with self.assertRaisesRegex(BridgeFault, code):
                self.transport.catalog()
        self.write_discovery()
        protect(self.token, public=True)
        try:
            with self.assertRaisesRegex(BridgeFault, "unsafe_discovery"):
                self.transport.catalog()
        finally:
            protect(self.token)
        alias = self.profile / "duplicate-token"
        os.link(self.token, alias)
        try:
            with self.assertRaisesRegex(BridgeFault, "unsafe_discovery"):
                self.transport.catalog()
        finally:
            alias.unlink()
        self.assertEqual(self.calls, [])
        self.transport.catalog()
        self.calls.clear()
        self.write_discovery(launch_identity="c" * 32)
        with self.assertRaisesRegex(BridgeFault, "identity_mismatch"):
            self.transport.catalog()
        self.assertEqual(self.calls, [])

    def test_redirect_and_invalid_instance_are_refused(self):
        self.respond = lambda: httpx.Response(303, headers={"location": "http://127.0.0.1:1/bridge/v1/health"})
        with self.assertRaisesRegex(BridgeFault, "redirect_refused"):
            self.transport.catalog()
        self.assertEqual(self.calls, [("GET", "/bridge/v1/health")])
        self.calls.clear()
        self.respond = None
        self.targets[0]["instance_id"] = "not-an-instance"
        with self.assertRaisesRegex(BridgeFault, "protocol_error"):
            self.transport.catalog()
        self.assertEqual(len(self.calls), 2)

    def test_catalog_projection_is_read_only_and_keeps_stale_targets(self):
        from web_alarm.server import WebAlarmApi, create_server
        from web_alarm.standard_live import prepare_personal_chat
        import context_storage as core

        api = WebAlarmApi(self.root / "registry")
        self.assertEqual(api.dispatch("GET", "/ultra/connections")[1]["columns"]["local_llm"]["state"], "NOT_CONNECTED")
        api.dispatch("GET", "/ultra/model-cards")
        self.assertEqual(self.calls, [])
        api.ultra_connections.bind_readonly_colibri(self.transport)
        self.assertEqual(self.calls, [])
        with self.assertRaises(ValueError):
            api.ultra_connections.bind_offline_colibri(self.transport)
        ws, local_root, _ = prepare_personal_chat(api)
        chat_id = core.list_chats_bounded(local_root)["chats"][0]["chat_id"]
        server = create_server(api, host="127.0.0.1", port=0)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 5)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        def request(method, path, body=None, headers=None):
            conn = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            try:
                conn.request(method, path, body=json.dumps(body) if body is not None else None,
                             headers={"Content-Type": "application/json", **(headers or {})})
                response = conn.getresponse()
                return response.status, json.loads(response.read())
            finally:
                conn.close()

        cap = request("GET", "/ui/ultra-chat/capability")[1]["turn_test"]
        self.assertFalse(any(m.get("is_local") for m in cap["models"]))
        self.assertEqual(self.calls, [])
        column = request("GET", "/ultra/connections")[1]["columns"]["local_llm"]
        self.assertEqual(column["mode"], "READ_ONLY")
        self.assertEqual({m["manager_name"] for m in column["connections"]}, {"Manager 1", "Manager 2"})
        self.assertTrue(all(not m["selectable"] and m["availability"] == "READY" for m in column["connections"]))
        cards = [c for c in request("GET", "/ultra/model-cards")[1]["cards"] if c["is_local"]]
        self.assertEqual([c["api"]["reason"] for c in cards], ["LOCAL_CATALOG_ONLY"] * 2)
        self.assertEqual([c["api"]["indicator"] for c in cards], ["UNKNOWN"] * 2)
        for card, target in zip(cards, self.targets):
            for key in ("target_id", "instance_id", "model_id", "manager_name", "slot_id", "status",
                        "execution_mode", "capabilities", "limits"):
                self.assertEqual(card["local_target"][key], target[key])
        trace = list(self.calls)
        cap = request("GET", "/ui/ultra-chat/capability")[1]["turn_test"]
        local_models = [m for m in cap["models"] if m.get("is_local")]
        self.assertEqual(len(local_models), 2)
        self.assertTrue(all(m["availability"] == "UNAVAILABLE" for m in local_models))
        write = request("GET", "/ui/ultra-chat/write-capability")[1]["ultra_chat_write"]
        headers = {write["header"]: write["token"], "Origin": f"http://127.0.0.1:{server.server_port}"}
        base = f"/ultra/chat/workspaces/{ws.workspace_id}/chats/{chat_id}"
        ref = self.targets[0]["target_id"]
        self.assertEqual(request("POST", base + "/model", {"model_ref": ref}, headers)[0], 400)
        self.assertEqual(request("POST", base + "/turns", {"model_ref": ref, "text": "synthetic",
                         "idempotency_key": uuid4().hex}, headers)[0], 403)
        def evidence():
            mc = api.model_cards
            return [path.read_bytes() if path.exists() else None
                    for path in (mc.settings_path, mc.checks_path, mc.view_path)]

        before = evidence()
        status, refused = request("POST", f"/ultra/model-cards/{ref}/check", {}, headers)
        self.assertEqual(status, 409)
        self.assertEqual(refused["error"]["code"], "check_refused")
        self.assertEqual(evidence(), before)
        self.assertEqual(self.calls, trace)
        self.offline = True
        column = request("GET", "/ultra/connections")[1]["columns"]["local_llm"]
        self.assertEqual((column["state"], column["reason"]), ("UNAVAILABLE", "transport_error"))
        self.assertEqual({m["model_id"] for m in column["connections"]}, {t["target_id"] for t in self.targets})
        self.assertTrue(all(m["availability"] == "UNKNOWN" and not m["selectable"] for m in column["connections"]))
        self.assertEqual(api.ultra_connections.enabled_local_targets(), set())


    def test_managed_binding_restart_stale_reconnect_and_disconnect(self):
        from web_alarm.ultra_connections import UltraConnections
        root = self.root / "studio"
        connections = UltraConnections(root)
        manager = connections.managed_client()
        self.assertIsNone(manager.status()["binding"])
        body = {"profile": str(self.profile), "bridge_id": self.bridge_id}
        self.assertEqual(manager.act("connect", body)["state"], "AVAILABLE")
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(len(connections.catalog()["columns"]["local_llm"]["connections"]), 2)
        self.assertEqual(connections.enabled_local_targets(), set())
        self.assertEqual(len(self.calls), 2)
        saved = json.loads(manager.store.path.read_text(encoding="utf-8"))
        self.assertEqual(set(saved["binding"]), {"profile", "bridge_id", "auto_connect"})
        self.assertNotIn("X" * 64, manager.store.path.read_text(encoding="utf-8"))
        fresh = UltraConnections(root)
        restored = fresh.managed_client()
        self.assertEqual(restored.status()["state"], "AVAILABLE")
        self.assertEqual(len(self.calls), 4)
        self.write_discovery(launch_identity="c" * 32)
        self.assertEqual(restored.act("refresh", {})["state"], "AVAILABLE")
        self.assertEqual(len(self.calls), 6)
        local = fresh.catalog()["columns"]["local_llm"]
        self.assertEqual(len(local["connections"]), 2)
        self.assertTrue(all(not m["selectable"] for m in local["connections"]))
        self.assertEqual(restored.act("disconnect", {"confirmation": "DISCONNECT COLIBRI"})["state"], "DISCONNECTED")
        self.assertEqual(UltraConnections(root).managed_client().status()["binding"]["profile"], str(self.profile))
        self.assertEqual(restored.act("delete", {"confirmation": "DELETE COLIBRI"})["state"], "NOT_CONNECTED")
        self.assertIsNone(UltraConnections(root).managed_client().status()["binding"])
        self.assertEqual(len(self.calls), 6)

    def test_trusted_binding_recovers_new_launch_and_disconnect_requires_new_consent(self):
        from web_alarm.ultra_connections import UltraConnections
        root = self.root / "recovery"
        manager = UltraConnections(root).managed_client()
        body = {"profile": str(self.profile), "bridge_id": self.bridge_id}
        self.assertEqual(manager.act("connect", body)["state"], "AVAILABLE")
        self.write_discovery(origin="http://127.0.0.1:23456", launch_identity="c" * 32)
        fresh = UltraConnections(root)
        restored = fresh.managed_client().status()
        self.assertEqual(restored["state"], "AVAILABLE")
        self.assertEqual(len(fresh.catalog()["columns"]["local_llm"]["connections"]), 2)
        disconnected = fresh.managed_client().act("disconnect", {"confirmation": "DISCONNECT COLIBRI"})
        self.assertEqual(disconnected["state"], "DISCONNECTED")
        self.assertEqual(disconnected["binding"]["profile"], str(self.profile))
        self.write_discovery(origin="http://127.0.0.1:34567", launch_identity="d" * 32)
        self.assertEqual(UltraConnections(root).managed_client().status()["state"], "DISCONNECTED")
        self.assertEqual(UltraConnections(root).managed_client().act("delete", {"confirmation": "DELETE COLIBRI"})["state"], "NOT_CONNECTED")

    def test_standard_degraded_health_keeps_ready_target_addressable(self):
        launch = (self.discovery["origin"], self.discovery["launch_identity"])
        self.respond = lambda: self._wire_catalog_response(health={"status": "DEGRADED"})
        transport = StandardColibriTransport(self.profile, expected_bridge_id=self.bridge_id,
                                             expected_launch=launch)
        self.assertEqual(len(transport.catalog()["targets"]), 2)

    def test_auto_recovery_after_temporary_offline_preserves_trust(self):
        from web_alarm.ultra_connections import UltraConnections
        root = self.root / "temporary"
        body = {"profile": str(self.profile), "bridge_id": self.bridge_id}
        UltraConnections(root).managed_client().act("connect", body)
        manager = UltraConnections(root).managed_client()
        self.assertEqual(manager.status()["state"], "AVAILABLE")
        saved = manager.store.path.read_bytes()
        self.offline = True
        self.assertEqual(manager.act("refresh", {})["state"], "UNAVAILABLE")
        reg, targets, state = manager.connections.registry_snapshot(refresh=False)
        self.assertEqual((state, len(targets)), ("UNAVAILABLE", 2))
        self.assertTrue(all(not spec.enabled for spec in reg.list_model_specs() if spec.is_local))
        self.assertEqual(manager.store.path.read_bytes(), saved)
        self.offline = False
        time.sleep(1.05)
        self.assertEqual(manager.status()["state"], "AVAILABLE")
        self.assertEqual(manager.store.path.read_bytes(), saved)

    def test_late_catalog_cannot_restore_after_disconnect(self):
        from web_alarm.ultra_connections import UltraConnections
        root = self.root / "late"
        body = {"profile": str(self.profile), "bridge_id": self.bridge_id}
        UltraConnections(root).managed_client().act("connect", body)
        manager = UltraConnections(root).managed_client()
        entered, release = threading.Event(), threading.Event()
        original = manager._read
        def delayed(candidate):
            entered.set()
            self.assertTrue(release.wait(5))
            return original(candidate)
        with patch.object(manager, "_read", side_effect=delayed):
            result = []
            worker = threading.Thread(target=lambda: result.append(manager.status()))
            worker.start()
            self.assertTrue(entered.wait(5))
            self.assertEqual(manager.act("disconnect", {"confirmation": "DISCONNECT COLIBRI"})["state"], "DISCONNECTED")
            release.set(); worker.join(5)
            self.assertFalse(worker.is_alive())
        self.assertEqual(result[0]["state"], "DISCONNECTED")
        self.assertEqual(UltraConnections(root).managed_client().status()["state"], "DISCONNECTED")

    def test_reconcile_overlap_keeps_first_success_and_one_probe(self):
        """Permanent WEB43 H59 oracle: first success survives later ordinary poll."""
        from concurrent.futures import ThreadPoolExecutor
        from types import SimpleNamespace
        from web_alarm.ultra_connections import UltraConnections
        root = self.root / "single-flight"
        UltraConnections(root).managed_client().act("connect", {
            "profile": str(self.profile), "bridge_id": self.bridge_id})
        manager = UltraConnections(root).managed_client()
        clock = [100.0]
        first_entered, release_first = threading.Event(), threading.Event()
        second_entered, release_second = threading.Event(), threading.Event()
        calls = []
        count_lock = threading.Lock()
        original = manager._read

        def delayed(candidate):
            with count_lock:
                calls.append(candidate)
                number = len(calls)
            if number == 1:
                first_entered.set()
                if not release_first.wait(10):
                    raise AssertionError("first barrier timeout")
            else:
                second_entered.set()
                if not release_second.wait(10):
                    raise AssertionError("second barrier timeout")
            return original(candidate)

        with patch("web_alarm.colibri_binding.time", SimpleNamespace(monotonic=lambda: clock[0])), \
                patch.object(manager, "_read", side_effect=delayed):
            with ThreadPoolExecutor(max_workers=2) as pool:
                try:
                    first = pool.submit(manager.status)
                    self.assertTrue(first_entered.wait(5))
                    clock[0] += 1.1
                    second = pool.submit(manager.status)
                    overlap = second_entered.wait(2)
                    if not overlap:
                        self.assertEqual(second.result(timeout=5)["state"], "UNAVAILABLE")
                    release_first.set()
                    first_result = first.result(timeout=8)
                    print("H59_OVERLAP", overlap, "FIRST_RESULT", first_result["state"], "PROBES", len(calls))
                    self.assertEqual(first_result["state"], "AVAILABLE",
                                     "successful earlier read must not be discarded merely by later polling")
                finally:
                    release_first.set()
                    release_second.set()
        self.assertEqual(second.result(timeout=8)["state"], "UNAVAILABLE")
        self.assertEqual(len(calls), 1)
        self.assertFalse(second_entered.is_set())
        self.assertEqual(manager.status()["state"], "AVAILABLE")

    def test_slow_probe_coalesces_repeated_and_forced_reads_without_queue(self):
        from web_alarm.ultra_connections import UltraConnections
        root = self.root / "slow-coalesced"
        UltraConnections(root).managed_client().act("connect", {
            "profile": str(self.profile), "bridge_id": self.bridge_id})
        manager = UltraConnections(root).managed_client()
        clock = [100.0]
        entered, release, completed = threading.Event(), threading.Event(), threading.Event()
        calls, outcomes = [], []
        original = manager._read

        def delayed(candidate):
            calls.append(candidate)
            if len(calls) == 1:
                entered.set()
                if not release.wait(5):
                    raise AssertionError("probe was not released")
            return original(candidate)

        def first_read():
            try:
                outcomes.append(manager.status())
            finally:
                completed.set()

        with patch("web_alarm.colibri_binding.time.monotonic", side_effect=lambda: clock[0]), \
                patch.object(manager, "_read", side_effect=delayed):
            worker = threading.Thread(target=first_read)
            try:
                worker.start()
                self.assertTrue(entered.wait(5))
                for tick in range(102, 122, 2):
                    clock[0] = float(tick)
                    self.assertEqual(manager.status()["state"], "UNAVAILABLE")
                self.assertEqual(manager.act("refresh", {})["state"], "UNAVAILABLE")
                self.assertEqual(len(calls), 1)
            finally:
                release.set()
                worker.join(5)
            self.assertTrue(completed.is_set())
            self.assertEqual(outcomes[0]["state"], "AVAILABLE")
            self.assertEqual(len(calls), 1)
            # A later deliberate refresh is a new bounded probe, not a queued storm.
            self.assertEqual(manager.act("refresh", {})["state"], "AVAILABLE")
            self.assertEqual(len(calls), 2)

    def test_probe_errors_release_single_flight_and_allow_recovery(self):
        from web_alarm.ultra_connections import UltraConnections
        root = self.root / "flight-error"
        UltraConnections(root).managed_client().act("connect", {
            "profile": str(self.profile), "bridge_id": self.bridge_id})
        manager = UltraConnections(root).managed_client()
        clock, calls = [100.0], []
        original = manager._read

        def flaky(candidate):
            calls.append(candidate)
            if len(calls) == 1:
                raise RuntimeError("synthetic unexpected probe error")
            if len(calls) == 2:
                raise BridgeFault("transport_error")
            return original(candidate)

        with patch("web_alarm.colibri_binding.time.monotonic", side_effect=lambda: clock[0]), \
                patch.object(manager, "_read", side_effect=flaky):
            with self.assertRaisesRegex(RuntimeError, "synthetic unexpected"):
                manager.status()
            clock[0] = 102.0
            self.assertEqual(manager.status()["state"], "UNAVAILABLE")
            clock[0] = 104.0
            self.assertEqual(manager.status()["state"], "AVAILABLE")
        self.assertEqual(len(calls), 3)
        self.assertEqual(manager.store.load().bridge_id, self.bridge_id)

    def test_late_catalog_cannot_restore_after_delete(self):
        from web_alarm.ultra_connections import UltraConnections
        root = self.root / "late-delete"
        UltraConnections(root).managed_client().act("connect", {
            "profile": str(self.profile), "bridge_id": self.bridge_id})
        manager = UltraConnections(root).managed_client()
        entered, release = threading.Event(), threading.Event()
        original = manager._read
        outcomes = []

        def delayed(candidate):
            targets = original(candidate)
            entered.set()
            if not release.wait(5):
                raise AssertionError("probe was not released")
            return targets

        with patch.object(manager, "_read", side_effect=delayed):
            worker = threading.Thread(target=lambda: outcomes.append(manager.status()))
            try:
                worker.start()
                self.assertTrue(entered.wait(5))
                self.assertEqual(manager.act("delete", {"confirmation": "DELETE COLIBRI"})["state"], "NOT_CONNECTED")
            finally:
                release.set()
                worker.join(5)
        self.assertFalse(worker.is_alive())
        self.assertEqual(outcomes[0]["state"], "NOT_CONNECTED")
        self.assertIsNone(UltraConnections(root).managed_client().status()["binding"])

    def test_explicit_reconnect_supersedes_old_inflight_launch(self):
        from web_alarm.ultra_connections import UltraConnections
        root = self.root / "reconnect-overlap"
        body = {"profile": str(self.profile), "bridge_id": self.bridge_id}
        UltraConnections(root).managed_client().act("connect", body)
        manager = UltraConnections(root).managed_client()
        entered, release = threading.Event(), threading.Event()
        original = manager._read
        outcomes = []

        def delayed(candidate):
            targets = original(candidate)
            if threading.current_thread().name == "old-probe":
                entered.set()
                if not release.wait(5):
                    raise AssertionError("old probe was not released")
            return targets

        with patch.object(manager, "_read", side_effect=delayed):
            worker = threading.Thread(name="old-probe", target=lambda: outcomes.append(manager.status()))
            try:
                worker.start()
                self.assertTrue(entered.wait(5))
                self.write_discovery(origin="http://127.0.0.1:23456", launch_identity="c" * 32)
                self.assertEqual(manager.act("connect", body)["state"], "AVAILABLE")
            finally:
                release.set()
                worker.join(5)
        self.assertFalse(worker.is_alive())
        self.assertEqual(outcomes[0]["state"], "AVAILABLE")
        self.assertEqual(manager.active_launch, ("http://127.0.0.1:23456", "c" * 32))
        self.assertEqual(manager.store.load().bridge_id, self.bridge_id)

    def test_connect_publication_rejects_late_failed_poll(self):
        """Permanent H60 oracle: a prior failed poll cannot undo a committed connect."""
        from concurrent.futures import ThreadPoolExecutor
        from web_alarm.ultra_connections import UltraConnections
        manager = UltraConnections(self.root / "connect-publish").managed_client()
        body = {"profile": str(self.profile), "bridge_id": self.bridge_id}
        self.assertEqual(manager.act("connect", body)["state"], "AVAILABLE")
        connect_entered, release_connect = threading.Event(), threading.Event()
        poll_entered, release_poll = threading.Event(), threading.Event()
        original, count = manager._read, []
        lock = threading.Lock()

        def controlled(candidate):
            with lock:
                count.append(1)
                number = len(count)
            if number == 1:
                result = original(candidate)
                connect_entered.set()
                if not release_connect.wait(10):
                    raise AssertionError("connect barrier timeout")
                return result
            poll_entered.set()
            if not release_poll.wait(10):
                raise AssertionError("poll barrier timeout")
            raise BridgeFault("transport_error")

        with patch.object(manager, "_read", side_effect=controlled):
            with ThreadPoolExecutor(max_workers=2) as pool:
                try:
                    reconnect = pool.submit(manager.act, "connect", body)
                    self.assertTrue(connect_entered.wait(5))
                    poll = pool.submit(manager.act, "refresh", {})
                    self.assertTrue(poll_entered.wait(5))
                    release_connect.set()
                    self.assertEqual(reconnect.result(timeout=8)["state"], "AVAILABLE")
                    release_poll.set()
                    self.assertEqual(poll.result(timeout=8)["state"], "AVAILABLE")
                finally:
                    release_connect.set()
                    release_poll.set()
        self.assertEqual(len(count), 2)
        self.assertEqual(manager._status()["state"], "AVAILABLE")
        self.assertEqual(manager.store.load().bridge_id, self.bridge_id)

    def test_connect_publication_rejects_late_successful_poll(self):
        from concurrent.futures import ThreadPoolExecutor
        from web_alarm.ultra_connections import UltraConnections
        manager = UltraConnections(self.root / "connect-late-success").managed_client()
        body = {"profile": str(self.profile), "bridge_id": self.bridge_id}
        manager.act("connect", body)
        connect_entered, release_connect = threading.Event(), threading.Event()
        poll_entered, release_poll = threading.Event(), threading.Event()
        original, calls = manager._read, []
        lock = threading.Lock()

        def controlled(candidate):
            targets = original(candidate)
            with lock:
                calls.append(candidate)
                number = len(calls)
            entered, release = ((connect_entered, release_connect) if number == 1
                                else (poll_entered, release_poll))
            entered.set()
            if not release.wait(10):
                raise AssertionError("probe barrier timeout")
            return targets

        with patch.object(manager, "_read", side_effect=controlled):
            with ThreadPoolExecutor(max_workers=2) as pool:
                try:
                    reconnect = pool.submit(manager.act, "connect", body)
                    self.assertTrue(connect_entered.wait(5))
                    poll = pool.submit(manager.act, "refresh", {})
                    self.assertTrue(poll_entered.wait(5))
                    release_connect.set()
                    self.assertEqual(reconnect.result(timeout=8)["state"], "AVAILABLE")
                    published = manager.connections._colibri_transport
                    release_poll.set()
                    self.assertEqual(poll.result(timeout=8)["state"], "AVAILABLE")
                finally:
                    release_connect.set()
                    release_poll.set()
        self.assertEqual(len(calls), 2)
        self.assertIs(manager.connections._colibri_transport, published)
        self.assertIsNot(published, calls[1])

    def test_two_explicit_connects_keep_newer_launch(self):
        from concurrent.futures import ThreadPoolExecutor
        from web_alarm.colibri_binding import BindingError
        from web_alarm.ultra_connections import UltraConnections
        manager = UltraConnections(self.root / "two-connects").managed_client()
        body = {"profile": str(self.profile), "bridge_id": self.bridge_id}
        manager.act("connect", body)
        entered, release = threading.Event(), threading.Event()
        original = manager._read
        calls = []
        lock = threading.Lock()

        def controlled(candidate):
            targets = original(candidate)
            with lock:
                calls.append(candidate)
                number = len(calls)
            if number == 1:
                entered.set()
                if not release.wait(10):
                    raise AssertionError("old connect barrier timeout")
            return targets

        with patch.object(manager, "_read", side_effect=controlled):
            with ThreadPoolExecutor(max_workers=1) as pool:
                try:
                    old = pool.submit(manager.act, "connect", body)
                    self.assertTrue(entered.wait(5))
                    self.write_discovery(origin="http://127.0.0.1:23456", launch_identity="c" * 32)
                    self.assertEqual(manager.act("connect", body)["state"], "AVAILABLE")
                finally:
                    release.set()
                with self.assertRaisesRegex(BindingError, "binding_changed"):
                    old.result(timeout=8)
        self.assertEqual(manager.active_launch, ("http://127.0.0.1:23456", "c" * 32))

    def test_disconnect_and_delete_reject_late_explicit_connect(self):
        from concurrent.futures import ThreadPoolExecutor
        from web_alarm.colibri_binding import BindingError
        from web_alarm.ultra_connections import UltraConnections
        body = {"profile": str(self.profile), "bridge_id": self.bridge_id}
        for action, confirmation, expected in (
                ("disconnect", "DISCONNECT COLIBRI", "DISCONNECTED"),
                ("delete", "DELETE COLIBRI", "NOT_CONNECTED")):
            with self.subTest(action=action):
                manager = UltraConnections(self.root / ("late-connect-" + action)).managed_client()
                manager.act("connect", body)
                entered, release = threading.Event(), threading.Event()
                original = manager._read

                def controlled(candidate):
                    targets = original(candidate)
                    entered.set()
                    if not release.wait(10):
                        raise AssertionError("connect barrier timeout")
                    return targets

                with patch.object(manager, "_read", side_effect=controlled):
                    with ThreadPoolExecutor(max_workers=1) as pool:
                        try:
                            pending = pool.submit(manager.act, "connect", body)
                            self.assertTrue(entered.wait(5))
                            self.assertEqual(manager.act(action, {"confirmation": confirmation})["state"], expected)
                        finally:
                            release.set()
                        with self.assertRaisesRegex(BindingError, "binding_changed"):
                            pending.result(timeout=8)
                self.assertEqual(manager.status()["state"], expected)

    def test_failed_connect_preserves_trust_and_later_probe_detects_outage(self):
        from web_alarm.ultra_connections import UltraConnections
        manager = UltraConnections(self.root / "failed-connect").managed_client()
        body = {"profile": str(self.profile), "bridge_id": self.bridge_id}
        manager.act("connect", body)
        saved = manager.store.path.read_bytes()
        with patch.object(manager, "_read", side_effect=BridgeFault("transport_error")):
            with self.assertRaisesRegex(BridgeFault, "transport_error"):
                manager.act("connect", body)
        self.assertEqual(manager.store.path.read_bytes(), saved)
        self.offline = True
        self.assertEqual(manager.act("refresh", {})["state"], "UNAVAILABLE")
        self.offline = False
        self.assertEqual(manager.act("refresh", {})["state"], "AVAILABLE")
        self.assertEqual(manager.store.path.read_bytes(), saved)

    def test_launch_change_during_probe_cannot_publish_stale_catalog(self):
        from web_alarm.ultra_connections import UltraConnections
        root = self.root / "mid-probe-launch"
        body = {"profile": str(self.profile), "bridge_id": self.bridge_id}
        UltraConnections(root).managed_client().act("connect", body)
        manager = UltraConnections(root).managed_client()
        entered, release = threading.Event(), threading.Event()
        original = manager._read
        outcomes = []

        def delayed(candidate):
            targets = original(candidate)
            entered.set()
            if not release.wait(5):
                raise AssertionError("probe was not released")
            return targets

        with patch.object(manager, "_read", side_effect=delayed):
            worker = threading.Thread(target=lambda: outcomes.append(manager.status()))
            try:
                worker.start()
                self.assertTrue(entered.wait(5))
                self.write_discovery(origin="http://127.0.0.1:23456", launch_identity="c" * 32)
            finally:
                release.set()
                worker.join(5)
        self.assertFalse(worker.is_alive())
        self.assertEqual(outcomes[0]["state"], "UNAVAILABLE")
        self.assertIsNone(manager.active_launch)
        self.assertEqual(manager.act("refresh", {})["state"], "AVAILABLE")
        self.assertEqual(manager.active_launch, ("http://127.0.0.1:23456", "c" * 32))

    def test_failed_rebind_and_corrupt_store_never_overwrite(self):
        from web_alarm.colibri_binding import BindingError
        from web_alarm.ultra_connections import UltraConnections
        manager = UltraConnections(self.root / "studio").managed_client()
        body = {"profile": str(self.profile), "bridge_id": self.bridge_id}
        manager.act("connect", body)
        before = manager.store.path.read_bytes()
        self.offline = True
        with self.assertRaises(BridgeFault):
            manager.act("connect", body)
        self.assertEqual(manager.store.path.read_bytes(), before)
        manager.store.path.write_bytes(b'{"schema":1,"binding":null,"token":"bad"}')
        calls = list(self.calls)
        self.assertEqual(manager.status()["reason"], "binding_corrupt")
        with self.assertRaises(BindingError):
            manager.act("disconnect", {"confirmation": "DISCONNECT COLIBRI"})
        self.assertEqual(self.calls, calls)
        self.assertIn(b'"token":"bad"', manager.store.path.read_bytes())

    def test_managed_http_requires_registered_standard_origin_and_write_token(self):
        from types import SimpleNamespace
        from web_alarm.server import WebAlarmApi, create_server
        api = WebAlarmApi(self.root / "registry")
        server = create_server(api, host="127.0.0.1", port=0)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 5)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        def request(method, path, body=None, headers=None):
            conn = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            try:
                conn.request(method, path, body=json.dumps(body) if body is not None else None,
                             headers={"Content-Type": "application/json", **(headers or {})})
                response = conn.getresponse()
                return response.status, json.loads(response.read())
            finally:
                conn.close()
        cap = server.web_alarm_ultra_chat_write_access.capability()
        headers = {cap["header"]: cap["token"], "Origin": f"http://127.0.0.1:{server.server_port}"}
        body = {"profile": str(self.profile), "bridge_id": self.bridge_id}
        self.assertEqual(request("GET", "/ui/colibri")[1], {"available": False})
        self.assertEqual(request("POST", "/ui/colibri/connect", body, headers)[0], 403)
        server.web_alarm_launch = SimpleNamespace(standard=False)
        server.web_alarm_instance = {"profile": "test"}
        self.assertEqual(request("POST", "/ui/colibri/connect", body, headers)[0], 403)
        server.web_alarm_launch = SimpleNamespace(standard=True)
        server.web_alarm_instance = {"profile": "standard"}
        self.assertEqual(request("POST", "/ui/colibri/connect", body, {"Origin": headers["Origin"]})[0], 403)
        self.assertEqual(request("POST", "/ui/colibri/connect", body, {**headers, "Origin": "http://foreign.invalid"})[0], 403)
        self.assertEqual(request("POST", "/ui/colibri/connect", {**body, "token": "bad"}, headers)[0], 409)
        self.assertEqual(self.calls, [])
        self.assertEqual(request("POST", "/ui/colibri/connect", body, headers)[0], 200)
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(request("GET", "/ui/colibri")[1]["state"], "AVAILABLE")
        self.assertEqual(len(request("GET", "/ultra/connections")[1]["columns"]["local_llm"]["connections"]), 2)
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(request("POST", "/ui/colibri/disconnect", {}, headers)[0], 409)
        self.assertEqual(request("POST", "/ui/colibri/disconnect", {"confirmation": "DISCONNECT COLIBRI"}, headers)[0], 200)
        self.assertEqual(request("GET", "/ui/colibri")[1]["state"], "DISCONNECTED")
        self.assertEqual(request("POST", "/ui/colibri/delete", {"confirmation": "DELETE COLIBRI"}, headers)[0], 200)
        self.assertEqual(len(self.calls), 2)
