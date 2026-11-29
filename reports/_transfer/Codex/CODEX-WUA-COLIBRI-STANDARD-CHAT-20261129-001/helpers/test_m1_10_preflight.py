"""Offline source/contract checks for the M1-10 gate. No live endpoints."""

from __future__ import annotations

import ast
import inspect
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
COLIBRI = Path(r"<COLIBRI_WORKSPACE>")
CLIENT = COLIBRI / "Client_Ultra_LLM"
MANAGER = COLIBRI / "Manager_Ultra_LLM"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(CLIENT))
sys.path.insert(0, str(MANAGER))

from web_alarm.colibri_bridge_transport import (  # noqa: E402
    BridgeFault,
    Contract,
    ReadOnlyColibriTransport,
)
import bridge_runtime  # noqa: E402
import chat_client  # noqa: E402
import live_manager  # noqa: E402


BRIDGE_ID = "a" * 32
INSTANCE_ID = "b" * 32
PROFILE = {
    "manager_id": "manager-1",
    "client_id": "client-1",
    "display_name": "Synthetic Manager",
}
CONFIG = {
    "manager_id": "manager-1",
    "display_name": "Synthetic Manager",
    "models_root": "C:/synthetic/no-read",
    "slots": [{"slot_id": "slot-1", "api_port": 18000, "protected": True}],
}
MEMORY = {"total_gib": 32.0, "free_gib": 20.0,
          "listeners": [{"port": 18000, "pid": 44}]}


def manager_snapshot(active=0, queued=0, capacity=1, *, allowed=True, scheduler=True):
    health = {"status": "ok"}
    if scheduler:
        health["scheduler"] = {"active": active, "queued": queued, "capacity": capacity}

    def local(_port, route):
        return health if route == "/health" else {"data": [{"id": "model-api-id"}]}

    principal = {"client_id": "client-1", "allowed_slots": ["slot-1"] if allowed else []}
    with patch.object(live_manager, "_inventory_models", return_value=[]), \
            patch.object(live_manager, "_os_telemetry", return_value=MEMORY), \
            patch.object(live_manager, "_local_api_json", side_effect=local):
        value = live_manager.live_snapshot(CONFIG, principal)
    value["control"] = {
        "manager_id": "manager-1",
        "models": [{"key": "model-key", "name": "Model", "api_ids": ["model-api-id"]}],
        "slots": [{"slot_id": "slot-1", "authorized": True, "model_key": "model-key"}],
        "instances": [{"slot_id": "slot-1", "instance_id": INSTANCE_ID,
                       "model_key": "model-key", "model_id": "model-api-id",
                       "state": "READY", "mode": "cpu", "released": False}],
    }
    value["chat"] = {"streaming": True, "reasoning_events": True, "transport_policy": {}}
    value["slots"][0]["instance_id"] = INSTANCE_ID
    return value


class ContractGapTests(unittest.TestCase):
    def test_bridge_v1_health_and_catalog_have_no_occupancy_fields(self):
        contract = Contract()
        health = {
            "bridge_id": BRIDGE_ID,
            "protocol_version": "1.0.0",
            "status": "READY",
            "catalog_revision": "revision",
            "permissions": ["read"],
            "capabilities": {"detached_generation": "unsupported", "replay": "unsupported",
                             "model_control": "unsupported"},
        }
        self.assertEqual(contract.check("Health", health), health)
        for field in ("active", "queued", "active_request_count", "queued_request_count"):
            with self.subTest(field=field), self.assertRaisesRegex(BridgeFault, "protocol_error"):
                contract.check("Health", {**health, field: 0})
        catalog = {"bridge_id": BRIDGE_ID, "protocol_version": "1.0.0",
                   "catalog_revision": "revision", "targets": []}
        self.assertEqual(contract.check("Catalog", catalog), catalog)
        with self.assertRaisesRegex(BridgeFault, "protocol_error"):
            contract.check("Catalog", {**catalog, "active": 0, "queued": 0})

    def test_readonly_transport_has_two_get_routes_and_no_execution_api(self):
        self.assertEqual(ReadOnlyColibriTransport._READS,
                         {"/health": "Health", "/models": "Catalog"})
        for name in ("prepare", "run", "status", "cancel", "start", "stop"):
            self.assertFalse(hasattr(ReadOnlyColibriTransport, name), name)


class ProducerOccupancyTests(unittest.TestCase):
    def test_authorized_snapshot_reports_separate_scheduler_counts(self):
        value = manager_snapshot(active=0, queued=0, capacity=1)
        row = value["slots"][0]
        self.assertEqual(row["scheduler"], {"active": 0, "queued": 0, "capacity": 1})
        self.assertEqual(row["availability"], "ready_unreserved")
        self.assertFalse(row["reservation_granted"])
        self.assertFalse(value["reservation_granted"])
        self.assertFalse(value["admission_enabled"])

    def test_busy_and_missing_scheduler_fail_closed(self):
        for kwargs, expected in (({"active": 1}, "busy"), ({"queued": 1}, "busy"),
                                 ({"scheduler": False}, "unknown"), ({"capacity": 0}, "unknown")):
            with self.subTest(kwargs=kwargs):
                row = manager_snapshot(**kwargs)["slots"][0]
                self.assertEqual(row["availability"], expected)

    def test_unpermitted_principal_gets_no_scheduler_or_instance_details(self):
        row = manager_snapshot(allowed=False)["slots"][0]
        self.assertEqual(row["availability"], "denied")
        self.assertIsNone(row["scheduler"])
        self.assertIsNone(row["pid"])
        self.assertEqual(row["models"], [])

    def test_client_catalog_maps_occupancy_but_drops_raw_counts(self):
        for kwargs, status, operations in (
                ({}, "READY", ["chat"]), ({"active": 1}, "BUSY", []),
                ({"scheduler": False}, "UNKNOWN", [])):
            with self.subTest(kwargs=kwargs):
                targets = bridge_runtime.targets_from_snapshot(
                    BRIDGE_ID, PROFILE, manager_snapshot(**kwargs))
                self.assertEqual(len(targets), 1)
                self.assertEqual(targets[0]["status"], status)
                self.assertEqual(targets[0]["allowed_operations"], operations)
                self.assertFalse({"scheduler", "active", "queued"}.intersection(targets[0]))


class SafeReadPathTests(unittest.TestCase):
    def test_client_occupancy_source_is_exact_authenticated_manager_snapshot(self):
        source = inspect.getsource(bridge_runtime._manager_snapshot)
        tree = ast.parse(source)
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == "manager_open"]
        self.assertEqual(len(calls), 1)
        self.assertEqual(ast.literal_eval(calls[0].args[1]), "/v1/snapshot")
        self.assertEqual(len(calls[0].args), 2, "no request payload means GET")
        self.assertIn('data.get("schema") != "ultra.manager.live.v1"', source)
        self.assertIn('data.get("source") != "LIVE_HOST"', source)
        self.assertIn('data.get("manager_id") != profile["manager_id"]', source)
        self.assertIn('data.get("viewer_id") != profile["client_id"]', source)
        self.assertIn('data.get("admission_enabled") is not False', source)
        self.assertIn('data.get("reservation_granted") is not False', source)

    def test_shared_manager_transport_has_tls_bearer_no_proxy_no_redirect(self):
        source = inspect.getsource(chat_client.manager_open)
        self.assertIn("ssl.create_default_context", source)
        self.assertIn("ssl.TLSVersion.TLSv1_2", source)
        self.assertIn('"Authorization": "Bearer " + token', source)
        self.assertIn("ProxyHandler({})", source)
        self.assertIn("NoRedirect()", source)
        self.assertIn("data=None if payload is None", source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
