"""Local typed HTTP API for Web Alarm Workspace.

The API exposes persistent Web Alarm control-plane state over loopback HTTP.
Normal project mutation uses the WA4-E executor; RC-6 ``recover`` may perform
only tracked recovery/administrative actions through the existing Resolver,
RC-3 ownership and RC-4 rollback contracts. WA4-R OBSERVE is read-only diagnostics.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import secrets
import sys
from dataclasses import asdict, is_dataclass
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
from pathlib import Path
from typing import Any, Mapping, Sequence
from urllib.parse import parse_qs, urlsplit, unquote

from .closeout import CloseoutError, CloseoutService
from .context_pack import EntryContextPackBuilder
from .event_checkpoint_store import EventCheckpointStore, EventCheckpointStoreError
from .folder_picker import FolderPicker, FolderPickerError
from .manifest_store import ManifestSnapshotStore, ManifestStoreError
from .models import SCHEMA_VERSION, record_to_dict
from .mutation_executor import MutationExecutor, MutationExecutorError, MutationRequestError
from .operation_contract import decode_payload_spec
from .operation_store import (
    OperationConflictError,
    OperationContractRejected,
    OperationHistoryPending,
    OperationIntentReconciled,
    OperationScopeRejected,
    OperationStore,
    OperationStoreError,
    OperationTransitionError,
)
from .projection import ProjectionError, ProjectionService
from .reconciliation import ReconciliationEvidenceError
from .reconciliation_service import ReconciliationService
from .recovery_coordinator import RecoveryCoordinator, RecoveryCoordinatorError
from .recovery_report_builder import RecoveryReportBuilderError
from .recovery_report_service import RecoveryReportService
from .recovery_report_store import RecoveryReportStoreError
from .resolution_store import ResolutionConflictError, ResolutionStoreError
from .resolver_service import ResolverError, ResolverInputError, ResolverService
from .target_claim_service import TargetClaimError, TargetClaimInputError, TargetClaimService
from .target_claim_store import TargetClaimStoreError
from .rollback_service import RollbackError, RollbackInputError, RollbackService
from .rollback_store import RollbackStoreError
from .state_machine import (
    ServerStateMachine,
    ServerStateMachineError,
    SnapshotNotVerified,
    TransitionRejected,
)
from .task_store import TaskStore, TaskStoreError
from .transport_event_store import TransportEventStore, TransportEventStoreError
from .ui import INDEX_HTML, UI_VERSION
from .blueprints import (
    BlueprintError, BlueprintService, CAPABILITY_PATH as BLUEPRINT_CAPABILITY_PATH,
    MAX_BYTES as BLUEPRINT_MAX_BYTES,
)
from .model_cards import (
    CheckRefusedError,
    ModelCardRequestError,
    ModelCards,
    ModelCardsStoreError,
    SettingsConflictError,
    UnknownModelCardError,
    default_tk_state_path,
)
from .ultra_chat import (
    MAX_WRITE_BODY_BYTES as ULTRA_CHAT_MAX_WRITE_BODY_BYTES,
    ULTRA_CHAT_CAPABILITY_PATH,
    ULTRA_CHAT_WRITE_CAPABILITY_PATH,
    OfflineUltraChatService,
    OrdinaryCoreChatService,
    UltraChatAccess,
    UltraChatError,
    UltraChatService,
    UltraChatWriteAccess,
)
from .ultra_connections import (
    ConnectionRequestError,
    DisabledConnectionError,
    RegistryUnavailableError,
    UltraConnections,
    UltraConnectionsError,
    UnknownConnectionError,
)
from .operator_view import navigation, operator_details
from .observation import observe
from .workspace_registry import (
    WorkspaceRegistry,
    WorkspaceRegistryError,
)

API_VERSION = 1
MAX_REQUEST_BYTES = 1024 * 1024
EXTERNAL_API_REQUEST_BYTES = 32 * 1024
EXTERNAL_API_ROUTE = ["ultra", "model-cards", "external-api"]


def _api_path_parts(path: str) -> list[str]:
    return [part for part in path.split("/") if part]


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result
LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost"}


class ApiError(RuntimeError):
    """Typed API error translated to a JSON HTTP response."""

    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        *,
        details: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status = int(status)
        self.code = code
        self.message = message
        self.details = dict(details or {})


def _jsonable(value: Any) -> Any:
    if is_dataclass(value):
        return record_to_dict(value)
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    return value


_TK_STATE_DEFAULT = object()  # WebAlarmApi: "the Tk settings of the standard storage, none for any other root"


def _require_object(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ApiError(400, "invalid_body", "request body must be a JSON object")
    return value


def _require_text(body: Mapping[str, Any], key: str) -> str:
    value = body.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ApiError(400, "invalid_field", f"{key} must be a non-empty string")
    return value.strip()


def _optional_text(body: Mapping[str, Any], key: str) -> str | None:
    value = body.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ApiError(400, "invalid_field", f"{key} must be a non-empty string")
    return value.strip()


def _optional_query_text(query: Mapping[str, list[str]], key: str) -> str | None:
    values = query.get(key)
    if values is None:
        return None
    if len(values) != 1 or not values[0].strip():
        raise ApiError(400, "invalid_query", f"{key} must appear once and be non-empty")
    return values[0].strip()


def _require_string_list(body: Mapping[str, Any], key: str) -> list[str]:
    value = body.get(key)
    if not isinstance(value, list) or not value:
        raise ApiError(400, "invalid_field", f"{key} must be a non-empty array")
    result: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ApiError(400, "invalid_field", f"{key} must contain only non-empty strings")
        result.append(item.strip())
    return result


def _optional_string_list(body: Mapping[str, Any], key: str) -> list[str]:
    value = body.get(key, [])
    if not isinstance(value, list):
        raise ApiError(400, "invalid_field", f"{key} must be an array")
    result: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ApiError(400, "invalid_field", f"{key} must contain only non-empty strings")
        result.append(item.strip())
    return result


def _optional_object_list(body: Mapping[str, Any], key: str) -> list[dict[str, Any]]:
    value = body.get(key, [])
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ApiError(400, "invalid_field", f"{key} must be an array of objects")
    return [dict(item) for item in value]


class WebAlarmApi:
    """Narrow typed API façade over the verified WA-1 storage layer."""

    def __init__(
        self,
        storage_root: str | Path | None = None,
        *,
        tk_state_path: Any = _TK_STATE_DEFAULT,
        api_checker: Any = None,
    ) -> None:
        self.registry = WorkspaceRegistry(storage_root)
        self.tasks = TaskStore(storage_root)
        self.manifests = ManifestSnapshotStore(storage_root)
        self.state = EventCheckpointStore(storage_root)
        self.machine = ServerStateMachine(storage_root)
        self.context_pack = EntryContextPackBuilder(storage_root)
        self.operations = OperationStore(storage_root)
        self.reconciliation = ReconciliationService(storage_root)
        self.transport_events = TransportEventStore(storage_root)
        self.recovery = RecoveryCoordinator(storage_root)
        self.recovery_reports = RecoveryReportService(storage_root)
        self.resolver = ResolverService(storage_root)
        self.target_claims = TargetClaimService(storage_root)
        self.rollbacks = RollbackService(storage_root)
        self.projection = ProjectionService(storage_root)
        self.closeout = CloseoutService(storage_root)
        self.executor = MutationExecutor(storage_root)
        self.ultra_connections = UltraConnections(self.tasks.storage_root)
        self.blueprints = BlueprintService(self.tasks.storage_root, self.ultra_connections)
        # EVM model cards. Role assignments are read from the Tk Ultra settings only for the standard storage;
        # an instance on its own storage root (tests, TEST launches) reads them only from a file it is given.
        if tk_state_path is _TK_STATE_DEFAULT:
            tk_state_path = default_tk_state_path() if storage_root is None else None
        self.model_cards = ModelCards(self.tasks.storage_root, self.ultra_connections,
                                      tk_state_path=tk_state_path, checker=api_checker)
        self.ultra_connections.model_cards = self.model_cards
        # Public, per-launch namespace for same-origin UI selection, not an access token.
        self.profile_session = secrets.token_hex(16)

    @property
    def storage_root(self) -> Path:
        return self.tasks.storage_root

    def _persisted_checkpoint(self, task_id: str) -> dict[str, Any] | None:
        try:
            return record_to_dict(self.state.read_checkpoint(task_id))
        except EventCheckpointStoreError:
            return None  # missing or corrupt: the validation states which

    def _task_bundle(self, task_id: str, projection: dict[str, Any] | None = None) -> dict[str, Any]:
        """RC-5: persisted checkpoint is shown, but current truth is the projection."""
        task = self.tasks.open_task(task_id)
        plan = self.tasks.open_plan(task_id)
        microtasks = self.tasks.list_microtasks(task_id)
        projection = projection or self.projection.build(task_id)
        return {
            "task": record_to_dict(task),
            "plan": record_to_dict(plan),
            "microtasks": [record_to_dict(item) for item in microtasks],
            "checkpoint": self._persisted_checkpoint(task_id),
            "checkpoint_validation": self.projection.validate_checkpoint(task_id, projection),
            "projection": projection,
            "authority_source": projection["authority_source"],
        }

    def _ui_task_view(self, task_id: str) -> dict[str, Any]:
        projection = self.projection.build(task_id)
        bundle = self._task_bundle(task_id, projection)
        task = self.tasks.open_task(task_id)
        workspace = self.registry.get(task.workspace_id)
        current_id = projection["position"]["current_microtask_id"]

        manifest_view: dict[str, Any] | None = None
        if current_id is not None:
            try:
                manifest = self.manifests.open_manifest(task_id, current_id)
                manifest_view = {
                    "record": record_to_dict(manifest),
                    "entries": [
                        record_to_dict(item)
                        for item in self.manifests.list_entries(task_id, current_id)
                    ],
                    "snapshots": [
                        record_to_dict(item)
                        for item in self.manifests.list_snapshots(task_id, current_id)
                    ],
                }
            except ManifestStoreError as exc:
                manifest_view = {"available": False, "reason": str(exc)}

        event_error = None
        try:
            events = self.state.read_events(task_id)
        except EventCheckpointStoreError as exc:
            events = []
            event_error = str(exc)
        reports = [
            record_to_dict(item)
            for item in events
            if item.event_type == "REPORT"
        ]
        current_status = projection["position"]["current_status"]
        recovery_states = {
            "BLOCKED_PREPARE",
            "UNKNOWN_AFTER_DISCONNECT",
            "RECOVERY_REQUIRED",
            "FAILED_VERIFICATION",
        }
        recovery_state = projection["recovery"]["state"]
        if recovery_state == "NORMAL" and current_status in recovery_states:
            recovery_state = current_status
        restore_point = projection["restore_point"]["status"]
        snapshot_status = {
            "VERIFIED": "VERIFIED",
            "NOT_VERIFIED": "NOT_VERIFIED",
        }.get(restore_point, "NOT_PREPARED")

        return {
            "workspace": record_to_dict(workspace),
            "task_state": bundle,
            "current_microtask_id": current_id,
            "manifest": manifest_view,
            "reports": reports,
            "recent_events": [record_to_dict(item) for item in events[-20:]],
            "recovery_state": recovery_state,
            "snapshot_status": snapshot_status,
            "next_safe_action": projection["next_safe_action"],
            "authority_source": projection["authority_source"],
            "checkpoint_validation": bundle["checkpoint_validation"],
            "operator": operator_details(self, task_id, bundle, events, event_error),
        }

    def _list_tasks(self) -> dict[str, list[dict[str, Any]]]:
        result: dict[str, list[dict[str, Any]]] = {"active": [], "completed": []}
        for label, directory in (
            ("active", self.tasks.active_dir),
            ("completed", self.tasks.completed_dir),
        ):
            for path in sorted(directory.iterdir()):
                if not path.is_dir():
                    continue
                try:
                    result[label].append(record_to_dict(self.tasks.open_task(path.name)))
                except TaskStoreError as exc:
                    raise ApiError(
                        409,
                        "invalid_persisted_state",
                        f"cannot load TASK {path.name}",
                        details={"reason": str(exc)},
                    ) from exc
        return result
    def dispatch(
        self,
        method: str,
        raw_path: str,
        body: Any = None,
        *,
        cloudru_check=None,
        catalog_access=None,
    ) -> tuple[int, dict[str, Any]]:
        method = method.upper()
        parsed = urlsplit(raw_path)
        path = parsed.path
        query = parse_qs(parsed.query, keep_blank_values=True)
        parts = _api_path_parts(path)

        try:
            if method == "GET" and parts == ["status"]:
                return 200, {
                    "service": "web_alarm_server",
                    "status": "ok",
                    "api_version": API_VERSION,
                    "schema_version": SCHEMA_VERSION,
                    "storage_root": str(self.storage_root),
                    "mode": "server_owned_state_machine",
                    "loopback_default": True,
                    "capabilities": [
                        "workspaces",
                        "tasks",
                        "plans",
                        "microtasks",
                        "prepare_restore_point",
                        "verify_snapshot",
                        "transition",
                        "operations",
                        "reconciliation",
                        "transport_evidence",
                        "recovery_reports",
                        "resolutions",
                        "target_claims",
                        "rollbacks",
                        "reports",
                        "recovery_entry",
                        "projection",
                        "closeout",
                        "mutations",
                        "observe_diagnostics",
                        "ultra_connections",
                        "ultra_model_cards",
                    ],
                }

            # WUA-1 EVM tab: read model over the shared Ultra model registry + the saved web choice.
            if parts == ["ultra", "connections"]:
                if method != "GET":
                    raise ApiError(405, "method_not_allowed", "the connections catalog is read-only")
                return 200, self.ultra_connections.catalog()
            if parts == ["ultra", "connections", "selection"]:
                if method == "GET":
                    return 200, {"selection": self.ultra_connections.selection(
                        _optional_query_text(query, "role") or "chat")}
                if method == "POST":
                    data = _require_object(body)
                    return 200, {"selection": self.ultra_connections.select(
                        data.get("role", "chat"), data.get("connection_id"))}
                raise ApiError(405, "method_not_allowed", "selection supports GET and POST")

            # EVM model cards: card data, real role assignments and one server-side API status per model.
            if parts == ["ultra", "model-cards"]:
                if method != "GET":
                    raise ApiError(405, "method_not_allowed", "the model cards list is read-only")
                if query:
                    raise ApiError(400, "invalid_model_card_request", "Query parameters are not supported")
                return 200, self.model_cards.catalog()
            if parts == EXTERNAL_API_ROUTE:
                from . import api_profiles
                if query:
                    raise ApiError(400, "invalid_model_card_request", "Query parameters are not supported")
                if method == "GET":
                    return 200, api_profiles.present(self.model_cards, self.model_cards.external_api(), self.profile_session)
                if method == "POST":
                    fields = _require_object(body)
                    if set(fields) == {"base_revision", "catalog_profile"}:
                        if cloudru_check is None or type(fields["catalog_profile"]) is not str or type(fields["base_revision"]) is not int:
                            raise ApiError(403, "catalog_unavailable", "Catalog access is unavailable")
                        return 200, cloudru_check(profile_id=fields["catalog_profile"], revision=fields["base_revision"])
                    if set(fields) == {"base_revision", "api_profile", "catalog_draft"}:
                        return 200, api_profiles.catalog(self.model_cards, fields, catalog_access)
                    if set(fields) == {"select_api_profile"}:
                        _, _, _, raw = self.model_cards._external_snapshot()
                        api_profiles.require_access(raw, fields["select_api_profile"])
                        state = self.model_cards.external_api()
                    else:
                        state = self.model_cards.save_external_api(fields)
                    return 200, api_profiles.present(self.model_cards, state, self.profile_session)
                raise ApiError(405, "method_not_allowed", "external-api supports GET and POST")
            if parts == ["ultra", "model-cards", "view"]:  # manual order of the EVM columns and favourites
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "the board arrangement is saved with POST")
                return 200, {"view": self.model_cards.save_view(_require_object(body))}
            if parts == ["ultra", "model-cards", "layout"]:  # pinned EVM windows: one per entry, position and stacking
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "the window layout is saved with POST")
                return 200, {"view": self.model_cards.save_layout(_require_object(body))}
            if parts == ["ultra", "model-cards", "indication"]:
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "indication settings require POST")
                if query:
                    raise ApiError(400, "invalid_model_card_request", "Query parameters are not supported")
                return 200, {"indication": self.model_cards.save_indication(_require_object(body))}
            if len(parts) == 4 and parts[:2] == ["ultra", "model-cards"] and parts[3] == "enabled":
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "enabled requires POST")
                return 200, {"card": self.model_cards.set_enabled(parts[2], _require_object(body))}
            if len(parts) == 4 and parts[:2] == ["ultra", "model-cards"] and parts[3] in {"settings", "check"}:
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", f"{parts[3]} requires POST")
                data = _require_object(body)
                if parts[3] == "settings":
                    return 200, {"card": self.model_cards.save_settings(parts[2], data)}
                if data:
                    if set(data) != {"preview"} or type(data["preview"]) is not dict:
                        raise ApiError(400, "invalid_model_card_request", "Expected one confirmed preview")
                    checker = self.model_cards.checker
                    if not hasattr(checker, "confirm"):
                        raise CheckRefusedError("Provider unavailable")
                    return 200, checker.confirm(self.model_cards, parts[2], data["preview"])
                if hasattr(self.model_cards.checker, "confirm") and parts[2] != self.model_cards.EXTERNAL_MODEL_ID:
                    # Only external preview-based probes have a legacy empty response.
                    # Local targets must pass through run_check's existing refusal below.
                    card = self.model_cards.card(parts[2])
                    if not card["is_local"]:
                        checker = self.model_cards.checker
                        return 200, {"outcome": "LIVE_CHECK_NOT_AUTHORIZED", "network_calls": 0,
                                     "message": checker.reason or "Preview required", "card": card}
                if parts[2] == self.model_cards.EXTERNAL_MODEL_ID:
                    if cloudru_check is not None:
                        return 200, cloudru_check()
                return 200, self.model_cards.run_check(parts[2])

            if parts == ["transport", "events"]:
                if method == "GET":
                    events = self.transport_events.list_events(
                        task_id=_optional_query_text(query, "task_id"),
                        microtask_id=_optional_query_text(query, "microtask_id"),
                        operation_id=_optional_query_text(query, "operation_id"),
                        event_type=_optional_query_text(query, "event_type"),
                    )
                    return 200, {
                        "events": [_jsonable(item) for item in events],
                        "authority": "evidence_only",
                        "workflow_mutation_performed": False,
                    }
                if method == "POST":
                    data = _require_object(body)
                    payload = data.get("payload")
                    if payload is not None and not isinstance(payload, dict):
                        raise ApiError(400, "invalid_field", "payload must be an object")
                    process_id = data.get("process_id")
                    if process_id is not None and (
                        not isinstance(process_id, int)
                        or isinstance(process_id, bool)
                        or process_id <= 0
                    ):
                        raise ApiError(400, "invalid_field", "process_id must be a positive integer")
                    event = self.transport_events.append(
                        _require_text(data, "event_type"),
                        task_id=_optional_text(data, "task_id"),
                        microtask_id=_optional_text(data, "microtask_id"),
                        operation_id=_optional_text(data, "operation_id"),
                        remote_call_kind=_optional_text(data, "remote_call_kind"),
                        error_class=_optional_text(data, "error_class"),
                        process_id=process_id,
                        process_start_time=_optional_text(data, "process_start_time"),
                        payload=payload,
                        event_id=_optional_text(data, "event_id"),
                    )
                    return 201, {
                        "event": _jsonable(event),
                        "authority": "evidence_only",
                        "workflow_mutation_performed": False,
                    }
                raise ApiError(
                    405,
                    "method_not_allowed",
                    "transport events support GET and POST",
                )

            if len(parts) == 3 and parts[0] == "tasks" and parts[2] == "observe":
                if method != "GET":
                    raise ApiError(405, "method_not_allowed", "OBSERVE diagnostics require GET")
                if query or body is not None:
                    raise ApiError(400, "invalid_observe_request", "OBSERVE accepts no mode or authority parameters")
                return 200, observe(self, parts[1])

            if parts == ["workspaces"]:
                if method == "GET":
                    return 200, {
                        "workspaces": [
                            record_to_dict(item) for item in self.registry.list()
                        ]
                    }
                if method == "POST":
                    data = _require_object(body)
                    record = self.registry.register(
                        _require_text(data, "display_name"),
                        _require_text(data, "workspace_root"),
                        workspace_id=_optional_text(data, "workspace_id"),
                    )
                    return 201, {"workspace": record_to_dict(record)}
                raise ApiError(405, "method_not_allowed", "unsupported method for /workspaces")

            if parts == ["ui", "tasks"]:
                if method != "GET":
                    raise ApiError(405, "method_not_allowed", "operator navigation is read-only")
                return 200, navigation(self)

            if parts == ["tasks"]:
                if method == "GET":
                    return 200, self._list_tasks()
                if method == "POST":
                    data = _require_object(body)
                    workspace_id = _require_text(data, "workspace_id")
                    self.registry.get(workspace_id)
                    task = self.tasks.create_task(
                        workspace_id,
                        _require_text(data, "title"),
                        _require_text(data, "raw_task"),
                        _require_text(data, "goal"),
                        task_id=_optional_text(data, "task_id"),
                    )
                    return 201, {"task": record_to_dict(task)}
                raise ApiError(405, "method_not_allowed", "unsupported method for /tasks")

            if len(parts) == 2 and parts[0] == "tasks":
                task_id = parts[1]
                if method == "GET":
                    return 200, self._task_bundle(task_id)
                raise ApiError(405, "method_not_allowed", "TASK endpoint is read-only")

            if len(parts) == 3 and parts[0] == "tasks" and parts[2] == "ui":
                if method != "GET":
                    raise ApiError(405, "method_not_allowed", "UI task view is read-only")
                return 200, self._ui_task_view(parts[1])

            if len(parts) == 3 and parts[0] == "tasks" and parts[2] in ("projection", "closeout"):
                if method != "GET":
                    raise ApiError(405, "method_not_allowed", f"{parts[2]} inspection is read-only")
                if parts[2] == "closeout":
                    return 200, self.closeout.inspect(parts[1])
                projection = self.projection.build(parts[1])
                return 200, {
                    "projection": projection,
                    "checkpoint_validation": self.projection.validate_checkpoint(parts[1], projection),
                    "workflow_mutation_performed": False,
                }

            if len(parts) == 3 and parts[0] == "tasks" and parts[2] == "checkpoint":
                if method != "GET":
                    raise ApiError(405, "method_not_allowed", "use POST /tasks/{id}/checkpoint/rebuild to write")
                return 200, {
                    "checkpoint": self._persisted_checkpoint(parts[1]),
                    "validation": self.projection.validate_checkpoint(parts[1]),
                    "workflow_mutation_performed": False,
                }

            if len(parts) == 4 and parts[0] == "tasks" and parts[2] == "checkpoint" and parts[3] == "rebuild":
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "checkpoint rebuild requires POST")
                rebuilt = self.projection.rebuild_checkpoint(parts[1])
                return 200, {
                    "checkpoint": rebuilt["checkpoint"],
                    "validation": rebuilt["validation"],
                    "projection_write_performed": True,
                    "workflow_mutation_performed": False,
                }

            if len(parts) == 3 and parts[0] == "tasks" and parts[2] == "complete":
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "TASK completion requires POST")
                outcome = self.closeout.complete(parts[1])
                if not outcome["completed"]:
                    raise ApiError(409, "closeout_rejected", outcome["closeout"]["next_safe_action"],
                                   details=outcome["closeout"])
                return 200, _jsonable(outcome)

            if len(parts) == 3 and parts[0] == "tasks" and parts[2] == "recovery-reports":
                task_id = parts[1]
                if method == "GET":
                    report_id = _optional_query_text(query, "report_id")
                    if report_id is not None:
                        report = self.recovery_reports.get_report(task_id, report_id)
                        return 200, {
                            "report": _jsonable(report),
                            "authority": "evidence_only",
                            "workflow_mutation_performed": False,
                        }
                    reports = self.recovery_reports.list_reports(task_id)
                    return 200, {
                        "reports": [_jsonable(item) for item in reports],
                        "authority": "evidence_only",
                        "workflow_mutation_performed": False,
                    }
                if method == "POST":
                    data = _require_object(body)
                    expected_post_state = data.get("expected_post_state")
                    if expected_post_state is not None and not isinstance(expected_post_state, dict):
                        raise ApiError(400, "invalid_field", "expected_post_state must be an object")
                    process_restarted = data.get("process_restarted", False)
                    if not isinstance(process_restarted, bool):
                        raise ApiError(400, "invalid_field", "process_restarted must be boolean")
                    report = self.recovery_reports.create_report(
                        task_id=task_id,
                        microtask_id=_require_text(data, "microtask_id"),
                        operation_id=_require_text(data, "operation_id"),
                        incident_id=_require_text(data, "incident_id"),
                        caller_error_class=_optional_text(data, "caller_error_class"),
                        expected_post_state=expected_post_state,
                        process_evidence=_optional_object_list(data, "process_evidence"),
                        process_restarted=process_restarted,
                        accepted_as_already_done=_optional_string_list(data, "accepted_as_already_done"),
                        actually_retried=_optional_string_list(data, "actually_retried"),
                        actually_rolled_back=_optional_string_list(data, "actually_rolled_back"),
                        untouched_or_unresolved=_optional_string_list(data, "untouched_or_unresolved"),
                        fresh_process_reopen_result=_optional_text(data, "fresh_process_reopen_result"),
                        report_id=_optional_text(data, "report_id"),
                    )
                    return 201, {
                        "report": _jsonable(report),
                        "authority": "evidence_only",
                        "workflow_mutation_performed": False,
                    }
                raise ApiError(405, "method_not_allowed", "recovery reports support GET and POST")

            if len(parts) == 3 and parts[0] == "tasks" and parts[2] == "resolutions":
                if method == "GET":
                    items = self.resolver.store.list(
                        parts[1], operation_id=_optional_query_text(query, "operation_id")
                    )
                    return 200, {
                        "resolutions": [item.to_dict() for item in items],
                        "workflow_mutation_performed": False,
                    }
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "resolutions support GET and POST")
                data = _require_object(body)
                result = self.resolver.apply(
                    parts[1],
                    _require_text(data, "microtask_id"),
                    _require_text(data, "operation_id"),
                    _require_text(data, "action"),
                    evidence_fingerprint=_require_text(data, "evidence_fingerprint"),
                    operation_revision=data.get("operation_revision"),
                    resolution_id=_optional_text(data, "resolution_id"),
                    agent=_optional_text(data, "agent"),
                    channel=_optional_text(data, "channel"),
                )
                payload = dict(result, resolution=result["resolution"].to_dict())
                if not result["accepted"]:
                    raise ApiError(
                        409,
                        "resolution_not_accepted",
                        result["resolution"].result_reason,
                        details=payload,
                    )
                return (201 if result["created"] else 200), payload

            if len(parts) == 4 and parts[0] == "tasks" and parts[2] == "resolutions":
                if method != "GET":
                    raise ApiError(405, "method_not_allowed", "resolution record is read-only")
                record = self.resolver.store.get(parts[1], parts[3])
                return 200, {
                    "resolution": record.to_dict(),
                    "freshness": self.resolver.freshness(record),
                    "workflow_mutation_performed": False,
                }

            if len(parts) in (3, 4, 5) and parts[0] == "tasks" and parts[2] == "rollbacks":
                task_id = parts[1]
                if len(parts) == 3 and method == "GET":
                    items = self.rollbacks.store.list(
                        task_id, operation_id=_optional_query_text(query, "operation_id")
                    )
                    return 200, {"rollbacks": items}
                if len(parts) == 4 and method == "GET":
                    return 200, {"rollback": self.rollbacks.inspect(task_id, parts[3])}
                if len(parts) == 5 and parts[4] not in ("apply", "close"):
                    raise ApiError(404, "not_found", f"unknown endpoint: {path}")
                if method != "POST" or len(parts) == 4:
                    raise ApiError(405, "method_not_allowed", "rollback control-plane requires POST")
                data = _require_object(body)
                if len(parts) == 3:
                    outcome = self.rollbacks.prepare(
                        task_id,
                        _require_text(data, "microtask_id"),
                        _require_text(data, "operation_id"),
                        _require_text(data, "resolution_id"),
                        agent=_optional_text(data, "agent"),
                        channel=_optional_text(data, "channel"),
                    )
                    accepted = {"PRESERVED": 201, "REPLAYED": 200}
                elif parts[4] == "apply":
                    outcome = self.rollbacks.apply(task_id, parts[3])
                    accepted = {"VERIFIED": 200, "REPLAYED": 200}
                else:
                    outcome = self.rollbacks.close(
                        task_id, parts[3], reason=_optional_text(data, "reason")
                    )
                    accepted = {"CLOSED": 200, "REPLAYED": 200}
                if outcome["result"] not in accepted:
                    raise ApiError(
                        409,
                        f"rollback_{outcome['result'].lower()}",
                        outcome["reason"],
                        details=outcome,
                    )
                return accepted[outcome["result"]], outcome

            if len(parts) == 3 and parts[0] == "tasks" and parts[2] == "context":
                if method != "GET":
                    raise ApiError(405, "method_not_allowed", "Entry Context Pack is read-only")
                return 200, self.context_pack.build(parts[1])

            if len(parts) == 3 and parts[0] == "tasks" and parts[2] == "reconcile":
                if method != "POST":
                    raise ApiError(
                        405,
                        "method_not_allowed",
                        "reconciliation calculation requires POST but performs no mutation",
                    )
                data = _require_object(body)
                expected_post_state = data.get("expected_post_state")
                if expected_post_state is not None and not isinstance(
                    expected_post_state, dict
                ):
                    raise ApiError(
                        400,
                        "invalid_field",
                        "expected_post_state must be an object when provided",
                    )
                result = self.reconciliation.reconcile(
                    parts[1],
                    _require_text(data, "microtask_id"),
                    _require_text(data, "operation_id"),
                    expected_post_state=expected_post_state,
                )
                return 200, result

            if len(parts) == 3 and parts[0] == "tasks" and parts[2] == "plan":
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "plan endpoint requires POST")
                data = _require_object(body)
                plan = self.tasks.set_plan(
                    parts[1],
                    _require_string_list(data, "microtask_ids"),
                )
                return 200, {"plan": record_to_dict(plan)}

            if len(parts) == 3 and parts[0] == "tasks" and parts[2] == "microtasks":
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "microtasks endpoint requires POST")
                data = _require_object(body)
                microtask = self.tasks.create_microtask(
                    parts[1],
                    _require_text(data, "title"),
                    _require_text(data, "goal"),
                    microtask_id=_optional_text(data, "microtask_id"),
                )
                return 201, {"microtask": record_to_dict(microtask)}

            if len(parts) == 3 and parts[0] == "tasks" and parts[2] == "operations":
                task_id = parts[1]
                if method == "GET":
                    return 200, {
                        "operations": [
                            record_to_dict(item)
                            for item in self.operations.list(task_id)
                        ]
                    }
                if method == "POST":
                    data = _require_object(body)
                    allow_secret_target = data.get("allow_secret_target", False)
                    if not isinstance(allow_secret_target, bool):
                        raise ApiError(
                            400, "invalid_field", "allow_secret_target must be boolean"
                        )
                    result = self.operations.begin(
                        task_id,
                        _require_text(data, "microtask_id"),
                        _require_text(data, "action"),
                        _require_text(data, "target"),
                        operation_id=_optional_text(data, "operation_id"),
                        expected_precondition_sha256=_optional_text(
                            data, "expected_precondition_sha256"
                        ),
                        request_payload=data.get("request"),
                        expected_pre_state=data.get("expected_pre_state"),
                        expected_post_state=data.get("expected_post_state"),
                        payload=decode_payload_spec(data.get("payload")),
                        agent=_optional_text(data, "agent"),
                        channel=_optional_text(data, "channel"),
                        allow_secret_target=allow_secret_target,
                    )
                    return (201 if result["created"] else 200), _jsonable(result)
                raise ApiError(
                    405,
                    "method_not_allowed",
                    "operations collection supports GET and POST",
                )

            if len(parts) == 3 and parts[0] == "tasks" and parts[2] == "mutations":
                # WA4-E: the server performs the tracked mutation itself (replay-safe by operation_id)
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "mutation execution requires POST")
                data = _require_object(body)
                allow_secret_target = data.get("allow_secret_target", False)
                if not isinstance(allow_secret_target, bool):
                    raise ApiError(400, "invalid_field", "allow_secret_target must be boolean")
                outcome = self.executor.execute(
                    parts[1],
                    _require_text(data, "microtask_id"),
                    _require_text(data, "operation_id"),
                    _require_text(data, "action"),
                    _require_text(data, "target"),
                    destination=_optional_text(data, "destination"),
                    payload=decode_payload_spec(data.get("payload")),
                    expected_pre_state=data.get("expected_pre_state"),
                    expected_post_state=data.get("expected_post_state"),
                    expected_precondition_sha256=_optional_text(data, "expected_precondition_sha256"),
                    request_payload=data.get("request"),
                    agent=_optional_text(data, "agent"),
                    channel=_optional_text(data, "channel"),
                    allow_secret_target=allow_secret_target,
                )
                if outcome["result"] not in ("EXECUTED", "REPLAYED"):
                    raise ApiError(409, f"mutation_{outcome['result'].lower()}", outcome["reason"],
                                   details=_jsonable(outcome))
                return 200, _jsonable(outcome)

            if (
                len(parts) == 4
                and parts[0] == "tasks"
                and parts[2] == "operations"
            ):
                if method != "GET":
                    raise ApiError(
                        405,
                        "method_not_allowed",
                        "operation record endpoint is read-only",
                    )
                record = self.operations.get(parts[1], parts[3])
                return 200, {
                    "operation": record_to_dict(record),
                    "replay_decision": self.operations.replay_decision(record.status),
                    "contract_status": self.operations.contract_status(
                        parts[1], parts[3]
                    ),
                }

            if (
                len(parts) == 5
                and parts[0] == "tasks"
                and parts[2] == "operations"
                and parts[4] == "transition"
            ):
                if method != "POST":
                    raise ApiError(
                        405,
                        "method_not_allowed",
                        "operation transition endpoint requires POST",
                    )
                data = _require_object(body)
                result = self.operations.transition(
                    parts[1],
                    parts[3],
                    _require_text(data, "target_status"),
                    result_summary=_optional_text(data, "result_summary"),
                )
                return 200, _jsonable(result)

            if (
                len(parts) in (5, 6)
                and parts[0] == "tasks"
                and parts[2] == "operations"
                and parts[4] == "claim"
            ):
                task_id, operation_id = parts[1], parts[3]
                if len(parts) == 6 and parts[5] not in ("authorize", "release"):
                    raise ApiError(404, "not_found", f"unknown endpoint: {path}")
                if len(parts) == 5 and method == "GET":
                    return 200, self.target_claims.inspect(task_id, operation_id)
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "claim control-plane requires POST")
                data = _require_object(body)
                if len(parts) == 5:
                    outcome = self.target_claims.acquire(
                        task_id,
                        operation_id,
                        operation_revision=data.get("operation_revision"),
                        agent=_optional_text(data, "agent"),
                        channel=_optional_text(data, "channel"),
                    )
                    accepted = {"ACQUIRED": 201, "REBASED": 201, "REPLAYED": 200}
                elif parts[5] == "authorize":
                    outcome = self.target_claims.authorize(
                        task_id,
                        operation_id,
                        operation_revision=data.get("operation_revision"),
                        claim_id=_optional_text(data, "claim_id"),
                    )
                    accepted = {"AUTHORIZED": 200}
                else:
                    outcome = self.target_claims.release(
                        task_id,
                        operation_id,
                        claim_id=_optional_text(data, "claim_id"),
                        reason=_optional_text(data, "reason"),
                        agent=_optional_text(data, "agent"),
                        channel=_optional_text(data, "channel"),
                    )
                    accepted = {"RELEASED": 200, "REPLAYED": 200}
                if outcome["result"] not in accepted:
                    raise ApiError(
                        409,
                        f"claim_{outcome['result'].lower()}",
                        outcome["reason"],
                        details=outcome,
                    )
                return accepted[outcome["result"]], outcome

            if len(parts) == 3 and parts[0] == "microtasks" and parts[2] == "prepare":
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "prepare endpoint requires POST")
                data = _require_object(body)
                task_id = _require_text(data, "task_id")
                raw_targets = data.get("targets")
                if not isinstance(raw_targets, list) or not raw_targets:
                    raise ApiError(400, "invalid_field", "targets must be a non-empty array")
                targets: list[tuple[str, str]] = []
                for index, item in enumerate(raw_targets):
                    if not isinstance(item, dict):
                        raise ApiError(400, "invalid_field", f"targets[{index}] must be an object")
                    targets.append(
                        (
                            _require_text(item, "path"),
                            _require_text(item, "expected_change"),
                        )
                    )
                result = self.machine.prepare_microtask(
                    task_id,
                    parts[1],
                    targets,
                    operation_id=_optional_text(data, "operation_id"),
                )
                return 200, _jsonable(result)

            if len(parts) == 3 and parts[0] == "microtasks" and parts[2] == "snapshot":
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "snapshot endpoint requires POST")
                data = _require_object(body)
                task_id = _require_text(data, "task_id")
                action = data.get("action", "verify")
                if action != "verify":
                    raise ApiError(
                        409,
                        "real_workspace_mutation_not_exposed",
                        "WA-2.1 Server API exposes snapshot verification only; restore remains an explicit WA-1 CLI action",
                    )
                result = self.machine.verify_snapshot(
                    task_id,
                    parts[1],
                    operation_id=_optional_text(data, "operation_id"),
                )
                return 200, _jsonable(result)

            if len(parts) == 3 and parts[0] == "microtasks" and parts[2] == "transition":
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "transition endpoint requires POST")
                data = _require_object(body)
                task_id = _require_text(data, "task_id")
                result = self.machine.transition(
                    task_id,
                    parts[1],
                    _require_text(data, "target_status"),
                    verification_evidence=_optional_text(data, "verification_evidence"),
                    operation_id=_optional_text(data, "operation_id"),
                    # optional observed basis: a stale request is refused (409), never applied
                    expected_status=_optional_text(data, "expected_status"),
                )
                return 200, _jsonable(result)

            if len(parts) == 3 and parts[0] == "microtasks" and parts[2] == "reaffirm":
                # R-MT: safe post-hoc re-verification of a VERIFIED microtask without recorded evidence
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "reaffirm endpoint requires POST")
                data = _require_object(body)
                result = self.machine.reaffirm_verification(
                    _require_text(data, "task_id"),
                    parts[1],
                    _require_text(data, "verification_evidence"),
                    operation_id=_optional_text(data, "operation_id"),
                )
                return 200, _jsonable(result)

            if len(parts) == 3 and parts[0] == "microtasks" and parts[2] == "report":
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "report endpoint requires POST")
                data = _require_object(body)
                task_id = _require_text(data, "task_id")
                report = _require_text(data, "report")
                event = self.state.append_event(
                    task_id,
                    "REPORT",
                    microtask_id=parts[1],
                    operation_id=_optional_text(data, "operation_id"),
                    payload={"report": report},
                )
                return 201, {"event": record_to_dict(event)}

            if len(parts) == 3 and parts[0] == "tasks" and parts[2] == "recover":
                if method != "POST":
                    raise ApiError(405, "method_not_allowed", "recover endpoint requires POST")
                data = _require_object(body)
                limit = data.get("max_recovery_steps")
                if limit is not None and (
                    isinstance(limit, bool) or not isinstance(limit, int) or limit < 1
                ):
                    raise ApiError(
                        400,
                        "invalid_field",
                        "max_recovery_steps must be a positive integer when provided",
                    )
                outcome = self.recovery.recover(
                    parts[1],
                    max_recovery_steps=limit,
                )
                return 200, _jsonable(outcome)

            raise ApiError(404, "not_found", f"unknown endpoint: {path}")

        except ApiError:
            raise
        except MutationRequestError as exc:
            raise ApiError(400, "invalid_mutation_request", str(exc)) from exc
        except MutationExecutorError as exc:
            raise ApiError(409, "mutation_executor_error", str(exc)) from exc
        except TransitionRejected as exc:
            raise ApiError(
                409,
                "transition_rejected",
                str(exc),
                details={
                    "current_status": exc.current_status.value,
                    "requested_status": exc.requested_status.value,
                    "reason": exc.reason,
                    "next_safe_action": exc.next_safe_action,
                },
            ) from exc
        except SnapshotNotVerified as exc:
            raise ApiError(
                409,
                "snapshot_not_verified",
                str(exc),
                details={"reason": exc.reason, "workflow_mutation_performed": False},
            ) from exc
        except ServerStateMachineError as exc:
            raise ApiError(409, "state_machine_error", str(exc)) from exc
        except OperationIntentReconciled as exc:
            raise ApiError(
                409,
                "operation_intent_reconciled",
                str(exc),
                details={"operation_id": exc.operation_id, "physical_mutation_performed": False},
            ) from exc
        except OperationHistoryPending as exc:
            raise ApiError(
                409,
                "operation_history_pending",
                str(exc),
                details={"operation_id": exc.operation_id, "intent_persisted": True,
                         "physical_mutation_performed": False},
            ) from exc
        except ProjectionError as exc:
            raise ApiError(409, "projection_error", str(exc)) from exc
        except CloseoutError as exc:
            raise ApiError(409, "closeout_error", str(exc)) from exc
        except OperationConflictError as exc:
            raise ApiError(409, "operation_replay_conflict", str(exc)) from exc
        except RollbackInputError as exc:
            raise ApiError(400, "invalid_rollback_request", str(exc)) from exc
        except (RollbackError, RollbackStoreError) as exc:
            message = str(exc)
            status = 404 if "unknown " in message else 409
            raise ApiError(status, "rollback_error", message) from exc
        except TargetClaimInputError as exc:
            raise ApiError(400, "invalid_claim_request", str(exc)) from exc
        except (TargetClaimError, TargetClaimStoreError) as exc:
            message = str(exc)
            status = 404 if "unknown " in message else 409
            raise ApiError(status, "target_claim_error", message) from exc
        except ResolutionConflictError as exc:
            raise ApiError(409, "resolution_conflict", str(exc)) from exc
        except ResolverInputError as exc:
            raise ApiError(400, "invalid_resolution", str(exc)) from exc
        except (ResolverError, ResolutionStoreError) as exc:
            message = str(exc)
            status = 404 if "unknown " in message else 409
            raise ApiError(status, "resolver_error", message) from exc
        except OperationScopeRejected as exc:
            raise ApiError(403, "operation_scope_forbidden", str(exc)) from exc
        except OperationContractRejected as exc:
            raise ApiError(400, "operation_contract_rejected", str(exc)) from exc
        except OperationTransitionError as exc:
            raise ApiError(409, "operation_transition_rejected", str(exc)) from exc
        except ReconciliationEvidenceError as exc:
            raise ApiError(409, "reconciliation_evidence_error", str(exc)) from exc
        except OperationStoreError as exc:
            message = str(exc)
            status = 404 if "unknown operation_id" in message else 409
            raise ApiError(status, "operation_state_error", message) from exc
        except (WorkspaceRegistryError, TaskStoreError, ManifestStoreError) as exc:
            message = str(exc)
            status = 404 if "unknown " in message or "missing:" in message else 409
            raise ApiError(status, "state_error", message) from exc
        except EventCheckpointStoreError as exc:
            message = str(exc)
            status = 404 if "missing:" in message else 409
            raise ApiError(status, "state_error", message) from exc
        except TransportEventStoreError as exc:
            raise ApiError(409, "transport_evidence_error", str(exc)) from exc
        except RecoveryCoordinatorError as exc:
            raise ApiError(409, "recovery_coordinator_error", str(exc)) from exc
        except (RecoveryReportStoreError, RecoveryReportBuilderError) as exc:
            raise ApiError(409, "recovery_report_error", str(exc)) from exc
        except ConnectionRequestError as exc:
            raise ApiError(400, "invalid_connection_request", str(exc)) from exc
        except UnknownConnectionError as exc:
            raise ApiError(404, "unknown_connection", str(exc)) from exc
        except DisabledConnectionError as exc:
            raise ApiError(409, "connection_disabled", str(exc)) from exc
        except RegistryUnavailableError as exc:
            raise ApiError(503, "model_registry_unavailable", str(exc)) from exc
        except UltraConnectionsError as exc:
            raise ApiError(409, "connections_state_error", str(exc)) from exc
        except ModelCardRequestError as exc:
            raise ApiError(400, "invalid_model_card_request", str(exc)) from exc
        except UnknownModelCardError as exc:
            raise ApiError(404, "unknown_model", str(exc)) from exc
        except SettingsConflictError as exc:
            raise ApiError(409, "settings_revision_conflict", str(exc)) from exc
        except CheckRefusedError as exc:
            raise ApiError(409, "check_refused", str(exc)) from exc
        except ModelCardsStoreError as exc:
            raise ApiError(409, "model_cards_state_error", str(exc)) from exc
        except ValueError as exc:
            raise ApiError(400, "invalid_value", str(exc)) from exc
class _JsonHandler(BaseHTTPRequestHandler):
    server_version = "WebAlarmHTTP/1"

    @property
    def api(self) -> WebAlarmApi:
        return self.server.web_alarm_api  # type: ignore[attr-defined]

    def _read_body(self, *, external_api: bool = False) -> Any:
        if external_api:
            lengths = self.headers.get_all("Content-Length", [])
            if (len(lengths) != 1 or not lengths[0].isascii()
                    or not lengths[0].isdigit() or len(lengths[0]) > 10
                    or self.headers.get("Transfer-Encoding") is not None):
                raise ApiError(400, "invalid_content_length", "Expected one fixed JSON body")
            media_type = self.headers.get("Content-Type", "").partition(";")[0].strip().lower()
            if media_type != "application/json":
                raise ApiError(415, "unsupported_media_type", "Content-Type must be application/json")
        length_raw = self.headers.get("Content-Length")
        if not length_raw:
            return {}
        try:
            length = int(length_raw)
        except ValueError as exc:
            raise ApiError(400, "invalid_content_length", "Content-Length must be an integer") from exc
        limit = EXTERNAL_API_REQUEST_BYTES if external_api else MAX_REQUEST_BYTES
        if length < 0 or length > limit:
            raise ApiError(413, "request_too_large", "request body is too large")
        raw = self.rfile.read(length)
        if not raw:
            return {}
        content_type = self.headers.get("Content-Type", "")
        if "application/json" not in content_type.lower():
            raise ApiError(415, "unsupported_media_type", "Content-Type must be application/json")
        try:
            return json.loads(raw.decode("utf-8"),
                              object_pairs_hook=_unique_json_object if external_api else None)
        except (ValueError, RecursionError) as exc:
            if external_api:
                raise ApiError(400, "invalid_json", "request body is not valid UTF-8 JSON") from exc
            if not isinstance(exc, (UnicodeDecodeError, json.JSONDecodeError)):
                raise
            raise ApiError(400, "invalid_json", "request body is not valid UTF-8 JSON") from exc

    def _send_json(self, status: int, payload: Mapping[str, Any]) -> None:
        # Frequent cursor reads do not need indentation on every repeated field.
        compact = self.path.startswith("/ultra/chat/")
        options = {"separators": (",", ":")} if compact else {"indent": 2}
        raw = json.dumps(_jsonable(dict(payload)), ensure_ascii=False, **options).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        try:
            self.end_headers()
            self.wfile.write(raw)
        except OSError as error:
            route = self.path.partition("?")[0]
            chat_reply = ((route.startswith("/ultra/chat/") and self.command in ("GET", "POST"))
                          or (self.command == "GET" and route in
                              (ULTRA_CHAT_CAPABILITY_PATH, ULTRA_CHAT_WRITE_CAPABILITY_PATH)))
            if not ((chat_reply or getattr(self.server, "web_alarm_offline_chat", None))
                    and (isinstance(error, (BrokenPipeError, ConnectionAbortedError, ConnectionResetError))
                         or getattr(error, "winerror", None) in (10053, 10054))):
                raise
            # A refresh or a client timeout may outlive the socket, including after a Turn commit.
            # No second status line. Delivery has no authority over the stored Turn.
            self.close_connection = True

    def _send_html(self, html: str) -> None:
        raw = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(raw)

    def _require_local_ui_origin(self, code: str, label: str) -> None:
        # Shared by the folder picker and Ultra Chat: loopback peer and bind, one exact Host, and Origin /
        # Sec-Fetch-Site only when they match it. Each capability keeps its own token check.
        port = self.server.server_port
        hosts = self.headers.get_all('Host', [])
        peer = ipaddress.ip_address(self.client_address[0])
        bound = ipaddress.ip_address(self.server.server_address[0])
        if (not peer.is_loopback or not bound.is_loopback or len(hosts) != 1
                or hosts[0] not in {f'127.0.0.1:{port}', f'localhost:{port}'}):
            raise ApiError(403, code, f'{label} requires its exact local origin')
        origins = self.headers.get_all('Origin', [])
        sites = self.headers.get_all('Sec-Fetch-Site', [])
        if (len(origins) > 1 or (origins and origins[0] != 'http://' + hosts[0])
                or len(sites) > 1 or (sites and sites[0] not in {'same-origin', 'none'})):
            raise ApiError(403, code, 'Foreign or opaque origins are not allowed')

    def _folder_picker_request(self, path: str) -> None:
        # This capability is local UI transport, never a WebAlarmApi authority route.
        self._require_local_ui_origin('folder_picker_forbidden', 'Folder picker')
        origins = self.headers.get_all('Origin', [])
        if urlsplit(self.path).query:
            raise ApiError(400, 'invalid_folder_picker_request', 'Query parameters are not supported')
        picker = self.server.web_alarm_folder_picker
        if path == '/ui/capabilities':
            if self.command != 'GET':
                raise ApiError(405, 'method_not_allowed', 'Capabilities are read-only')
            capability = picker.capabilities()
            self._send_json(200, {'folder_picker': {**capability, 'token': picker.token if capability['available'] else None}})
            return
        if self.command != 'POST':
            raise ApiError(405, 'method_not_allowed', 'Folder selection requires an explicit POST')
        tokens = self.headers.get_all('X-WebAlarm-Folder-Token', [])
        if (len(origins) != 1 or len(tokens) != 1 or len(tokens[0]) > 200 or not tokens[0].isascii()
                or not secrets.compare_digest(tokens[0], picker.token)):
            raise ApiError(403, 'folder_picker_forbidden', 'A same-origin capability is required')
        lengths = self.headers.get_all('Content-Length', [])
        if (len(lengths) != 1 or len(lengths[0]) > 3 or not lengths[0].isdigit() or not 0 < int(lengths[0]) <= 64
                or self.headers.get('Transfer-Encoding') is not None):
            raise ApiError(400, 'invalid_folder_picker_request', 'A small fixed JSON request is required')
        if self.headers.get('Content-Type', '').split(';')[0].strip().lower() != 'application/json':
            raise ApiError(415, 'unsupported_media_type', 'Content-Type must be application/json')
        if self._read_body() != {}:
            raise ApiError(400, 'invalid_folder_picker_request', 'Folder picker accepts only an empty object')
        try:
            result = picker.pick()
        except FolderPickerError as exc:
            status = 409 if exc.code == 'folder_picker_busy' else 504 if exc.code == 'folder_picker_timeout' else 503
            raise ApiError(status, exc.code, str(exc)) from exc
        self._send_json(200, result)

    def _ultra_chat_body(self) -> tuple[bytes | None, str | None]:
        lengths = self.headers.get_all('Content-Length', [])
        if (self.headers.get('Transfer-Encoding') is not None or len(lengths) != 1
                or not lengths[0].isascii() or not lengths[0].isdigit()):
            self.close_connection = True
            return None, 'bad_length'
        service = self.server.web_alarm_ultra_chat
        path = urlsplit(self.path)
        large = (getattr(service, '_standard_chat', False) and
                 (path.path.endswith('/turns') or
                  (path.path.endswith('/settings') and path.query == 'preview=1')))
        from .chat_context_limits import transport_bytes
        maximum = transport_bytes() if large else ULTRA_CHAT_MAX_WRITE_BODY_BYTES
        digits = lengths[0].lstrip('0') or '0'
        if len(digits) > len(str(maximum)) or int(digits) > maximum:
            self.close_connection = True
            if len(digits) <= 5 and int(digits) <= 64 * 1024:
                self.rfile.read(int(digits))
            return None, 'too_large'
        length = int(digits)
        if length > ULTRA_CHAT_MAX_WRITE_BODY_BYTES:
            self.close_connection = True
            self._require_local_ui_origin('ultra_chat_forbidden','Neuropolis Chat')
            if len(self.headers.get_all('Origin', [])) != 1:
                raise ApiError(403,'ultra_chat_forbidden','A same-origin request is required')
            try:
                self.server.web_alarm_ultra_chat_write_access.require(self.headers)
            except UltraChatError as exc:
                raise ApiError(exc.status, exc.code, exc.message) from None
        parts = bytearray()
        while len(parts) < length:
            block = self.rfile.read(min(length-len(parts), 64 * 1024))
            if not block:
                self.close_connection = True
                return None, 'bad_length'
            parts.extend(block)
        return bytes(parts), None

    def _ultra_chat_request(self, path: str) -> None:
        # Ultra Chat: read-only history (stage 1) and Chat create/rename (stage 2), each behind its own capability,
        # independent of the folder picker; local UI transport, never a WebAlarmApi authority route.
        # Order: origin, method, route and query, size and type, token, body, data.
        body, body_problem = self._ultra_chat_body() if self.command not in {'GET', 'HEAD'} else (b'', None)
        self._require_local_ui_origin('ultra_chat_forbidden', 'Neuropolis Chat')
        service = self.server.web_alarm_ultra_chat
        from .ordinary_provider import DIAGNOSTICS
        if DIAGNOSTICS in unquote(path).split("/"):
            raise ApiError(404, "chat_not_found", "Not a user conversation")
        query = urlsplit(self.path).query
        if self.command == 'POST' and service.is_write_path(path):
            self._ultra_chat_write(path, query, body, body_problem)
            return
        if self.command != 'GET':
            raise ApiError(405, 'method_not_allowed', 'Neuropolis Chat reading is GET only')
        access = self.server.web_alarm_ultra_chat_access
        try:
            if path in {ULTRA_CHAT_CAPABILITY_PATH, ULTRA_CHAT_WRITE_CAPABILITY_PATH}:
                if query:
                    raise ApiError(400, 'invalid_ultra_chat_request', 'Query parameters are not supported')
                if path == ULTRA_CHAT_CAPABILITY_PATH:
                    offline = getattr(self.server, "web_alarm_offline_chat", None)
                    turn_test = ({**offline.capability(), 'models': offline_test_models()}
                                 if offline else service.capability() if hasattr(service, 'capability')
                                 else service.turns.capability())
                    self._send_json(200, {'ultra_chat': access.capability(), 'turn_test': turn_test})
                else:
                    self._send_json(200, {'ultra_chat_write': self.server.web_alarm_ultra_chat_write_access.capability()})
                return
            read = service.route(path, query)
            access.require(self.headers)
            payload = read()
        except UltraChatError as exc:
            raise ApiError(exc.status, exc.code, exc.message) from None
        self._send_json(200, payload)

    def _ultra_chat_write(self, path: str, query: str, body: bytes | None, body_problem: str | None) -> None:
        # Stage 2 write: the exact Origin once (as the folder picker and EVM writes), its own write token (the read
        # token is never accepted), a small JSON body; the core then checks registration, identity and ownership.
        if len(self.headers.get_all('Origin', [])) != 1:
            raise ApiError(403, 'ultra_chat_forbidden', 'A same-origin request is required')
        try:
            run = self.server.web_alarm_ultra_chat.write_route(path, query)
            if body_problem == 'too_large':
                raise ApiError(413, 'request_too_large', 'request body is too large')
            if body is None:
                raise ApiError(400, 'invalid_ultra_chat_request', 'A small JSON request with Content-Length is required')
            if self.headers.get('Content-Type', '').split(';')[0].strip().lower() != 'application/json':
                raise ApiError(415, 'unsupported_media_type', 'Content-Type must be application/json')
            self.server.web_alarm_ultra_chat_write_access.require(self.headers)
            try:
                data = json.loads(body.decode('utf-8'))
            except (UnicodeDecodeError, ValueError):
                raise ApiError(400, 'invalid_json', 'request body is not valid UTF-8 JSON') from None
            status, payload = run(data)
        except UltraChatError as exc:
            raise ApiError(exc.status, exc.code, exc.message,
                           details={'reason': exc.reason} if exc.reason else None) from None
        self._send_json(status, payload)

    def _blueprint_request(self, path: str) -> None:
        # A separate local design capability. It grants no model, Chat, TASK or RUN execution authority.
        self._require_local_ui_origin('blueprint_forbidden', 'Neuropolis Blueprint')
        if urlsplit(self.path).query:
            raise ApiError(400, 'invalid_blueprint_request', 'Query parameters are not supported')
        service = self.api.blueprints
        try:
            if path == BLUEPRINT_CAPABILITY_PATH:
                if self.command != 'GET':
                    raise ApiError(405, 'method_not_allowed', 'Capability is read-only')
                self._send_json(200, {'blueprints': service.capability()})
                return
            service.require(self.headers)
            body = None
            if self.command != 'GET':
                self.close_connection = True
                if self.command not in {'POST', 'PUT'}:
                    raise ApiError(405, 'method_not_allowed', 'Unsupported blueprint method')
                if len(self.headers.get_all('Origin', [])) != 1:
                    raise ApiError(403, 'blueprint_forbidden', 'A same-origin request is required')
                lengths = self.headers.get_all('Content-Length', [])
                if (len(lengths) != 1 or not lengths[0].isdigit() or len(lengths[0]) > 7
                        or self.headers.get('Transfer-Encoding') is not None):
                    raise ApiError(400, 'invalid_blueprint_request', 'A fixed JSON body is required')
                if not 0 < int(lengths[0]) <= BLUEPRINT_MAX_BYTES:
                    raise ApiError(413, 'request_too_large', 'Neuropolis Blueprint request is too large')
                if self.headers.get('Content-Type', '').split(';')[0].strip().lower() != 'application/json':
                    raise ApiError(415, 'unsupported_media_type', 'Content-Type must be application/json')
                body = self._read_body()
            self._send_json(200, service.request(self.command, path, body))
        except BlueprintError as exc:
            raise ApiError(exc.status, exc.code, exc.message, details=exc.details) from None

    def _shutdown_request(self) -> None:
        self._require_local_ui_origin('shutdown_forbidden', 'Shutdown')
        if self.command != 'POST' or urlsplit(self.path).query:
            raise ApiError(405, 'shutdown_post_required', 'Explicit POST is required')
        try:
            self.server.web_alarm_ultra_chat_write_access.require(self.headers)
        except UltraChatError as exc:
            raise ApiError(exc.status, exc.code, exc.message) from None
        if self._read_body() != {'confirmation': 'SHUTDOWN WEB ALARM'}:
            raise ApiError(400, 'shutdown_confirmation_required', 'Confirm application shutdown')
        tracker = self.server.web_alarm_shutdown_tracker
        with tracker['condition']:
            if tracker['stopping']:
                self._send_json(202, {'state': 'STOPPING', 'scope': 'THIS_INSTANCE'})
                return
            # The POST owner drains its writer before releasing the HTTP
            # request. Leave the UI available for Stop and copying on failure.
            if not tracker['condition'].wait_for(lambda: not tracker.get('turns'), timeout=4):
                raise ApiError(409, 'chat_recovery_pending', 'Дождитесь сохранения ответа или нажмите Стоп.')
            drafts = getattr(self.server.web_alarm_ultra_chat, '_drafts', None)
            if drafts and drafts.unsaved() and not tracker.get('draft_warning'):
                tracker['draft_warning'] = True
                raise ApiError(409, 'chat_recovery_unsaved', 'Часть ответа пока не сохранена. Скопируйте текст перед повторным выходом.')
            tracker['stopping'] = True
        threading.Thread(target=self.server.shutdown, name='web-alarm-shutdown', daemon=True).start()
        self._send_json(202, {'state': 'STOPPING', 'scope': 'THIS_INSTANCE'})

    def _colibri_request(self, path: str) -> None:
        """Managed Client binding is a registered local STANDARD capability only."""
        from .colibri_binding import BindingError
        from .colibri_bridge_transport import BridgeFault
        self._require_local_ui_origin("colibri_forbidden", "Client binding")
        if urlsplit(self.path).query:
            raise ApiError(400, "invalid_colibri_request", "Query parameters are not supported")
        status_read = path == "/ui/colibri" and self.command == "GET"
        action = path.removeprefix("/ui/colibri/")
        if not status_read and (self.command != "POST" or action not in {"connect", "refresh", "disconnect", "delete"}):
            raise ApiError(405, "method_not_allowed", "Explicit Client action required")
        server = self.server
        launch = getattr(server, "web_alarm_launch", None)
        instance = getattr(server, "web_alarm_instance", None)
        connections = self.api.ultra_connections
        access = server.web_alarm_ultra_chat_write_access
        allowed = (getattr(launch, "standard", False) is True and
                   type(instance) is dict and instance.get("profile") == "standard" and
                   not getattr(server, "web_alarm_offline_chat", None) and
                   access.capability()["available"] and
                   (connections._managed_colibri is not None or
                    (connections.colibri_mode == "NOT_CONNECTED" and not connections.has_colibri)))
        if not allowed:
            if status_read:
                self._send_json(200, {"available": False})
                return
            raise ApiError(403, "colibri_forbidden", "Managed Client binding requires normal STANDARD")
        if not status_read:
            if len(self.headers.get_all("Origin", [])) != 1:
                raise ApiError(403, "colibri_forbidden", "An exact browser origin is required")
            try:
                access.require(self.headers)
            except UltraChatError as exc:
                raise ApiError(exc.status, exc.code, exc.message) from None
            lengths = self.headers.get_all("Content-Length", [])
            if (len(lengths) != 1 or not lengths[0].isdigit() or len(lengths[0]) > 4 or
                    not 0 < int(lengths[0]) <= 8192 or self.headers.get("Transfer-Encoding") is not None):
                raise ApiError(400, "invalid_colibri_request", "Expected bounded JSON")
            if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
                raise ApiError(415, "unsupported_media_type", "Expected JSON")
            from .colibri_bridge_transport import strict_json
            try:
                body = strict_json(self.rfile.read(int(lengths[0])))
            except BridgeFault:
                raise ApiError(400, "invalid_colibri_request", "Invalid JSON") from None
        try:
            controller = connections.managed_client()
            result = controller.status() if status_read else controller.act(action, body)
        except (BindingError, BridgeFault) as exc:
            code = exc.code if isinstance(exc, BridgeFault) else str(exc)
            raise ApiError(409, code, "Client binding action refused") from None
        self._send_json(200, result)

    def _instances_request(self, path: str) -> None:
        self._require_local_ui_origin('instances_forbidden', 'Instance diagnostics')
        if urlsplit(self.path).query:
            raise ApiError(400, 'invalid_instances_request', 'Query parameters are not supported')
        from .instance_control import inventory, cleanup
        own = getattr(self.server, 'web_alarm_instance', None)
        if own is None:
            raise ApiError(404, 'instance_unavailable', 'This server has no launcher instance identity')
        if path == '/ui/instance' and self.command == 'GET':
            self._send_json(200, own)
            return
        if path == '/ui/instances' and self.command == 'GET':
            self._send_json(200, {'current': own['instance_id'], 'instances': inventory(self.server)})
            return
        if path != '/ui/instances/cleanup' or self.command != 'POST':
            raise ApiError(405, 'method_not_allowed', 'Use the explicit cleanup POST')
        if len(self.headers.get_all('Origin', [])) != 1:
            raise ApiError(403, 'instances_forbidden', 'An exact browser origin is required')
        try:
            self.server.web_alarm_ultra_chat_write_access.require(self.headers)
        except UltraChatError as exc:
            raise ApiError(exc.status, exc.code, exc.message) from None
        body = self._read_body()
        if (type(body) is not dict or set(body) != {'confirmation', 'instance_ids'}
                or body['confirmation'] != 'CLEAN EXTRA WEB ALARM'):
            raise ApiError(400, 'cleanup_confirmation_required', 'Confirm the selected extra instances')
        try:
            results = cleanup(self.server, body['instance_ids'])
        except ValueError:
            raise ApiError(400, 'invalid_cleanup_selection', 'Expected distinct instance IDs') from None
        self._send_json(200, {'current': own['instance_id'], 'results': results})

    def _run(self) -> None:
        tracker = self.server.web_alarm_shutdown_tracker
        turn_post = self.command == 'POST' and self.path.partition('?')[0].endswith('/turns')
        with tracker['condition']:
            if tracker['stopping']:
                if urlsplit(self.path).path == '/ui/shutdown':
                    self._shutdown_request()
                    return
                self._send_json(503, {'error': {'code': 'application_stopping', 'message': 'Neuropolis Studio is stopping'}})
                return
            tracker['active'] += 1
            if turn_post:
                tracker['turns'] = tracker.get('turns', 0) + 1
                tracker['draft_warning'] = False
        try:
            self._run_inner()
        finally:
            with tracker['condition']:
                tracker['active'] -= 1
                if turn_post:
                    tracker['turns'] -= 1
                tracker['condition'].notify_all()

    def _run_inner(self) -> None:
        external_api = False
        try:
            path = urlsplit(self.path).path
            parts = _api_path_parts(path)
            external_api = parts == EXTERNAL_API_ROUTE
            if path in {'/ui/instance', '/ui/instances', '/ui/instances/cleanup'}:
                self._instances_request(path)
                return
            if path == '/ui/shutdown':
                self._shutdown_request()
                return
            if path == '/ui/colibri' or path.startswith('/ui/colibri/'):
                self._colibri_request(path)
                return
            offline = getattr(self.server, "web_alarm_offline_chat", None)
            if offline and not (path in {'/', '/ui', '/ui/shutdown', ULTRA_CHAT_CAPABILITY_PATH, ULTRA_CHAT_WRITE_CAPABILITY_PATH}
                                or path.startswith('/ultra/chat/')):
                raise ApiError(404, 'not_found', 'Only TEST Chat routes are available')
            if path == BLUEPRINT_CAPABILITY_PATH or path == '/ultra/blueprints' or path.startswith('/ultra/blueprints/'):
                self._blueprint_request(path)
                return
            if path in {'/ui/capabilities', '/ui/pick-workspace-folder'}:
                self._folder_picker_request(path)
                return
            if (path in {ULTRA_CHAT_CAPABILITY_PATH, ULTRA_CHAT_WRITE_CAPABILITY_PATH} or path == '/ultra/chat'
                    or path.startswith('/ultra/chat/')):
                self._ultra_chat_request(path)
                return
            if self.command == "GET" and path in {"/", "/ui"}:
                self._send_html(INDEX_HTML.replace('<body>', '<body data-stage5-offline="true">', 1) if offline else INDEX_HTML)
                return
            if parts[:2] == ['ultra', 'model-cards']:
                # EVM model cards answer only the local page of this server; every write carries its Origin.
                self._require_local_ui_origin('model_cards_forbidden', 'EVM model cards')
                if self.command != 'GET' and len(self.headers.get_all('Origin', [])) != 1:
                    raise ApiError(403, 'model_cards_forbidden', 'A same-origin request is required')
                if self.command == 'POST' and (external_api or parts[-1] in {'check', 'enabled', 'indication'}):
                    try:
                        self.server.web_alarm_ultra_chat_write_access.require(self.headers)
                    except UltraChatError as exc:
                        raise ApiError(exc.status, exc.code, exc.message) from None
            body = (self._read_body(external_api=external_api) if self.command == "POST"
                    else self._read_body() if self.command in {"PUT", "PATCH"} and not external_api
                    else None)
            catalog_request = (external_api and type(body) is dict and set(body) in (
                {"base_revision", "catalog_profile"}, {"base_revision", "api_profile", "catalog_draft"}))
            if self.command == "POST" and (catalog_request or parts == ["ultra", "model-cards",
                                                      self.api.model_cards.EXTERNAL_MODEL_ID, "check"]):
                status, payload = self.api.dispatch(self.command, self.path, body,
                    cloudru_check=self.server.web_alarm_cloudru_catalog_check,
                    catalog_access=self.server.web_alarm_catalog_access)
            else:
                status, payload = self.api.dispatch(self.command, self.path, body)
            self._send_json(status, payload)
        except ApiError as exc:
            self._send_json(
                exc.status,
                {
                    "error": {
                        "code": exc.code,
                        "message": exc.message,
                        "details": exc.details,
                    }
                },
            )
        except Exception as exc:  # defensive boundary; no traceback over HTTP
            self._send_json(
                500,
                {
                    "error": {
                        "code": "internal_error",
                        "message": "internal server error",
                    }
                },
            )
            detail = type(exc).__name__ if external_api else str(exc)
            print(f"Web Alarm server internal error: {detail}", file=sys.stderr)

    def do_GET(self) -> None:
        self._run()

    def do_POST(self) -> None:
        self._run()

    def do_PUT(self) -> None:
        self._run()

    def do_PATCH(self) -> None:
        self._run()

    def do_DELETE(self) -> None:
        self._run()

    def log_message(self, format: str, *args: Any) -> None:
        return


def offline_test_models():
    from model_registry import list_model_specs
    return [{"model_id": model.model_id, "display_name": model.display_name}
            for model in list_model_specs() if model.enabled and model.provider == "gigachat" and not model.is_local]


class _StudioServer(ThreadingHTTPServer):
    """The launcher and local instance registration are independent startup steps."""
    _launch = _instance = None
    _resumed = False

    def _resume_registered_chat(self):
        service = self.web_alarm_ultra_chat
        if (not self._resumed and getattr(service, "_registered_standard", lambda: False)()):
            self._resumed = True
            service.resume_standard()

    @property
    def web_alarm_launch(self):
        return self._launch

    @web_alarm_launch.setter
    def web_alarm_launch(self, launch):
        self._launch = launch
        self._resume_registered_chat()

    @property
    def web_alarm_instance(self):
        return self._instance

    @web_alarm_instance.setter
    def web_alarm_instance(self, instance):
        self._instance = instance
        self._resume_registered_chat()

    def server_close(self):
        drafts = getattr(getattr(self, 'web_alarm_ultra_chat', None), '_drafts', None)
        if drafts:
            drafts.close()
        super().server_close()


def create_server(
    api: WebAlarmApi,
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    allow_non_loopback: bool = False,
    enable_folder_picker: bool = False,
    folder_picker_timeout: float = 120,
    enable_ultra_chat: bool = True,
    enable_ultra_chat_write: bool = True,
    test_turn_roots: Sequence[str | Path] = (),
    offline_chat: OfflineUltraChatService | None = None,
    ordinary_factory=None,
) -> ThreadingHTTPServer:
    if not allow_non_loopback and host not in LOOPBACK_HOSTS:
        raise ValueError(
            "non-loopback bind is disabled by default; use allow_non_loopback=True explicitly"
        )
    if offline_chat is not None:
        if (type(offline_chat) not in (OfflineUltraChatService, OrdinaryCoreChatService) or offline_chat.registry is not api.registry
                or api.storage_root != offline_chat.root / "registry" or host not in LOOPBACK_HOSTS
                or allow_non_loopback or not enable_ultra_chat or not enable_ultra_chat_write
                or test_turn_roots or enable_folder_picker):
            raise ValueError("Stage 5 needs its disposable registry and a local TEST server")

    from .ordinary_provider import OrdinaryApplicationChatService, OrdinaryProviderFactory
    if ordinary_factory is not None:
        if (type(ordinary_factory) is not OrdinaryProviderFactory or offline_chat is not None
                or test_turn_roots or host not in LOOPBACK_HOSTS or allow_non_loopback
                or not enable_ultra_chat or not enable_ultra_chat_write):
            raise ValueError("Ordinary factory requires the normal local Chat application")
        ordinary_factory.validate_server(api.registry)

    class Handler(_JsonHandler):
        pass

    picker = FolderPicker(enabled=enable_folder_picker and host in LOOPBACK_HOSTS, timeout=folder_picker_timeout)
    server = _StudioServer((host, port), Handler)
    server.daemon_threads = True
    server.web_alarm_shutdown_tracker = {'condition': threading.Condition(), 'active': 0, 'stopping': False}  # type: ignore[attr-defined]
    server.web_alarm_api = api  # type: ignore[attr-defined]
    server.web_alarm_folder_picker = picker  # type: ignore[attr-defined]
    # Independent of the folder picker: own token, loopback only, off with --disable-ultra-chat.
    server.web_alarm_ultra_chat_access = UltraChatAccess(  # type: ignore[attr-defined]
        enabled=enable_ultra_chat, loopback=host in LOOPBACK_HOSTS)
    # Stage 2 Chat create/rename: a second token of its own scope; off with reading or with --disable-ultra-chat-write.
    server.web_alarm_ultra_chat_write_access = UltraChatWriteAccess(  # type: ignore[attr-defined]
        enabled=enable_ultra_chat and enable_ultra_chat_write, loopback=host in LOOPBACK_HOSTS)
    server.web_alarm_offline_chat = offline_chat  # type: ignore[attr-defined]
    server.web_alarm_ultra_chat = offline_chat or (
        UltraChatService(api.registry, test_turn_roots=
            test_turn_roots if enable_ultra_chat and enable_ultra_chat_write and host in LOOPBACK_HOSTS else ())
        if test_turn_roots else OrdinaryApplicationChatService(
            api.registry, ordinary_factory if ordinary_factory is not None else OrdinaryProviderFactory(), api=api))  # type: ignore[attr-defined]
    server.web_alarm_cloudru_catalog_check = None
    server.web_alarm_catalog_access = None
    if isinstance(server.web_alarm_ultra_chat, OrdinaryApplicationChatService):
        def registered_standard():
            launch = getattr(server, "web_alarm_launch", None)
            instance = getattr(server, "web_alarm_instance", None)
            return (getattr(launch, "standard", False) is True and type(instance) is dict
                    and instance.get("profile") == "standard"
                    and server.web_alarm_ultra_chat_write_access.capability()["available"])
        server.web_alarm_ultra_chat._registered_standard = registered_standard
        server.web_alarm_cloudru_catalog_check = server.web_alarm_ultra_chat.check_cloudru

        def catalog_access():
            # Same factory and live STANDARD check as check_cloudru. Only the
            # registered application's synthetic fixture can replace the adapter.
            service = server.web_alarm_ultra_chat
            fixture = service._factory._cloudru_fixture
            if service._api is not api or (fixture is None and not service._cloudru_standard()):
                raise CheckRefusedError("Catalog access unavailable")
            return fixture
        server.web_alarm_catalog_access = catalog_access
    return server


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="webalarm-server")
    parser.add_argument("--storage-root")
    parser.add_argument("--enable-folder-picker", action="store_true", help="Enable protected Windows-native folder selection for the local UI")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--allow-non-loopback", action="store_true")
    parser.add_argument("--disable-ultra-chat", action="store_true",
                        help="Turn off the read-only Neuropolis Chat history routes; the operator panel and EVM keep working")
    parser.add_argument("--disable-ultra-chat-write", action="store_true",
                        help="Keep Neuropolis Chat read-only: no chat creation or renaming from the web page")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    api = WebAlarmApi(args.storage_root)
    try:
        server = create_server(
            api,
            host=args.host,
            port=args.port,
            allow_non_loopback=args.allow_non_loopback,
            enable_folder_picker=args.enable_folder_picker,
            enable_ultra_chat=not args.disable_ultra_chat,
            enable_ultra_chat_write=not args.disable_ultra_chat_write,
        )
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    host, port = server.server_address[:2]
    print(f"Neuropolis Studio listening on http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
