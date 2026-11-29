"""Bounded HOME M1-10 evidence probe.

The probe uses only the existing Client transports and their GET-only paths.
It never sends prompts, POST bodies, model-control requests, or direct Studio
requests to Manager.  Output is deliberately sanitised: runtime identifiers,
endpoints, credential paths, and tokens are never recorded.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time


TASK_ID = "CODEX-WUA-COLIBRI-M1-10-FINAL-20261129-002"
ROOT = Path(__file__).resolve().parents[2]
CLIENT_ROOT = Path(os.environ.get(
    "COLIBRI_CLIENT_ROOT",
    str(ROOT.parent / "local_LLM" / "Client_Ultra_LLM"),
)).resolve()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(CLIENT_ROOT))

import bridge_runtime  # noqa: E402
from live_client import load_profiles  # noqa: E402
from pairing_client import _require_private_acl  # noqa: E402
from web_alarm.colibri_binding import BindingStore  # noqa: E402
from web_alarm.colibri_bridge_transport import (  # noqa: E402
    BridgeFault,
    ReadOnlyColibriTransport,
    _windows_private_acl,
)
from web_alarm.workspace_registry import default_storage_root  # noqa: E402


LOCAL_DIR = ROOT / "reports" / "_local" / TASK_ID
CONTEXT_PATH = LOCAL_DIR / "home_before_context.json"
EXPECTED_PREVIOUS_HASHES = {
    "studio_transport": "3669bac4871a03990a4f56e4ac3a0382b5fc7b880c9c9997f1ed07f98b85e39e",
    "studio_binding": "31d95a8f898d4026fcb78efd71861f54d98e72839b42b0a1bf3e5769ca21d5e7",
    "client_bridge_runtime": "fb6ef95d4a069d8aec24419d27bdb9fb9d2b5286b36df6196a8ec01fb0cfcf82",
    "client_chat_transport": "c546e62f8e5b46d4fdc7ba835b5b511b4318d07c36ce477558367cac98f9ad93",
}


class ProbeStop(RuntimeError):
    """Fail-closed reason safe to include in the evidence package."""


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ProbeStop(reason)


def iso_now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fingerprint(*values: object) -> str:
    raw = json.dumps(values, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(raw).hexdigest()[:16]


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8", newline="\n")


def source_paths() -> dict[str, Path]:
    return {
        "studio_transport": ROOT / "web_alarm" / "colibri_bridge_transport.py",
        "studio_binding": ROOT / "web_alarm" / "colibri_binding.py",
        "studio_connections": ROOT / "web_alarm" / "ultra_connections.py",
        "client_web_runtime": CLIENT_ROOT / "web_client.py",
        "client_bridge_runtime": CLIENT_ROOT / "bridge_runtime.py",
        "client_chat_transport": CLIENT_ROOT / "chat_client.py",
        "client_profile_loader": CLIENT_ROOT / "live_client.py",
    }


def source_evidence() -> dict:
    rows = {}
    for label, path in source_paths().items():
        require(path.is_file(), "source_file_missing")
        rows[label] = {
            "sha256": sha256_file(path),
            "mtime_ns": path.stat().st_mtime_ns,
        }
    prior_equal = {
        label: rows[label]["sha256"] == expected
        for label, expected in EXPECTED_PREVIOUS_HASHES.items()
    }
    require(all(prior_equal.values()), "source_changed_since_h48")
    return {"files": rows, "h48_hashes_equal": prior_equal}


def client_process_evidence(sources: dict) -> dict:
    command = (
        "$ErrorActionPreference='Stop';"
        "$r=@(Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | "
        "ForEach-Object {[pscustomobject]@{CommandLine=$_.CommandLine;"
        "CreationDate=$_.CreationDate.ToString('o')}});"
        "$r|ConvertTo-Json -Compress"
    )
    run = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
        capture_output=True, text=True, timeout=15, check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    require(run.returncode == 0, "client_process_query_failed")
    decoded = json.loads(run.stdout or "[]")
    rows = decoded if isinstance(decoded, list) else [decoded]
    needle_root = str(CLIENT_ROOT).casefold()
    matches = [row for row in rows if isinstance(row, dict)
               and needle_root in str(row.get("CommandLine", "")).casefold()
               and "web_client.py" in str(row.get("CommandLine", "")).casefold()]
    require(len(matches) == 1, "client_process_ambiguous")
    row = matches[0]
    started = datetime.fromisoformat(row["CreationDate"])
    started_epoch = started.timestamp()
    require(all(item["mtime_ns"] / 1_000_000_000 <= started_epoch
                for item in sources["files"].values()), "source_newer_than_client_process")
    return {
        "unique_running_client": True,
        "started_at": started.isoformat(timespec="seconds"),
        "command_matches_expected_source": True,
        "command_fingerprint": fingerprint(str(row["CommandLine"]).casefold()),
        "all_checked_sources_not_newer_than_process": True,
    }


def private_file(path: Path, reason: str) -> None:
    try:
        resolved = path.resolve(strict=True)
        stat_result = path.lstat()
    except OSError as error:
        raise ProbeStop(reason) from error
    require(resolved == path and path.is_file() and not path.is_symlink(), reason)
    require(getattr(stat_result, "st_nlink", 1) == 1, reason)
    try:
        _windows_private_acl(path)
    except BridgeFault as error:
        raise ProbeStop(reason) from error


def binding_acl(path: Path) -> dict:
    """Verify binding integrity without imposing secret-file confidentiality.

    The Studio binding contains no credential.  Its normal inherited ACL may
    grant read access to the local sandbox group, but no non-owner principal
    may write, delete, take ownership, or change its DACL.
    """
    private_file_shape = path.resolve(strict=True) == path and path.is_file() and not path.is_symlink()
    require(private_file_shape and getattr(path.lstat(), "st_nlink", 1) == 1,
            "studio_binding_shape_failed")
    if os.name != "nt":
        return {"owner_current": True, "no_untrusted_write": True}
    try:
        import win32api
        import win32con
        import win32security
        token = win32security.OpenProcessToken(win32api.GetCurrentProcess(), win32con.TOKEN_QUERY)
        try:
            actor = win32security.ConvertSidToStringSid(
                win32security.GetTokenInformation(token, win32security.TokenUser)[0])
        finally:
            token.Close()
        desc = win32security.GetNamedSecurityInfo(
            str(path), win32security.SE_FILE_OBJECT,
            win32security.OWNER_SECURITY_INFORMATION | win32security.DACL_SECURITY_INFORMATION)
        owner = win32security.ConvertSidToStringSid(desc.GetSecurityDescriptorOwner())
        require(owner == actor, "studio_binding_owner_mismatch")
        dacl = desc.GetSecurityDescriptorDacl()
        require(dacl is not None and dacl.GetAceCount() <= 128, "studio_binding_acl_failed")
        trusted = {actor, "S-1-5-18", "S-1-5-32-544", "S-1-3-4", "S-1-3-0"}
        write_mask = (0x00000002 | 0x00000004 | 0x00000010 | 0x00000100 |
                      0x00010000 | 0x00040000 | 0x00080000 |
                      0x10000000 | 0x40000000)
        for index in range(dacl.GetAceCount()):
            ace = dacl.GetAce(index)
            kind = ace[0][0]
            require(kind in (win32security.ACCESS_ALLOWED_ACE_TYPE,
                             win32security.ACCESS_DENIED_ACE_TYPE),
                    "studio_binding_acl_unparsed")
            sid = win32security.ConvertSidToStringSid(ace[2])
            if kind == win32security.ACCESS_ALLOWED_ACE_TYPE and sid not in trusted:
                require((ace[1] & write_mask) == 0, "studio_binding_untrusted_write")
        return {"owner_current": True, "no_untrusted_write": True}
    except ProbeStop:
        raise
    except Exception as error:
        raise ProbeStop("studio_binding_acl_failed") from error


def local_setup() -> tuple[Path, dict, object, dict]:
    local = os.environ.get("LOCALAPPDATA")
    require(bool(local), "localappdata_unavailable")
    profile_dir = (Path(local) / "UltraLLM" / "Client").resolve(strict=True)
    require(profile_dir.is_dir() and not profile_dir.is_symlink(), "unsafe_client_profile")
    try:
        _require_private_acl(profile_dir)
    except (OSError, PermissionError) as error:
        raise ProbeStop("client_profile_acl_failed") from error

    config_path = profile_dir / "managers.json"
    profiles = load_profiles(config_path)
    candidates = [p for p in profiles if re.search(
        r"(?:home|дом)", f"{p.get('manager_id', '')} {p.get('display_name', '')}", re.I)]
    require(len(candidates) == 1, "home_profile_ambiguous")
    profile = candidates[0]
    require(profile["ca_cert"].parent == profile_dir
            and profile["token_file"].parent == profile_dir, "profile_file_outside_private_dir")

    binding = BindingStore(default_storage_root()).load()
    require(binding is not None, "studio_binding_missing")
    require(Path(binding.profile).resolve(strict=True) == profile_dir, "studio_profile_mismatch")

    binding_path = BindingStore(default_storage_root()).path
    for path, reason in (
        (config_path, "manager_config_acl_failed"),
        (profile["ca_cert"], "manager_ca_acl_failed"),
        (profile["token_file"], "manager_token_acl_failed"),
        (profile_dir / "bridge-discovery.json", "bridge_discovery_acl_failed"),
        (profile_dir / "bridge-identity.json", "bridge_identity_acl_failed"),
        (profile_dir / "bridge-wua.token", "bridge_token_acl_failed"),
    ):
        private_file(path, reason)
    binding_proof = binding_acl(binding_path)

    local_proof = {
        "configured_manager_count": len(profiles),
        "home_profile_unique": True,
        "client_profile_private_acl": True,
        "credential_files_private_acl": True,
        "bridge_files_private_acl": True,
        "studio_binding_owner_current": binding_proof["owner_current"],
        "studio_binding_no_untrusted_write": binding_proof["no_untrusted_write"],
        "binding_profile_matches_running_client": True,
        "profile_fingerprint": fingerprint(profile["manager_id"], profile["client_id"]),
        "bridge_fingerprint": fingerprint(binding.bridge_id, binding.launch_identity),
    }
    return profile_dir, profile, binding, local_proof


def tracked_state(profile_dir: Path) -> dict:
    binding_path = BindingStore(default_storage_root()).path
    files = {
        "client_manager_settings": profile_dir / "managers.json",
        "client_bridge_identity": profile_dir / "bridge-identity.json",
        "client_bridge_discovery": profile_dir / "bridge-discovery.json",
        "client_studio_opt_in": profile_dir / "studio-bridge-opt-in.json",
        "client_chat_history": profile_dir / "chat_history.sqlite3",
        "client_bridge_history": profile_dir / "bridge-requests.sqlite3",
        "studio_binding": binding_path,
    }
    result = {}
    for label, path in files.items():
        require(path.is_file(), "tracked_state_missing")
        state = path.stat()
        result[label] = {
            "sha256": sha256_file(path),
            "bytes": state.st_size,
            "mtime_ns": state.st_mtime_ns,
        }
    return result


def slot_two(slot_id: object) -> bool:
    if not isinstance(slot_id, str):
        return False
    return re.sub(r"[-_\s]", "", slot_id.casefold()) == "slot2"


def exact_producer_target(binding, profile: dict, snapshot: dict) -> tuple[dict, dict]:
    targets = bridge_runtime.targets_from_snapshot(binding.bridge_id, profile, snapshot)
    qwen = [target for target in targets if slot_two(target.get("slot_id")) and "qwen" in
            " ".join(str(target.get(key, "")) for key in
                     ("model_key", "model_id", "display_name")).casefold()]
    require(len(qwen) == 1, "qwen_slot2_target_ambiguous")
    target = qwen[0]

    live = [row for row in snapshot.get("slots", [])
            if isinstance(row, dict) and row.get("slot_id") == target["slot_id"]]
    require(len(live) == 1, "qwen_slot2_live_slot_ambiguous")
    live_row = live[0]
    control = snapshot.get("control")
    require(isinstance(control, dict), "producer_control_missing")
    instances = [row for row in control.get("instances", [])
                 if isinstance(row, dict) and row.get("slot_id") == target["slot_id"]
                 and row.get("released") is False]
    require(len(instances) == 1, "qwen_slot2_instance_ambiguous")
    instance = instances[0]
    require(instance.get("instance_id") == live_row.get("instance_id") == target.get("instance_id"),
            "qwen_slot2_instance_mismatch")
    require(instance.get("model_id") == target.get("model_id")
            and instance.get("model_key") == target.get("model_key"), "qwen_model_mapping_mismatch")

    scheduler = live_row.get("scheduler")
    require(isinstance(scheduler, dict) and set(("active", "queued", "capacity")) <= set(scheduler),
            "producer_scheduler_missing")
    active, queued, capacity = (scheduler[key] for key in ("active", "queued", "capacity"))
    require(type(active) is int and type(queued) is int and type(capacity) is int,
            "producer_scheduler_invalid")
    require(active == 0 and queued == 0 and capacity > 0, "qwen_slot2_not_idle")
    require(live_row.get("availability") == "ready_unreserved", "qwen_slot2_not_unreserved")
    require(target.get("status") == "READY" and target.get("allowed_operations") == ["chat"],
            "qwen_slot2_not_ready_for_chat")
    require(target.get("capabilities", {}).get("streaming") == "supported",
            "qwen_slot2_streaming_unverified")

    evidence = {
        "schema": snapshot.get("schema"),
        "source": snapshot.get("source"),
        "manager_identity_verified": snapshot.get("manager_id") == profile["manager_id"],
        "viewer_identity_verified": snapshot.get("viewer_id") == profile["client_id"],
        "admission_enabled": snapshot.get("admission_enabled"),
        "reservation_granted": snapshot.get("reservation_granted"),
        "slot_number": 2,
        "model_family": "Qwen",
        "target_fingerprint": fingerprint(target["target_id"]),
        "instance_fingerprint": fingerprint(target["instance_id"]),
        "model_fingerprint": fingerprint(target["model_key"], target["model_id"]),
        "scheduler": {"active": active, "queued": queued, "capacity": capacity},
        "availability": live_row.get("availability"),
        "target_status": target.get("status"),
        "streaming": target.get("capabilities", {}).get("streaming"),
    }
    require(evidence["manager_identity_verified"] and evidence["viewer_identity_verified"],
            "producer_identity_mismatch")
    require(evidence["admission_enabled"] is False and evidence["reservation_granted"] is False,
            "producer_readonly_contract_mismatch")
    return target, evidence


def bridge_reads(binding, target: dict) -> dict:
    transport = ReadOnlyColibriTransport(
        binding.profile,
        expected_bridge_id=binding.bridge_id,
        expected_launch=(binding.origin, binding.launch_identity),
    )
    health = transport._health()
    catalog = transport.catalog()
    require(transport.confirmed_launch() == (binding.origin, binding.launch_identity),
            "bridge_launch_identity_mismatch")
    require(health.get("protocol_version") == "1.0.0"
            and catalog.get("protocol_version") == "1.0.0", "bridge_protocol_mismatch")
    permissions = health.get("permissions", [])
    require("read" in permissions and "chat" in permissions, "bridge_permissions_incomplete")
    require(health.get("catalog_revision") == catalog.get("catalog_revision"),
            "bridge_catalog_revision_mismatch")
    matches = [row for row in catalog.get("targets", [])
               if row.get("target_id") == target["target_id"]]
    require(len(matches) == 1, "bridge_target_ambiguous")
    row = matches[0]
    for key in ("bridge_id", "manager_id", "slot_id", "model_key", "model_id", "instance_id"):
        require(row.get(key) == target.get(key), "bridge_producer_target_mismatch")
    require(row.get("status") == "READY" and row.get("allowed_operations") == ["chat"],
            "bridge_target_not_ready_for_chat")
    return {
        "protocol_version": health["protocol_version"],
        "status": health.get("status"),
        "permissions": sorted(permissions),
        "identity_verified": True,
        "launch_identity_verified": True,
        "catalog_revision_fingerprint": fingerprint(catalog["catalog_revision"]),
        "catalog_target_count": len(catalog["targets"]),
        "qwen_slot2_target_unique": True,
        "target_status": row["status"],
        "allowed_operations": row["allowed_operations"],
    }


def prepare_local() -> tuple[Path, dict, object, dict, dict, dict]:
    profile_dir, profile, binding, local_proof = local_setup()
    sources = source_evidence()
    process = client_process_evidence(sources)
    return profile_dir, profile, binding, local_proof, sources, process


def offline_check() -> dict:
    profile_dir, _profile, _binding, local_proof, sources, process = prepare_local()
    return {
        "task_id": TASK_ID,
        "phase": "offline-check",
        "status": "READY",
        "network_requests": 0,
        "local": local_proof,
        "source": sources,
        "process": process,
        "tracked_state_labels": sorted(tracked_state(profile_dir)),
    }


def before() -> dict:
    profile_dir, profile, binding, local_proof, sources, process = prepare_local()
    baseline = tracked_state(profile_dir)
    started_epoch = time.time()
    started_at = iso_now()
    snapshot = bridge_runtime._manager_snapshot(profile)
    target, producer = exact_producer_target(binding, profile, snapshot)
    bridge = bridge_reads(binding, target)
    completed_at = iso_now()
    require(time.time() - started_epoch < 600, "owner_window_expired")
    result = {
        "task_id": TASK_ID,
        "phase": "before",
        "status": "PASS",
        "owner_window_started_at": started_at,
        "owner_window_started_epoch": started_epoch,
        "owner_window_deadline_epoch": started_epoch + 600,
        "completed_at": completed_at,
        "request_allowlist": [
            "Client transport GET Manager /v1/snapshot",
            "Studio transport GET Bridge /health",
            "Studio transport GET Bridge /models",
        ],
        "forbidden_requests_sent": 0,
        "local": local_proof,
        "source": sources,
        "process": process,
        "producer": producer,
        "bridge": bridge,
        "tracked_state_before": baseline,
    }
    write_json(CONTEXT_PATH, result)
    return result


def after(studio_refreshed_at: str) -> dict:
    require(CONTEXT_PATH.is_file(), "before_context_missing")
    context = json.loads(CONTEXT_PATH.read_text(encoding="utf-8"))
    require(context.get("task_id") == TASK_ID and context.get("phase") == "before",
            "before_context_invalid")
    deadline = context.get("owner_window_deadline_epoch")
    require(type(deadline) in (int, float) and time.time() + 30 < deadline,
            "owner_window_insufficient_for_after")
    refresh_time = datetime.fromisoformat(studio_refreshed_at)
    require(refresh_time.tzinfo is not None, "studio_refresh_time_invalid")
    require(context["owner_window_started_epoch"] <= refresh_time.timestamp() <= deadline,
            "studio_refresh_outside_owner_window")

    profile_dir, profile, binding, local_proof, sources, process = prepare_local()
    snapshot = bridge_runtime._manager_snapshot(profile)
    target, producer = exact_producer_target(binding, profile, snapshot)
    bridge = bridge_reads(binding, target)
    state_after = tracked_state(profile_dir)
    require(state_after == context["tracked_state_before"], "working_state_changed")
    require(producer["target_fingerprint"] == context["producer"]["target_fingerprint"]
            and producer["instance_fingerprint"] == context["producer"]["instance_fingerprint"],
            "producer_target_changed")
    require(bridge["catalog_revision_fingerprint"] ==
            context["bridge"]["catalog_revision_fingerprint"], "bridge_catalog_changed")
    require(local_proof == context["local"] and sources == context["source"]
            and process == context["process"], "local_identity_changed")
    require(time.time() < deadline, "owner_window_expired")
    return {
        "task_id": TASK_ID,
        "phase": "after",
        "status": "PASS",
        "owner_window_started_at": context["owner_window_started_at"],
        "owner_window_deadline_epoch": deadline,
        "studio_refreshed_at": refresh_time.isoformat(timespec="seconds"),
        "completed_at": iso_now(),
        "forbidden_requests_sent": 0,
        "local": local_proof,
        "source": sources,
        "process": process,
        "producer": producer,
        "bridge": bridge,
        "unchanged": {
            "running_models_and_instance": True,
            "manager_settings": True,
            "client_and_studio_binding": True,
            "chat_history": True,
            "bridge_request_history": True,
            "source_and_process_identity": True,
        },
        "tracked_state_after": state_after,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", required=True, choices=("offline-check", "before", "after"))
    parser.add_argument("--studio-refreshed-at")
    args = parser.parse_args()
    output_path = LOCAL_DIR / f"home_probe_{args.phase}.json"
    try:
        if args.phase == "offline-check":
            result = offline_check()
        elif args.phase == "before":
            result = before()
        else:
            require(bool(args.studio_refreshed_at), "studio_refresh_time_required")
            result = after(args.studio_refreshed_at)
        write_json(output_path, result)
        print(json.dumps({
            "task_id": TASK_ID,
            "phase": args.phase,
            "status": result["status"],
            "evidence": str(output_path.relative_to(ROOT)).replace("\\", "/"),
        }, separators=(",", ":")))
        return 0
    except ProbeStop as error:
        result = {
            "task_id": TASK_ID,
            "phase": args.phase,
            "status": "BLOCKED",
            "reason": str(error),
            "completed_at": iso_now(),
        }
    except Exception as error:  # Never leak raw exception text or runtime paths.
        result = {
            "task_id": TASK_ID,
            "phase": args.phase,
            "status": "FAIL",
            "reason": "unexpected_" + type(error).__name__,
            "completed_at": iso_now(),
        }
    write_json(output_path, result)
    print(json.dumps(result, separators=(",", ":")))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
