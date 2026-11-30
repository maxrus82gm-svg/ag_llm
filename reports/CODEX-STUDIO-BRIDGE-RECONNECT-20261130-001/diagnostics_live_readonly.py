"""Sanitized READ_ONLY snapshot of the running Neuropolis Studio/Client chain.

Only loopback GET requests are permitted.  The script never prints paths,
credentials, raw identities, model names, or response bodies.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import http.client
import json
import os
from pathlib import Path
import socket
import sys
import time
from urllib.parse import urlsplit


MAX_BODY = 2 * 1024 * 1024
ALLOWED_HOSTS = {"127.0.0.1", "::1", "localhost"}


def digest(value: object) -> str:
    return hashlib.sha256(str(value).encode("utf-8", "surrogatepass")).hexdigest()


def file_fact(path: Path, *, hash_bytes: bool = True) -> dict:
    try:
        st = path.stat()
        result = {"exists": True, "size": st.st_size, "mtime_ns": st.st_mtime_ns,
                  "mtime_local": datetime.fromtimestamp(st.st_mtime).astimezone().isoformat(timespec="seconds")}
        if hash_bytes:
            result["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        return result
    except OSError as exc:
        return {"exists": False, "error": type(exc).__name__}


def strict_object(raw: bytes) -> dict:
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError("duplicate key")
            out[key] = value
        return out

    value = json.loads(raw, object_pairs_hook=pairs)
    if type(value) is not dict:
        raise ValueError("object required")
    return value


def get_json(port: int, path: str) -> tuple[int, dict]:
    if not path.startswith("/") or "?" in path or "#" in path:
        raise ValueError("fixed path required")
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("GET", path, headers={"Accept": "application/json"})
        response = connection.getresponse()
        raw = response.read(MAX_BODY + 1)
        if len(raw) > MAX_BODY:
            raise ValueError("response too large")
        return response.status, strict_object(raw)
    finally:
        connection.close()


def bridge_get(origin: str, token: str, path: str, *, timeout: float = 5) -> tuple[int, dict]:
    parsed = urlsplit(origin)
    if (parsed.scheme != "http" or parsed.hostname not in ALLOWED_HOSTS or parsed.path not in ("", "/")
            or parsed.query or parsed.fragment or not parsed.port or path not in ("/health", "/models")):
        raise ValueError("unsafe bridge origin")
    connection = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=timeout)
    try:
        connection.request("GET", "/bridge/v1" + path,
                           headers={"Accept": "application/json", "Authorization": "Bearer " + token})
        response = connection.getresponse()
        raw = response.read(MAX_BODY + 1)
        if len(raw) > MAX_BODY:
            raise ValueError("response too large")
        return response.status, strict_object(raw)
    finally:
        connection.close()


def connection_summary(value: dict) -> dict:
    columns = value.get("columns") if type(value) is dict else None
    result = {}
    for key in ("api", "mcp_agents", "local_llm"):
        column = columns.get(key, {}) if type(columns) is dict else {}
        entries = column.get("connections", []) if type(column) is dict else []
        safe = entries if type(entries) is list else []
        result[key] = {
            "state": column.get("state") if type(column) is dict else None,
            "mode": column.get("mode") if type(column) is dict else None,
            "reason": column.get("reason") if type(column) is dict else None,
            "count": len(safe),
            "availability_counts": counts(row.get("availability") for row in safe if type(row) is dict),
        }
    return result


def counts(values) -> dict:
    result: dict[str, int] = {}
    for value in values:
        key = str(value)
        result[key] = result.get(key, 0) + 1
    return dict(sorted(result.items()))


def capability_summary(value: dict) -> dict:
    models = value.get("models", []) if type(value) is dict else []
    models = models if type(models) is list else []
    local = [row for row in models if type(row) is dict and row.get("is_local") is True]
    api = [row for row in models if type(row) is dict and row.get("is_local") is not True]
    return {
        "available": value.get("available"),
        "execution_mode": value.get("execution_mode"),
        "colibri_standard": value.get("colibri_standard") is True,
        "model_count": len(models),
        "api_model_count": len(api),
        "local_model_count": len(local),
        "local_availability": counts(row.get("availability") for row in local),
        "local_status": counts(row.get("local_status") for row in local),
        "local_instance_present": sum(type(row.get("instance_id")) is str and bool(row.get("instance_id")) for row in local),
    }


def cards_summary(value: dict) -> dict:
    cards = value.get("cards", []) if type(value) is dict else []
    cards = cards if type(cards) is list else []
    local = [row for row in cards if type(row) is dict and type(row.get("local_target")) is dict]
    return {
        "card_count": len(cards),
        "local_card_count": len(local),
        "local_catalog_states": counts(row["local_target"].get("catalog_state") for row in local),
        "local_target_statuses": counts(row["local_target"].get("status") for row in local),
        "settings_state": (value.get("settings") or {}).get("state") if type(value.get("settings")) is dict else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        raise SystemExit("invalid port")

    original_connect = socket.socket.connect

    def guarded_connect(sock, address):
        host = address[0] if isinstance(address, tuple) else None
        if isinstance(host, bytes):
            host = host.decode("ascii", "strict")
        if host not in ALLOWED_HOSTS:
            raise OSError("OFFLINE guard: non-loopback network denied")
        return original_connect(sock, address)

    socket.socket.connect = guarded_connect

    repo = Path(__file__).resolve().parents[2]
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    from web_alarm.workspace_registry import default_storage_root
    from web_alarm.colibri_binding import BindingStore
    from web_alarm.colibri_bridge_transport import BridgeFault, ReadOnlyColibriTransport

    root = default_storage_root()
    binding_path = root / "ultra" / "colibri_binding.json"
    before = {"binding": file_fact(binding_path)}
    binding = None
    binding_error = None
    try:
        binding = BindingStore(root).load()
    except Exception as exc:  # bounded type only
        binding_error = type(exc).__name__

    profile_files = {}
    discovery_compare = {}
    if binding is not None:
        profile = Path(binding.profile)
        profile_files = {
            "profile_path_hash": digest(os.path.normcase(str(profile))),
            "discovery": file_fact(profile / "bridge-discovery.json"),
            # A token digest is deliberately not retained.
            "credential": file_fact(profile / "bridge-wua.token", hash_bytes=False),
        }
        try:
            discovery = strict_object((profile / "bridge-discovery.json").read_bytes())
            discovery_compare = {
                "bridge_id_match": discovery.get("bridge_id") == binding.bridge_id,
                "origin_match": discovery.get("origin") == binding.origin,
                "launch_identity_match": discovery.get("launch_identity") == binding.launch_identity,
                "protocol_version": discovery.get("protocol_version"),
                "credential_ref_expected": discovery.get("credential_ref") == "bridge-wua.token",
            }
        except Exception as exc:
            discovery_compare = {"read_error": type(exc).__name__}
    before["profile"] = profile_files

    endpoints = {}
    bodies = {}
    for path in ("/status", "/ui/instance", "/ui/colibri", "/ultra/connections",
                 "/ultra/model-cards", "/ui/ultra-chat/capability"):
        try:
            status, body = get_json(args.port, path)
            endpoints[path] = {"http": status, "ok": status == 200}
            bodies[path] = body
        except Exception as exc:
            endpoints[path] = {"ok": False, "error": type(exc).__name__}

    direct = {"attempted": binding is not None}
    current_discovery_probe = {"attempted": binding is not None, "binding_written": False,
                               "adoption_performed": False}
    if binding is not None:
        try:
            transport = ReadOnlyColibriTransport(
                binding.profile,
                expected_bridge_id=binding.bridge_id,
                expected_launch=(binding.origin, binding.launch_identity),
            )
            health = transport._health()
            catalog = transport.catalog()
            targets = catalog.get("targets", [])
            direct.update({
                "ok": True,
                "health_status": health.get("status"),
                "permissions": sorted(health.get("permissions", [])),
                "bridge_id_match": health.get("bridge_id") == binding.bridge_id == catalog.get("bridge_id"),
                "catalog_revision_match": health.get("catalog_revision") == catalog.get("catalog_revision"),
                "catalog_revision_hash": digest(catalog.get("catalog_revision")),
                "target_count": len(targets),
                "manager_count": len({row.get("manager_id") for row in targets if type(row) is dict}),
                "target_statuses": counts(row.get("status") for row in targets if type(row) is dict),
                "instance_present": sum(type(row.get("instance_id")) is str and bool(row.get("instance_id")) for row in targets if type(row) is dict),
                "chat_allowed": sum("chat" in row.get("allowed_operations", []) for row in targets if type(row) is dict),
            })
        except BridgeFault as exc:
            direct.update({"ok": False, "fault": exc.code})
        except Exception as exc:
            direct.update({"ok": False, "error": type(exc).__name__})
        try:
            candidate = ReadOnlyColibriTransport(binding.profile, expected_bridge_id=binding.bridge_id)
            catalog = candidate.catalog()
            origin, launch_identity = candidate.confirmed_launch()
            targets = catalog.get("targets", [])
            current_discovery_probe.update({
                "ok": True,
                "saved_origin_match": origin == binding.origin,
                "saved_launch_identity_match": launch_identity == binding.launch_identity,
                "target_count": len(targets),
                "manager_count": len({row.get("manager_id") for row in targets if type(row) is dict}),
                "target_statuses": counts(row.get("status") for row in targets if type(row) is dict),
                "instance_present": sum(type(row.get("instance_id")) is str and bool(row.get("instance_id")) for row in targets if type(row) is dict),
                "chat_allowed": sum("chat" in row.get("allowed_operations", []) for row in targets if type(row) is dict),
                "catalog_revision_hash": digest(catalog.get("catalog_revision")),
            })
        except BridgeFault as exc:
            current_discovery_probe.update({"ok": False, "fault": exc.code})
        except Exception as exc:
            current_discovery_probe.update({"ok": False, "error": type(exc).__name__})
        if current_discovery_probe.get("ok") is not True:
            try:
                descriptor = candidate._fresh()
                fallback = {}
                health = None
                started = time.monotonic()
                try:
                    health_status, health = bridge_get(descriptor.origin, descriptor.token, "/health", timeout=3)
                    fallback["health"] = {"http": health_status, "elapsed_ms": round((time.monotonic()-started)*1000),
                                          "bridge_id_match": health.get("bridge_id") == binding.bridge_id,
                                          "health_status": health.get("status"),
                                          "permissions": sorted(health.get("permissions", []))}
                except Exception as exc:
                    fallback["health"] = {"error": type(exc).__name__,
                                          "elapsed_ms": round((time.monotonic()-started)*1000)}
                catalog = None
                started = time.monotonic()
                try:
                    catalog_status, catalog = bridge_get(descriptor.origin, descriptor.token, "/models", timeout=20)
                    targets = catalog.get("targets", []) if type(catalog) is dict else []
                    fallback["catalog"] = {"http": catalog_status, "elapsed_ms": round((time.monotonic()-started)*1000),
                        "bridge_id_match": catalog.get("bridge_id") == binding.bridge_id,
                        "catalog_revision_match": type(health) is dict and health.get("catalog_revision") == catalog.get("catalog_revision"),
                        "target_count": len(targets),
                        "manager_count": len({row.get("manager_id") for row in targets if type(row) is dict}),
                        "target_statuses": counts(row.get("status") for row in targets if type(row) is dict),
                        "instance_present": sum(type(row.get("instance_id")) is str and bool(row.get("instance_id")) for row in targets if type(row) is dict),
                        "chat_allowed": sum("chat" in row.get("allowed_operations", []) for row in targets if type(row) is dict)}
                except Exception as exc:
                    fallback["catalog"] = {"error": type(exc).__name__,
                                           "elapsed_ms": round((time.monotonic()-started)*1000)}
                current_discovery_probe["http_fallback"] = fallback
            except Exception as exc:
                current_discovery_probe["http_fallback"] = {"error": type(exc).__name__}

    after = {"binding": file_fact(binding_path)}
    if binding is not None:
        profile = Path(binding.profile)
        after["profile"] = {
            "profile_path_hash": digest(os.path.normcase(str(profile))),
            "discovery": file_fact(profile / "bridge-discovery.json"),
            "credential": file_fact(profile / "bridge-wua.token", hash_bytes=False),
        }
    else:
        after["profile"] = {}

    status_body = bodies.get("/status", {})
    instance_body = bodies.get("/ui/instance", {})
    binding_body = bodies.get("/ui/colibri", {})
    reported_binding = binding_body.get("binding") if type(binding_body) is dict else None
    result = {
        "schema": 1,
        "mode": "READ_ONLY_OFFLINE_LIVE_HOLD",
        "request_methods": ["GET"],
        "generation_requests": 0,
        "process_control_actions": 0,
        "studio": {
            "service": status_body.get("service"),
            "status": status_body.get("status"),
            "api_version": status_body.get("api_version"),
            "schema_version": status_body.get("schema_version"),
            "storage_path_hash": digest(status_body.get("storage_root")) if status_body.get("storage_root") else None,
            "instance_present": type(instance_body.get("instance_id")) is str,
            "instance_id_hash": digest(instance_body.get("instance_id")) if instance_body.get("instance_id") else None,
            "pid_present": type(instance_body.get("pid")) is int,
        },
        "binding": {
            "load_error": binding_error,
            "present_on_disk": binding is not None,
            "reported_present": type(reported_binding) is dict,
            "state": binding_body.get("state") if type(binding_body) is dict else None,
            "reason": binding_body.get("reason") if type(binding_body) is dict else None,
            "last_success_at_present": bool(binding_body.get("last_success_at")) if type(binding_body) is dict else False,
            "bridge_id_match": type(reported_binding) is dict and binding is not None and reported_binding.get("bridge_id") == binding.bridge_id,
            "launch_identity_match": type(reported_binding) is dict and binding is not None and reported_binding.get("launch_identity") == binding.launch_identity,
            "origin_match": type(reported_binding) is dict and binding is not None and reported_binding.get("origin") == binding.origin,
            "current_discovery": discovery_compare,
        },
        "http_endpoints": endpoints,
        "connections": connection_summary(bodies.get("/ultra/connections", {})),
        "model_cards": cards_summary(bodies.get("/ultra/model-cards", {})),
        "chat_capability": capability_summary(bodies.get("/ui/ultra-chat/capability", {})),
        "direct_bridge": direct,
        "current_discovery_bridge": current_discovery_probe,
        "files_before": before,
        "files_after": after,
        "files_unchanged": before == after,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
