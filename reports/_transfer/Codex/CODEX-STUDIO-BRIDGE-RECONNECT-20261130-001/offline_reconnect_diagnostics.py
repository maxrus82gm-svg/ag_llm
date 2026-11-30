"""Task-local OFFLINE reproducers for Studio/Client recovery gaps.

No production file is changed.  ``current`` documents the implementation that
exists; ``desired`` is intentionally RED and encodes two target invariants.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock


REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


@contextmanager
def restored_fixture():
    from web_alarm.colibri_binding import ClientBinding
    from web_alarm.ultra_connections import UltraConnections

    with tempfile.TemporaryDirectory(prefix="studio-reconnect-") as raw:
        root = Path(raw)
        binding = ClientBinding(
            profile=str(root / "client-profile"),
            bridge_id="a" * 32,
            origin="http://127.0.0.1:23456",
            launch_identity="b" * 32,
        )
        path = root / "ultra" / "colibri_binding.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"schema": 1, "binding": {
            "profile": binding.profile,
            "bridge_id": binding.bridge_id,
            "origin": binding.origin,
            "launch_identity": binding.launch_identity,
        }}), encoding="utf-8")

        class FakeTransport:
            catalog_calls = 0

            def __init__(self, profile, *, expected_bridge_id, expected_launch=None):
                self.profile = Path(profile)
                self.expected = expected_bridge_id
                self.expected_launch = expected_launch

            def catalog(self):
                type(self).catalog_calls += 1
                return {"targets": []}

        with mock.patch("web_alarm.colibri_binding.ReadOnlyColibriTransport", FakeTransport):
            connections = UltraConnections(root)
            manager = connections.managed_client()
            yield connections, manager, FakeTransport


@contextmanager
def blocked_catalog_refresh():
    local_repo = Path(r"M:\GitHub\local_LLM\Client_Ultra_LLM")
    if str(local_repo) not in sys.path:
        sys.path.insert(0, str(local_repo))
    from bridge_runtime import ClientBridge

    entered = threading.Event()
    release = threading.Event()
    bridge = object.__new__(ClientBridge)
    bridge.catalog_lock = threading.Lock()
    bridge.manager_state = {}
    bridge.targets = {}
    bridge.routes = {}
    bridge.bridge_id = "a" * 32
    bridge.permissions = ("read",)
    bridge.revision = "r0"
    bridge._profiles = lambda: [{"manager_id": "manager-a"}]

    def snapshot(_profile):
        entered.set()
        if not release.wait(2):
            raise OSError("bounded synthetic timeout")
        raise OSError("synthetic unavailable manager")

    bridge._snapshot = snapshot
    refresh_done = threading.Event()

    def refresh():
        try:
            bridge.refresh()
        finally:
            refresh_done.set()

    thread = threading.Thread(target=refresh, name="synthetic-catalog-refresh")
    thread.start()
    if not entered.wait(1):
        release.set()
        thread.join(2)
        raise RuntimeError("refresh did not reach the synthetic Manager")
    try:
        yield bridge, release, refresh_done
    finally:
        release.set()
        thread.join(2)
        if thread.is_alive():
            raise RuntimeError("synthetic refresh thread leaked")


def health_probe(bridge):
    done = threading.Event()

    def read():
        try:
            bridge.health()
        finally:
            done.set()

    thread = threading.Thread(target=read, name="synthetic-health-read")
    thread.start()
    return done, thread


class CurrentBehaviorTests(unittest.TestCase):
    def test_restore_is_metadata_only_until_explicit_refresh(self):
        with restored_fixture() as (connections, manager, transport):
            self.assertEqual(manager.status()["reason"], "refresh_required")
            self.assertEqual(connections.catalog()["columns"]["local_llm"]["connections"], [])
            self.assertEqual(transport.catalog_calls, 0)

    def test_manager_snapshot_holds_catalog_lock_and_blocks_health(self):
        with blocked_catalog_refresh() as (bridge, release, _refresh_done):
            health_done, thread = health_probe(bridge)
            self.assertFalse(health_done.wait(0.2), "current health unexpectedly bypassed catalog_lock")
            release.set()
            self.assertTrue(health_done.wait(1))
            thread.join(1)


class DesiredRecoveryTests(unittest.TestCase):
    def test_saved_binding_should_refresh_when_client_is_available(self):
        with restored_fixture() as (_connections, manager, transport):
            observed = manager.status()
            self.assertEqual(observed["state"], "AVAILABLE")
            self.assertGreater(transport.catalog_calls, 0)

    def test_health_should_remain_responsive_during_slow_manager_refresh(self):
        with blocked_catalog_refresh() as (bridge, release, _refresh_done):
            health_done, thread = health_probe(bridge)
            responsive = health_done.wait(0.2)
            release.set()
            health_done.wait(1)
            thread.join(1)
            self.assertTrue(responsive, "health is serialized behind Manager network I/O")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("current", "desired"))
    args = parser.parse_args()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        CurrentBehaviorTests if args.mode == "current" else DesiredRecoveryTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
