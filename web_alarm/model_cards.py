"""EVM model cards: card data, real role assignments and one server-side API status per model.

One Ultra core. The models are the shared root ``model_registry`` (read through ``UltraConnections``);
the web chat choice is the one ``UltraConnections`` keeps; the Planner / Verifier / Compressor /
Executor assignments are the Tkinter Ultra settings file ``ui_state.json``, read only, never written
and never copied into a second assignment store. This module keeps only what has no other owner:

* ``ultra/model_settings.json`` - what the user edits: per-model card data (description, parameter
  count, which connection profile serves the model) and, separately, the non-secret connection
  profiles of providers and manually added provider entries. No secret is ever stored here;
* ``ultra/api_checks.json`` - the evidence behind the API status: the settings version a confirmed
  answer belongs to, its time, the last refusal and a bounded diagnostic text;
* ``ultra/evm_view.json`` - how the user arranges the EVM board: the manual order of each column and
  the ordered favourites, as lists of connection ids (references, never copies of a registry entry).

Secrets stay with the existing mechanism (``GIGACHAT_CREDENTIALS`` in the environment, read by
``gigachat_transport``); this module only tells whether that variable is present. It makes no
network call and never imports a transport: a live check needs a separately authorised checker, and
the shipped default refuses with ``LIVE_CHECK_NOT_AUTHORIZED`` without changing any state. Only a
checker that reports a live answer can confirm a model; a simulated answer never turns a card green.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol

from model_registry import CLOUDRU_BASE_URL
from .models import new_id
from .store_lock import DEFAULT_LOCK_TIMEOUT_SECONDS, InterProcessLock, StoreLockTimeout
from .ultra_connections import UltraConnections, connection_id_for

SETTINGS_SCHEMA = "web_alarm.ultra_model_settings"
CHECKS_SCHEMA = "web_alarm.ultra_api_checks"
VIEW_SCHEMA = "web_alarm.ultra_evm_view"
SCHEMA_VERSION = 1
# EVM board: a column section -> the catalog column it shows and the connection kind its ids carry.
BOARD_COLUMNS = {"api": ("api", "api"), "mcp": ("mcp_agents", "mcp"), "local": ("local_llm", "local")}
VIEW_SECTIONS = ("favorites", *BOARD_COLUMNS)
# Pinned EVM windows (CLAUDE-WUA-EVM-PINNED-MULTIWINDOW-001): one per entry, window position in CSS pixels of the page.
MAX_WINDOWS = 24
MAX_LAYOUT_COORD = 100_000
_CONNECTION_ID = re.compile(r"(api|mcp|local):[A-Za-z0-9_.-]{1,80}:[A-Za-z0-9_.-]{1,110}")
MAX_STORE_BYTES = 2 * 1024 * 1024
MAX_TK_STATE_BYTES = 1024 * 1024
MAX_DESCRIPTION = 500
MAX_PARAMS_BILLION = 100_000
MAX_TITLE = 80
MAX_ERROR_TEXT = 300
DEFAULT_TIMEOUT_SECONDS = 30  # the timeout gigachat_transport uses for its own requests
DEFAULT_DIAGNOSTIC_LIMIT = 1000
LIMITS = {"timeout_seconds": (5, 120), "diagnostic_limit_chars": (200, 4000)}
PROFILE_DEFAULTS = {"timeout_seconds": DEFAULT_TIMEOUT_SECONDS, "diagnostic_limit_chars": DEFAULT_DIAGNOSTIC_LIMIT}
DEFAULT_THRESHOLDS = {"yellow": 20, "orange": 27, "red": 30}
FUTURE_TOLERANCE = timedelta(minutes=5)
TEST_MESSAGE = "Привет. Подтверди получение тестового сообщения."
_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,79}")
_SECRETISH = re.compile(r"(?i)\b(basic|bearer)\s+[A-Za-z0-9._~+/=-]{6,}")
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")

# API status colours shared by the card and the diagnostic window.
INDICATOR_COLORS = {"GREEN": "green", "YELLOW": "yellow", "ORANGE": "orange",
                    "RED_CLOCK": "red", "RED_CROSS": "red", "GRAY": "gray", "UNKNOWN": "unknown"}


class ModelCardsError(RuntimeError):
    """Base error of the model cards service."""


class ModelCardRequestError(ModelCardsError):
    """The request is malformed (unknown field, bad value, wrong profile)."""


class UnknownModelCardError(ModelCardsError):
    """No model with this id in the shared registry."""


class SettingsConflictError(ModelCardsError):
    """The settings changed since the page read them (another window saved first)."""


class CheckRefusedError(ModelCardsError):
    """A check cannot run for this model (disabled in the registry, no adapter)."""


class ModelCardsStoreError(ModelCardsError):
    """The settings or check evidence cannot be persisted."""


# --- providers ----------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ApiProtocol:
    protocol_id: str
    auth: str
    fields: tuple[str, ...]
    catalog: bool
    manual_model: bool

    def public(self):
        return {"auth": self.auth, "fields": list(self.fields), "catalog": self.catalog,
                "manual_model": self.manual_model, "required_on_create": ["title", "timeout_seconds"]
                + (["api_key"] if self.auth == "dpapi" else []), "fixed_fields": ["base_url"],
                "defaults": dict(PROFILE_DEFAULTS)}


@dataclass(frozen=True)
class Provider:
    provider_id: str
    display_name: str
    country: str
    adapter: str | None  # an adapter module of this repository, or None: no adapter yet
    auth: str
    credential_env: str | None = None
    scope_env: str | None = None
    default_scope: str | None = None
    oauth_url: str | None = None
    api_url: str | None = None
    source: str = "builtin"
    protocols: tuple[ApiProtocol, ...] = ()  # first is the default


# The endpoints and environment names are those of gigachat_transport (a test keeps them equal); the
# transport itself is not imported, so this module cannot send anything.
BUILTIN_PROVIDERS = {
    "gigachat": Provider(
        provider_id="gigachat",
        display_name="GigaChat",
        country="Россия",
        adapter="gigachat_transport",
        auth="OAuth: ключ авторизации (Basic) из переменной среды → токен доступа на 25 минут",
        credential_env="GIGACHAT_CREDENTIALS",
        scope_env="GIGACHAT_SCOPE",
        default_scope="GIGACHAT_API_PERS",
        oauth_url="https://ngw.devices.sberbank.ru:9443/api/v2/oauth",
        api_url="https://api.giga.chat/v1/chat/completions",
        protocols=(ApiProtocol("gigachat-oauth", "server", ("title", "base_url", "provider_model_id",
                              "timeout_seconds"), False, False),),
    ),
    "cloudru": Provider("cloudru", "Cloud.ru", "Россия", "web_alarm.cloudru_transport",
        "Ключ API под Windows DPAPI", api_url=CLOUDRU_BASE_URL,
        protocols=(ApiProtocol("openai-chat", "dpapi", ("title", "base_url", "provider_model_id",
                               "timeout_seconds", "api_key"), True, True),)),
}
SCOPE_LABELS = {
    "GIGACHAT_API_PERS": "Физическое лицо · PERS",
    "GIGACHAT_API_B2B": "ИП и юрлица, предоплата · B2B",
    "GIGACHAT_API_CORP": "ИП и юрлица, постоплата · CORP",
}


def default_profile_id(provider_id: str) -> str:
    return f"{provider_id}-default"


def _adapter_state(provider: Provider) -> str:
    if provider.adapter is None:
        return "MISSING"
    try:
        found = importlib.util.find_spec(provider.adapter) is not None  # locates, does not import
    except (ImportError, ValueError):
        found = False
    return "AVAILABLE" if found else "MISSING"


# --- roles ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Role:
    role: str
    label: str
    hint: str
    field: str | None = None  # the Tk ui_state key with the model id
    enabled_field: str | None = None  # the Tk ui_state switch that turns the role on
    linked_to: str | None = None
    exists: bool = True
    runs: bool = True  # False: the assignment is real, but no runtime path uses it yet


ROLES = (
    Role("chat", "Чат", "Модель Чата Нейрополис. Для каждого диалога её можно выбрать у поля ввода сообщения.",
         runs=False),
    Role("planner", "Планировщик", "Составляет план TASK по этапам до начала работы и пересматривает его по фактам "
         "сервера; сам ничего не выполняет. Модель и включение — в настройках прежней Ultra (Tkinter).",
         field="planner_model_id", enabled_field="planner_enabled"),
    Role("verifier", "Верификатор", "Проверяет результаты по доказательствам сервера. Его модель используют Doctor "
         "Dredd и Final Review. Модель — в настройках прежней Ultra (Tkinter).", field="verifier_model_id"),
    Role("compressor", "Компрессор", "Сжимает историю диалога в рабочее представление, чтобы контекст помещался в "
         "лимит модели. Модель — в настройках прежней Ultra (Tkinter).", field="compressor_model_id"),
    Role("doctor_dredd", "Doctor Dredd", "Разовый арбитр: после повторной ошибки плана проверяет разговор с "
         "Планировщиком и советует исправление; TASK не исполняет. Своего назначения нет — работает на модели "
         "Верификатора, пока включён Планировщик.", field="verifier_model_id", enabled_field="planner_enabled",
         linked_to="verifier"),
    Role("executor", "Executor", "Основная модель (Main) прежней Ultra: выполняет TASK с инструментами по плану. "
         "Задаётся в прежней Ultra (Tkinter) как модель основного чата.", field="main_chat_model_id"),
    Role("final_review", "Final Review", "Итоговая проверка (Final Audit) выполненной TASK по плану и "
         "доказательствам. Своего назначения нет — использует модель Верификатора; включается в прежней Ultra.",
         field="verifier_model_id", enabled_field="final_audit_enabled", linked_to="verifier"),
    Role("context", "Context", "Отдельной роли контекста в runtime пока нет: контекст собирает сервер по политике "
         "роли. Назначение модели появится только после архитектурного решения.", exists=False),
)
TK_MODEL_FIELDS = ("main_chat_model_id", "planner_model_id", "verifier_model_id", "compressor_model_id")
TK_SWITCHES = ("planner_enabled", "final_audit_enabled")


def _tk_defaults() -> dict[str, Any]:
    import ui_state  # the Tk owner of these defaults; importing it reads nothing from disk

    defaults = ui_state.default_ui_state()
    return {key: defaults[key] for key in TK_MODEL_FIELDS + TK_SWITCHES}


def default_tk_state_path() -> Path:
    import ui_state

    return Path(ui_state.STATE_PATH)


def read_tk_assignments(path: Path | None, registry: Any) -> dict[str, Any]:
    """The assignments Tk Ultra runs with, read only, mirroring ``ui_state.load_ui_state`` and the Tk
    fallback to its default when a saved model is unknown or disabled in the registry."""
    if path is None:
        return {"state": "NOT_CONNECTED", "values": {}, "fallbacks": []}
    defaults = _tk_defaults()
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_TK_STATE_BYTES + 1)
    except FileNotFoundError:
        loaded: dict[str, Any] | None = None
    except OSError as exc:
        return {"state": "UNREADABLE", "values": {}, "fallbacks": [], "reason": type(exc).__name__}
    else:
        if len(raw) > MAX_TK_STATE_BYTES:
            return {"state": "UNREADABLE", "values": {}, "fallbacks": [], "reason": "too_large"}
        try:
            loaded = json.loads(raw.decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError):
            return {"state": "UNREADABLE", "values": {}, "fallbacks": [], "reason": "invalid_json"}
        if not isinstance(loaded, dict):
            return {"state": "UNREADABLE", "values": {}, "fallbacks": [], "reason": "not_an_object"}
    values = dict(defaults)
    if loaded is not None:
        for key in TK_MODEL_FIELDS:
            if isinstance(loaded.get(key), str):
                values[key] = loaded[key]
        for key in TK_SWITCHES:
            if isinstance(loaded.get(key), bool):
                values[key] = loaded[key]
    fallbacks = []
    for key in TK_MODEL_FIELDS:
        spec = registry.MODEL_REGISTRY.get(values[key])
        if spec is None or not spec.enabled:  # Tk itself falls back to its default here
            fallbacks.append({"field": key, "saved": safe_text(values[key], 80)})
            values[key] = defaults[key]
    return {"state": "DEFAULTS" if loaded is None else "SAVED", "values": values, "fallbacks": fallbacks}


def role_states(model_id: str, tk: Mapping[str, Any], chat: Mapping[str, Any]) -> list[dict[str, str]]:
    """``assigned`` / ``assigned_off`` (the role is switched off) / ``assigned_pending`` (assigned, but no runtime
    path uses the role yet) / ``not_assigned`` / ``not_in_runtime`` / ``unknown`` (the source cannot be read) for
    every role, from the real sources only."""
    result = []
    for role in ROLES:
        if not role.exists:
            state = "not_in_runtime"
        elif role.role == "chat":
            if chat.get("state") == "SAVED":
                state = "assigned" if chat.get("model_id") == model_id else "not_assigned"
            elif chat.get("state") == "NOT_SELECTED":
                state = "not_assigned"
            else:
                state = "unknown"
        elif tk["state"] not in ("SAVED", "DEFAULTS"):
            state = "unknown"
        elif tk["values"][role.field] != model_id:
            state = "not_assigned"
        elif role.enabled_field and not tk["values"][role.enabled_field]:
            state = "assigned_off"
        else:
            state = "assigned"
        if state == "assigned" and not role.runs:
            state = "assigned_pending"
        result.append({"role": role.role, "state": state})
    return result


# --- checkers -------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class CheckRequest:
    connection_id: str
    model_id: str
    provider_id: str
    provider_model_id: str
    api_url: str | None
    timeout_seconds: int
    message: str


@dataclass(frozen=True)
class CheckResult:
    ok: bool
    live: bool  # a real answer of the provider; a simulation is never recorded as a confirmation
    reply: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    uncertain: bool = False
    turn_id: str | None = None


class ApiChecker(Protocol):
    authorized: bool
    reason: str

    def check(self, request: CheckRequest) -> CheckResult: ...


class LiveCheckNotAuthorized:
    """The shipped checker: a real request to a paid API needs a separate user decision."""

    authorized = False
    reason = ("Настоящий запрос к API в этой версии не разрешён: нужен отдельный USER GO "
              "(ключи, тарифицируемые запросы).")

    def check(self, request: CheckRequest) -> CheckResult:  # pragma: no cover - never called while unauthorised
        raise CheckRefusedError(self.reason)


# --- helpers ---------------------------------------------------------------------------------------------


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _compare_completion(at: datetime, order: Any, prior: datetime, previous: Any) -> int:
    """Compare committed attempts within one ledger, otherwise use UTC (including legacy data)."""
    if (isinstance(order, list) and isinstance(previous, list) and len(order) == len(previous) == 2
            and isinstance(order[0], str) and order[0] == previous[0]
            and type(order[1]) is type(previous[1]) is int and min(order[1], previous[1]) >= 0):
        return (order[1] > previous[1]) - (order[1] < previous[1])
    return (at > prior) - (at < prior)


def _parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or len(value) > 64:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def safe_text(value: Any, limit: int) -> str:
    """Bounded display text: no control characters, nothing that looks like an Authorization value."""
    text = _CONTROL.sub(" ", str(value))
    text = _SECRETISH.sub(lambda m: m.group(1) + " [скрыто]", text)
    return text if len(text) <= limit else text[: max(0, limit - 1)] + "…"


def _int_in(name: str, value: Any) -> int:
    low, high = LIMITS[name]
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ModelCardRequestError(f"{name} must be an integer {low}..{high}")
    return value


def _clean_description(value: Any) -> str:
    if not isinstance(value, str):
        raise ModelCardRequestError("description must be text")
    text = value.replace("\r\n", "\n").replace("\r", "\n")
    if _CONTROL.search(text.replace("\t", " ")):
        raise ModelCardRequestError("description must not contain control characters")
    if len(text) > MAX_DESCRIPTION:
        raise ModelCardRequestError(f"description is limited to {MAX_DESCRIPTION} characters")
    return text


def _clean_params(value: Any) -> float | int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ModelCardRequestError("params_billion must be a number or null")
    if not 0 < value <= MAX_PARAMS_BILLION:
        raise ModelCardRequestError(f"params_billion must be in (0, {MAX_PARAMS_BILLION}]")
    return value


def _clean_title(value: Any) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > MAX_TITLE or _CONTROL.search(value):
        raise ModelCardRequestError(f"title must be 1..{MAX_TITLE} characters of text")
    return value.strip()


def _coordinate(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, int) and -MAX_LAYOUT_COORD <= value <= MAX_LAYOUT_COORD


_DAMAGED_LAYOUT = {"state": "CORRUPT", "revision": None, "windows": []}


def _layout(data: Mapping[str, Any]) -> dict[str, Any]:
    """The pinned windows part of the view file: absent (old files) = none; damaged = reported and ignored, while the
    column order and favourites of the same file stay valid. Only references and whole pixels are ever stored."""
    if "layout" not in data:
        return {"state": "EMPTY", "revision": 0, "windows": []}
    layout = data["layout"]
    if not isinstance(layout, dict) or set(layout) != {"revision", "windows"}:
        return dict(_DAMAGED_LAYOUT)
    revision, windows = layout["revision"], layout["windows"]
    if (isinstance(revision, bool) or not isinstance(revision, int) or revision < 0 or not isinstance(windows, list)
            or len(windows) > MAX_WINDOWS):
        return dict(_DAMAGED_LAYOUT)
    for window in windows:
        if not (isinstance(window, dict) and set(window) == {"connection_id", "x", "y"} and isinstance(window["connection_id"], str)
                and _CONNECTION_ID.fullmatch(window["connection_id"]) and _coordinate(window["x"]) and _coordinate(window["y"])):
            return dict(_DAMAGED_LAYOUT)
    if len({w["connection_id"] for w in windows}) != len(windows):
        return dict(_DAMAGED_LAYOUT)
    return {"state": "SAVED", "revision": revision, "windows": [dict(w) for w in windows]}


# --- the service -----------------------------------------------------------------------------------------


class ModelCards:
    def __init__(
        self,
        storage_root: str | os.PathLike[str],
        connections: UltraConnections,
        *,
        tk_state_path: Path | None,
        checker: ApiChecker | None = None,
        environ: Mapping[str, str] | None = None,
        now: Callable[[], datetime] = _utc_now,
        lock_timeout: float = DEFAULT_LOCK_TIMEOUT_SECONDS,
    ) -> None:
        root = Path(storage_root)
        self.settings_path = root / "ultra" / "model_settings.json"
        self.checks_path = root / "ultra" / "api_checks.json"
        self.view_path = root / "ultra" / "evm_view.json"
        self.lock_path = root / "locks" / "ultra" / "model_cards.lock"
        self.connections = connections
        self.tk_state_path = tk_state_path
        self.checker: ApiChecker = checker or LiveCheckNotAuthorized()
        self.gigachat_runtime = None
        self.environ = os.environ if environ is None else environ
        self.now = now
        self.lock_timeout = lock_timeout

    # --- stores ---------------------------------------------------------------------------------------

    def _load(self, path: Path, schema: str) -> dict[str, Any]:
        """``{"state": EMPTY | SAVED | CORRUPT, "data": ...}``; a damaged file is reported, never replaced."""
        try:
            with open(path, "rb") as handle:
                raw = handle.read(MAX_STORE_BYTES + 1)
        except FileNotFoundError:
            return {"state": "EMPTY", "data": {}}
        except OSError as exc:
            return {"state": "CORRUPT", "data": {}, "reason": type(exc).__name__}
        try:
            if len(raw) > MAX_STORE_BYTES:
                raise ValueError("too large")
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, dict) or data.get("schema") != schema or data.get("version") != SCHEMA_VERSION:
                raise ValueError("unknown schema or version")
        except (UnicodeDecodeError, ValueError):
            return {"state": "CORRUPT", "data": {}, "reason": "unreadable"}
        return {"state": "SAVED", "data": data}

    def _write(self, path: Path, data: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_name(f".{path.name}.{new_id('tmp')}.tmp")
        try:
            encoded = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
            if len(encoded.encode("utf-8")) > MAX_STORE_BYTES:
                raise ModelCardsStoreError("Settings exceed the readable storage limit")
            with temp.open("w", encoding="utf-8", newline="\n") as handle:
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp, path)
        except OSError as exc:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass
            raise ModelCardsStoreError(f"{path.name} could not be persisted: {type(exc).__name__}") from exc

    def _set_aside(self, path: Path) -> None:
        """A damaged file is kept next to the new one for diagnosis, never silently lost."""
        try:
            os.replace(path, path.with_name(f"{path.name}.corrupt-{new_id('ultra')}"))
        except FileNotFoundError:
            pass
        except OSError as exc:
            raise ModelCardsStoreError(f"damaged {path.name} could not be set aside: {type(exc).__name__}") from exc

    def _locked(self) -> InterProcessLock:
        lock = InterProcessLock(self.lock_path, timeout=self.lock_timeout)
        try:
            lock.acquire()
        except StoreLockTimeout as exc:
            raise ModelCardsStoreError("model cards lock not acquired") from exc
        return lock

    # --- External API profiles and value templates (execution authority stays in Turn) --------------------
    from model_registry import CLOUDRU_BASE_URL as EXTERNAL_URL, CLOUDRU_MODEL_ID as EXTERNAL_MODEL_ID
    from model_registry import CLOUDRU_WIRE_ID as EXTERNAL_WIRE_ID

    def _external_entry(self, raw):
        entry = raw.get("external_api")
        if entry is None:
            return None
        required = {"title", "credential_id", "timeout_seconds"}
        if (type(entry) is not dict or set(entry) not in (required, required | {"enabled"})
                or type(entry.get("enabled", True)) is not bool
                or type(entry["title"]) is not str or _clean_title(entry["title"]) != entry["title"]
                or type(entry["credential_id"]) is not str
                or not re.fullmatch(r"[0-9a-f]{32}", entry["credential_id"])
                or type(entry["timeout_seconds"]) is not int
                or not 5 <= entry["timeout_seconds"] <= 120):
            raise ModelCardsStoreError("External API configuration requires review")
        return {**entry, "enabled": entry.get("enabled", True)}

    @staticmethod
    def _wire_id(value):
        if type(value) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}", value):
            raise ModelCardRequestError("Invalid provider model identifier")
        return value

    def _constructor_data(self, raw):
        """Project old singletons in memory. Persist the projection only under a successful write CAS."""
        profiles = raw.get("profiles", {})
        models = raw.get("models", {})
        if type(profiles) is not dict or type(models) is not dict:
            raise ModelCardsStoreError("Invalid profile or model directory")
        profiles, models = dict(profiles), dict(models)
        default = default_profile_id("cloudru")
        legacy = self._external_entry(raw)
        if legacy:
            if default in profiles or self.EXTERNAL_MODEL_ID in models:
                raise ModelCardsStoreError("Conflicting Cloud.ru profile identities")
            profiles[default] = {**legacy, "provider": "cloudru", "protocol": "openai-chat",
                                 "credential_revision": raw["revision"]}
            models[self.EXTERNAL_MODEL_ID] = {"provider_model_id": self.EXTERNAL_WIRE_ID, "profile_id": default}
        credentials = set()
        pairs = set()
        for pid, prof in profiles.items():
            if type(prof) is not dict or prof.get("provider") != "cloudru":
                continue
            if (not _ID.fullmatch(pid) or prof.get("protocol") != "openai-chat"
                    or type(prof.get("credential_revision")) is not int or prof["credential_revision"] < 0):
                raise ModelCardsStoreError("Invalid Cloud.ru profile")
            entry = {key: prof.get(key) for key in ("title", "credential_id", "timeout_seconds", "enabled")}
            try:
                self._external_entry({"external_api": entry})
            except ModelCardRequestError:
                raise ModelCardsStoreError("Invalid Cloud.ru profile metadata") from None
            if entry["credential_id"] in credentials:
                raise ModelCardsStoreError("Conflicting credential ownership")
            credentials.add(entry["credential_id"])
        for mid, model in models.items():
            if type(model) is not dict or "provider_model_id" not in model:
                continue
            pid = model.get("profile_id")
            if type(pid) is not str or type(profiles.get(pid)) is not dict:
                raise ModelCardsStoreError("Invalid Cloud.ru model profile")
            try:
                wire = self._wire_id(model["provider_model_id"])
                if "display_name" in model:
                    _clean_title(model["display_name"])
            except ModelCardRequestError:
                raise ModelCardsStoreError("Invalid stored Cloud.ru model") from None
            if (not _ID.fullmatch(mid) or profiles[pid].get("provider") != "cloudru"
                    or type(model.get("enabled", True)) is not bool
                    or type(model.get("binding_revision", 0)) is not int or model.get("binding_revision", 0) < 0
                    or mid != self._cloud_model_id(pid, wire) or (pid, wire) in pairs):
                raise ModelCardsStoreError("Invalid Cloud.ru model binding")
            pairs.add((pid, wire))
        return profiles, models

    def _cloud_model_id(self, profile_id, wire):
        from model_registry import cloudru_model_id
        return cloudru_model_id(profile_id, wire)

    def _cloud_display_name(self, model):
        if "display_name" in model:
            return _clean_title(model["display_name"])
        wire = model["provider_model_id"]
        return "GigaChat 4" if wire == self.EXTERNAL_WIRE_ID else wire

    def external_registry_parts(self):
        from model_registry import ModelSpec, MODEL_REGISTRY
        try:
            _, _, models, _ = self._external_snapshot()
            external = tuple(ModelSpec(mid, self._cloud_display_name(m),
                                 "cloudru", m["provider_model_id"], enabled=False)
                             for mid, m in models.items() if isinstance(m, dict) and "provider_model_id" in m)
            labels = {mid: _clean_title(m["display_name"]) for mid, m in models.items()
                      if mid in MODEL_REGISTRY and isinstance(m, dict) and "display_name" in m}
            return external, labels
        except (ModelCardsError, TypeError, ValueError):
            return (), {}

    def external_specs(self):
        return self.external_registry_parts()[0]

    def _external_snapshot(self):
        from .external_api_secrets import SecretError, verify_profile_paths
        try:
            verify_profile_paths(self.settings_path, self.lock_path)
        except SecretError:
            raise ModelCardsStoreError("External API storage requires review") from None
        loaded = self._load(self.settings_path, SETTINGS_SCHEMA)
        if loaded["state"] == "CORRUPT":
            raise ModelCardsStoreError("EVM settings require review")
        raw = loaded["data"]
        revision = raw.get("revision", 0)
        if type(revision) is not int or revision < 0:
            raise ModelCardsStoreError("EVM settings require review")
        profiles, models = self._constructor_data(raw)
        return revision, profiles, models, raw

    def external_pin(self, model_id=None):
        """Ephemeral internal reference; not serialized to the browser or Turn."""
        _, profiles, models, _ = self._external_snapshot()
        model = models.get(model_id or self.EXTERNAL_MODEL_ID, {})
        entry = profiles.get(model.get("profile_id"))
        if ("provider_model_id" not in model or not model.get("enabled", True)
                or not entry or not entry["enabled"]):
            return None
        return max(entry["credential_revision"], model.get("binding_revision", 0)), entry["credential_id"], entry["timeout_seconds"]

    def catalog_pin(self, profile_id, revision=None):
        current, profiles, _, _ = self._external_snapshot()
        if revision is not None and (type(revision) is not int or revision != current):
            raise SettingsConflictError("Settings changed; reload and repeat")
        if type(profile_id) is not str or not _ID.fullmatch(profile_id):
            raise ModelCardRequestError("Invalid catalog profile")
        profile = profiles.get(profile_id)
        if not profile or profile.get("provider") != "cloudru" or not profile["enabled"]:
            raise CheckRefusedError("Catalog profile unavailable")
        return profile["credential_revision"], profile["credential_id"], profile["timeout_seconds"]

    def external_fixture_key(self, expected, model_id=None, *, profile_id=None):
        from .external_api_secrets import SecretError, read_credential
        def current():
            return self.catalog_pin(profile_id) if profile_id is not None else self.external_pin(model_id)
        if expected is None or current() != expected:
            return None
        try:
            key = read_credential(self.settings_path.parent, expected[1])
        except SecretError:
            return None
        return key if current() == expected else None

    # Field IDs are wire keys, independent of captions and display order. A template
    # copies values only. It never grants transport authority or owns credentials.
    API_FIELDS = {
        "title": {"type": "text", "maxLength": MAX_TITLE, "label": "Название подключения"},
        "base_url": {"type": "url", "label": "Адрес API"},
        "provider_model_id": {"type": "text", "label": "Модель провайдера"},
        "timeout_seconds": {"type": "integer", "min": 5, "max": 120, "label": "Тайм-аут, с"},
        "api_key": {"type": "secret", "label": "Ключ API"},
    }

    def _api_targets(self):
        from model_registry import list_model_specs
        targets = {self.EXTERNAL_MODEL_ID: {"base_url": self.EXTERNAL_URL,
                   "provider_model_id": self.EXTERNAL_WIRE_ID, "auth": "dpapi"}}
        for spec in list_model_specs():
            if spec.provider == "gigachat" and not spec.is_local:
                targets[spec.model_id] = {"base_url": BUILTIN_PROVIDERS[spec.provider].api_url,
                    "provider_model_id": spec.provider_model_id, "auth": "server"}
        return targets

    def _template_values(self, values, *, credential=False, stored=False):
        if type(values) is not dict or values.keys() != self.API_FIELDS.keys() - {"api_key"}:
            raise ModelCardRequestError("Invalid API template fields")
        manual = False
        if not credential and values["base_url"] == self.EXTERNAL_URL:
            wire = self._wire_id(values["provider_model_id"])
            # Retained value templates never acquire an execution capability, even after profile deletion.
            manual = stored or any(spec.provider_model_id == wire for spec in self.external_specs())
        if not manual and not any((not credential or t["auth"] == "dpapi") and
                   all(values[k] == t[k] for k in ("base_url", "provider_model_id"))
                   for t in self._api_targets().values()):
            raise ModelCardRequestError("Unsupported API destination or model")
        for name, field in self.API_FIELDS.items():
            if field["type"] == "integer":
                n = values[name]
                if type(n) is not int or not field["min"] <= n <= field["max"]:
                    raise ModelCardRequestError("Invalid API timeout")
        return {**values, "title": _clean_title(values["title"])}

    def _templates(self, raw):
        saved = raw.get("api_templates", {})
        if type(saved) is not dict or any(not re.fullmatch(r"[0-9a-f]{32}", k) for k in saved):
            raise ModelCardsStoreError("Invalid API template directory")
        from .api_profiles import template
        return {k: {"values": template(self, v) if type(v) is dict and "provider_id" in v
                    else self._template_values(v, stored=True)} for k, v in saved.items()}

    def _edit_template(self, raw, change, revision):
        import uuid
        templates = {k: v["values"] for k, v in self._templates(raw).items()}
        if type(change) is not dict:
            raise ModelCardRequestError("Expected template operation")
        if change.keys() == {"delete"} and str(change["delete"]) in templates:
            del templates[change["delete"]]
        elif change.keys() in ({"values"}, {"id", "values"}):
            tid = change.get("id", uuid.uuid4().hex)
            if "id" in change and (type(tid) is not str or tid not in templates):
                raise ModelCardRequestError("Unknown or protected template")
            values = self._template_values(change["values"])
            profiles, _ = self._constructor_data(raw)
            self._protect_text(profiles, [v for v in values.values() if isinstance(v, str)])
            templates[tid] = values
        else:
            raise ModelCardRequestError("Unknown or protected template")
        self._write(self.settings_path, {**raw, "schema": SETTINGS_SCHEMA, "version": SCHEMA_VERSION,
                                        "revision": revision + 1, "api_templates": templates})
        return self.external_api()

    def external_api(self):
        from .external_api_secrets import credential_state
        revision, profiles, models, raw = self._external_snapshot()
        entry = profiles.get(default_profile_id("cloudru"))
        templates = {"cloudru": {"builtin": True, "values": {
            "title": "Neuropolis Cloud.ru", "base_url": self.EXTERNAL_URL,
            "provider_model_id": self.EXTERNAL_WIRE_ID, "timeout_seconds": 30}}, **self._templates(raw)}
        credential = None if entry is None else credential_state(self.settings_path.parent, entry["credential_id"])
        return {"constructor": {**self._public_directory(profiles, models), "fields": self.API_FIELDS, "templates": templates,
                                "model_id": self.EXTERNAL_MODEL_ID, "targets": self._api_targets()},
                "revision": revision, "provider": "Cloud.ru", "base_url": self.EXTERNAL_URL,
                "provider_model_id": self.EXTERNAL_WIRE_ID, "generation_allowed": False,
                "connection": None if entry is None else {
                    "title": entry["title"], "timeout_seconds": entry["timeout_seconds"],
                    "enabled": entry["enabled"],
                    "credential_present": credential == "VALID",
                    "state": "CONFIGURED_NOT_VERIFIED" if credential == "VALID" else "CREDENTIAL_REQUIRES_REVIEW"}}

    def _public_directory(self, profiles, models):
        from model_registry import list_model_specs
        from .external_api_secrets import credential_state
        profiles = dict(profiles)
        definitions, public_profiles, entries = {}, {}, {}
        for provider in BUILTIN_PROVIDERS.values():
            if not provider.protocols:
                continue
            definitions[provider.provider_id] = {"display_name": provider.display_name, "base_url": provider.api_url,
                "default_protocol": provider.protocols[0].protocol_id, "auth_label": provider.auth,
                "protocols": {v.protocol_id: v.public() for v in provider.protocols}}
            if provider.protocols[0].auth == "server":
                pid = default_profile_id(provider.provider_id)
                profiles.setdefault(pid, {"provider": provider.provider_id,
                    "title": self._default_profile(provider.provider_id)["title"]})
        for pid, prof in profiles.items():
            provider = definitions.get(prof.get("provider")) if isinstance(prof, dict) else None
            if provider is None:
                continue
            if type(prof.get("title")) is not str or not prof["title"].strip():
                raise ModelCardsStoreError("Invalid connection profile title")
            state = (credential_state(self.settings_path.parent, prof["credential_id"])
                     if "credential_id" in prof else "SERVER_MANAGED")
            public_profiles[pid] = {"provider_id": prof["provider"], "protocol": prof.get("protocol", provider["default_protocol"]),
                "title": prof["title"], "enabled": prof.get("enabled", True), "credential_state": state,
                **{k: prof.get(k, default) for k, default in PROFILE_DEFAULTS.items()}}
        for spec in list_model_specs():
            if spec.provider in definitions and not spec.is_local:
                model = models.get(spec.model_id, {})
                if not isinstance(model, dict):
                    raise ModelCardsStoreError("Invalid native model entry")
                entries[spec.model_id] = {"provider_id": spec.provider, "provider_model_id": spec.provider_model_id,
                    "profile_id": model.get("profile_id") or default_profile_id(spec.provider),
                    "display_name": model.get("display_name", spec.display_name)}
        for mid, model in models.items():
            if isinstance(model, dict) and "provider_model_id" in model:
                entries[mid] = {"provider_id": "cloudru", "profile_id": model["profile_id"],
                    "provider_model_id": model["provider_model_id"],
                    "display_name": self._cloud_display_name(model)}
        return {"providers": definitions, "profiles": public_profiles, "models": entries}

    def _protect_text(self, profiles, texts, *, new_key=None, replacing=None):
        from .external_api_secrets import read_credential, SecretError
        def check(key):
            if any(key in value for value in texts):
                raise ModelCardRequestError("Public fields cannot contain credentials")
        if new_key is not None:
            if type(new_key) is not str or not new_key:
                raise ModelCardRequestError("Invalid API key")
            check(new_key)
        for pid, profile in profiles.items():
            if isinstance(profile, dict) and "credential_id" in profile:
                try:
                    check(read_credential(self.settings_path.parent, profile["credential_id"]))
                except SecretError:
                    if pid != replacing or new_key is None:
                        raise ModelCardsStoreError("Protected API key requires replacement") from None

    def _apply_api_edit(self, profiles, models, edit, revision, raw, *, owner=None, selections=None):
        from . import api_profiles
        from uuid import uuid4
        from model_registry import MODEL_REGISTRY
        from .external_api_secrets import SecretError, protect_secret, write_credential
        allowed = {"provider_id", "protocol", "profile_id", "model_id", "provider_model_id",
                   "title", "timeout_seconds", "diagnostic_limit_chars", "api_key", "display_name",
                   "description", "params_billion", "enabled", "profile_enabled", "test_message"}
        if type(edit) is not dict or set(edit) - allowed or "profile_id" not in edit:
            raise ModelCardRequestError("Invalid constructor fields")
        provider = BUILTIN_PROVIDERS.get(edit.get("provider_id")) if type(edit.get("provider_id")) is str else None
        protocol = next((v for v in provider.protocols if v.protocol_id == edit.get("protocol")), None) if provider else None
        if not protocol or ("api_key" in edit and protocol.auth != "dpapi"):
            raise ModelCardRequestError("Unsupported protocol or credential")
        pid = edit["profile_id"]
        default = default_profile_id(provider.provider_id)
        if pid is not None and (type(pid) is not str or not _ID.fullmatch(pid)):
            raise ModelCardRequestError("Invalid profile identifier")
        create = pid is None
        if create:
            pid = default if protocol.auth == "dpapi" and default not in profiles else "profile_" + uuid4().hex
        prev = profiles.get(pid)
        if prev is None and not create and not (pid == default and protocol.auth == "server"):
            raise ModelCardRequestError("Unknown connection profile")
        if prev is not None and (prev.get("provider") != provider.provider_id
                                 or prev.get("protocol", protocol.protocol_id) != protocol.protocol_id):
            raise ModelCardRequestError("Profile belongs to another provider or protocol")
        prof = dict(prev or {})
        if owner is not None:
            api_profiles.require_access(raw, owner, None if create else prof)
            prof["api_profile"] = owner
        prof.update(provider=provider.provider_id, protocol=protocol.protocol_id,
                    title=_clean_title(edit.get("title", prof.get("title", self._default_profile(provider.provider_id)["title"]))))
        for field in LIMITS:
            prof[field] = _int_in(field, edit.get(field, prof.get(field, PROFILE_DEFAULTS[field])))
        if "test_message" in edit:
            prof["test_message"] = api_profiles.check_message(edit["test_message"])
        mid = edit.get("model_id")
        wire = self._wire_id(edit["provider_model_id"]) if "provider_model_id" in edit else None
        if mid is not None and (type(mid) is not str or not _ID.fullmatch(mid)):
            raise ModelCardRequestError("Invalid model identifier")
        if protocol.auth == "server":
            if mid is None and wire:
                mid = next((m.model_id for m in MODEL_REGISTRY.values() if m.provider == provider.provider_id
                            and m.provider_model_id == wire), None)
            spec = MODEL_REGISTRY.get(mid)
            if (mid is not None or wire is not None) and (not spec or spec.provider != provider.provider_id
                    or spec.is_local or wire not in (None, spec.provider_model_id)):
                raise ModelCardRequestError("Unknown native model")
            model = dict(models.get(mid, {}))
        else:
            if mid is not None:
                existing = models.get(mid, {})
                if existing.get("profile_id") != pid or not existing.get("provider_model_id") or wire not in (None, existing["provider_model_id"]):
                    raise ModelCardRequestError("Immutable model binding does not match")
                wire = existing["provider_model_id"]
            mid = self._cloud_model_id(pid, wire) if wire is not None else None
            model = dict(models.get(mid, {}))
            if wire:
                model["provider_model_id"] = wire
            if "enabled" not in prof:
                prof["enabled"] = True
        if "profile_enabled" in edit:
            if protocol.auth != "dpapi" or type(edit["profile_enabled"]) is not bool:
                raise ModelCardRequestError("Invalid connection switch")
            prof["enabled"] = edit["profile_enabled"]
        for field, validator in (("display_name", _clean_title), ("description", _clean_description),
                                 ("params_billion", _clean_params), ("enabled", self._model_switch)):
            if field in edit:
                if mid is None:
                    raise ModelCardRequestError("Select a model first")
                model[field] = validator(edit[field])
        if mid is not None:
            if protocol.auth == "dpapi" and model.get("enabled", True) != models.get(mid, {}).get("enabled", True):
                model["binding_revision"] = revision + 1
            model["profile_id"] = pid
            models[mid] = model
        key = edit.get("api_key")
        texts = [v for k, v in edit.items() if k != "api_key" and isinstance(v, str)]
        if owner is not None:
            texts.extend(api_profiles.apply_selections(self, models, selections, pid, provider.provider_id, protocol))
        if key is not None:
            texts.extend(g["title"] for g in api_profiles.groups(raw).values())
            # Check previously saved, browser-visible values too, before sealing a new key.
            texts.extend(v for record in [*profiles.values(), *models.values(), *raw.get("api_templates", {}).values()]
                         if isinstance(record, dict) for k,v in record.items()
                         if k not in ("credential_id",) and isinstance(v,str))
        self._protect_text(profiles, texts, new_key=key, replacing=pid)
        new_file = None
        old_id = prof.get("credential_id")
        if protocol.auth == "dpapi":
            if "api_key" in edit:
                try:
                    identity = uuid4().hex
                    new_file = write_credential(self.settings_path.parent, identity, protect_secret(key))
                except (SecretError, OSError):
                    raise ModelCardsStoreError("Protected API key storage failed") from None
                prof["credential_id"] = identity
            elif not old_id:
                raise ModelCardRequestError("A new connection requires its API key")
        if protocol.auth == "dpapi" and (not prev or new_file or
                any(prof.get(k) != prev.get(k) for k in ("enabled", "timeout_seconds"))):
            prof["credential_revision"] = revision + 1
        profiles[pid] = prof
        return pid, mid, new_file, old_id if new_file else None

    @staticmethod
    def _model_switch(value):
        if type(value) is not bool:
            raise ModelCardRequestError("Expected boolean model switch")
        return value

    def save_external_api(self, body):
        from .external_api_secrets import remove_credential, verify_profile_paths, SecretError
        if type(body) is not dict or type(body.get("base_revision")) is not int:
            raise ModelCardRequestError("Expected base_revision")
        try:
            verify_profile_paths(self.settings_path, self.lock_path)
        except SecretError:
            raise ModelCardsStoreError("External API storage requires review") from None
        lock = self._locked()
        try:
            revision, profiles, models, raw = self._external_snapshot()
            previous = profiles.get(default_profile_id("cloudru"))
            if revision != body["base_revision"]:
                raise SettingsConflictError("Settings changed; reload and repeat")
            if self._settings()["invalid_enabled"]:
                raise ModelCardsStoreError("EVM enabled state requires review")
            self._templates(raw)
            from . import api_profiles
            fields = {k:v for k,v in body.items() if k != "base_revision"}
            if fields.keys() in ({"new_api_profile"}, {"provider_template"}, {"provider_template","template_id"}):
                if "new_api_profile" in fields:
                    title = _clean_title(fields["new_api_profile"])
                    self._protect_text(profiles, [title])
                    saved = {"saved_api_profile": api_profiles.add_group(raw, title)}
                else:
                    from uuid import uuid4
                    template = api_profiles.template(self, fields["provider_template"])
                    self._protect_text(profiles, [v for v in template.values() if type(v) is str])
                    tid = fields.get("template_id", uuid4().hex)
                    if "template_id" in fields and (type(tid) is not str or tid not in raw.get("api_templates", {})):
                        raise ModelCardRequestError("Unknown or protected template")
                    raw["api_templates"] = {**raw.get("api_templates", {}), tid:template}
                    saved = {"saved_template":tid}
                self._write(self.settings_path, {**raw, "schema":SETTINGS_SCHEMA, "version":SCHEMA_VERSION,
                                                 "revision":revision+1})
                return {**self.external_api(), **saved}
            if fields.keys() == {"template"}:
                return self._edit_template(raw, fields["template"], revision)
            pid = default_profile_id("cloudru")
            mid = new_file = old_id = None
            if fields.keys() in ({"api_profile", "delete_profile"}, {"api_profile", "edit"}):
                owner = fields.pop("api_profile")
                target = fields.get("delete_profile")
                if "edit" in fields and type(fields["edit"]) is dict:
                    target = fields["edit"].get("profile_id")
                if type(target) is not str or target not in profiles:
                    raise ModelCardRequestError("Unknown connection profile")
                api_profiles.require_access(raw, owner, profiles[target])
            scoped = fields.keys() == {"api_profile", "connection", "selections"}
            if scoped:
                api_profiles.require_access(raw, fields["api_profile"])
            legacy_client = not scoped and not ({"edit", "delete_profile"} & fields.keys())
            if fields.keys() == {"delete_profile"} or (fields.keys() == {"delete"} and fields["delete"] is True):
                pid = fields.get("delete_profile", pid)
                if type(pid) is not str or not _ID.fullmatch(pid):
                    raise ModelCardRequestError("Invalid profile identifier")
                if pid not in profiles:
                    return self.external_api()
                if profiles[pid].get("provider") != "cloudru":
                    raise ModelCardRequestError("Only a protected external connection can be removed")
                old_id = profiles.pop(pid)["credential_id"]
                models = {k:v for k,v in models.items() if not isinstance(v,dict) or v.get("profile_id") != pid}
            else:
                if scoped:
                    edit = api_profiles.connection_edit(self, fields["connection"])
                elif fields.keys() == {"edit"}:
                    edit = fields["edit"]
                elif fields.keys() == {"enabled"} and previous is not None:
                    edit = {"provider_id":"cloudru", "protocol":"openai-chat", "profile_id":pid,
                            "profile_enabled":fields["enabled"]}
                else:
                    if "base_url" in fields or "provider_model_id" in fields:
                        self._template_values({k:v for k,v in fields.items() if k != "api_key"}, credential=True)
                        fields = {k:v for k,v in fields.items() if k not in ("base_url","provider_model_id")}
                    if set(fields) not in ({"title","timeout_seconds"}, {"title","timeout_seconds","api_key"}):
                        raise ModelCardRequestError("Invalid external API fields")
                    edit = {**fields,"provider_id":"cloudru","protocol":"openai-chat",
                            "profile_id":pid if previous else None,"provider_model_id":self.EXTERNAL_WIRE_ID}
                pid, mid, new_file, old_id = self._apply_api_edit(
                    profiles, models, edit, revision, raw,
                    owner=fields.get("api_profile") if scoped else None,
                    selections=fields.get("selections") if scoped else None)
            updated = {**raw, "profiles":profiles, "models":models, "schema":SETTINGS_SCHEMA,
                       "version":SCHEMA_VERSION, "revision":revision+1}
            updated.pop("external_api", None)
            # Old clients keep their documented on-disk singleton until an explicit constructor save.
            if legacy_client and default_profile_id("cloudru") not in raw.get("profiles", {}) and pid == default_profile_id("cloudru"):
                if pid in profiles:
                    updated["external_api"] = {k:profiles[pid][k] for k in ("title","credential_id","timeout_seconds","enabled")}
                    updated["profiles"] = {k:v for k,v in profiles.items() if k != pid}
                    updated["models"] = {k:v for k,v in models.items() if k != self.EXTERNAL_MODEL_ID}
            try:
                self._write(self.settings_path, updated)
            except ModelCardsStoreError:
                if new_file is not None:
                    remove_credential(self.settings_path.parent, new_file.stem.removeprefix("external-api-"))
                raise
            cleanup = not old_id or remove_credential(self.settings_path.parent, old_id)
            return {**self.external_api(), **({} if legacy_client else {"saved_profile_id":pid, "saved_model_id":mid}),
                    "old_credential_cleanup":cleanup}
        finally:
            lock.release()

    # --- settings ---------------------------------------------------------------------------------------

    @staticmethod
    def _thresholds(value: Any) -> dict[str, int]:
        if (type(value) is not dict or value.keys() != DEFAULT_THRESHOLDS.keys()
                or any(type(n) is not int for n in value.values())
                or not 0 < value["yellow"] < value["orange"] < value["red"] <= (1 << 53) - 1):
            raise ModelCardRequestError("expected integer days: 0 < yellow < orange < red")
        return dict(value)

    def _settings(self) -> dict[str, Any]:
        loaded = self._load(self.settings_path, SETTINGS_SCHEMA)
        data = loaded["data"]
        try:
            profiles, models = self._constructor_data(data)
            data = {**data, "profiles": profiles, "models": models}
        except (ModelCardsError, TypeError, ValueError):
            data, loaded = {}, {"state": "CORRUPT", "reason": "invalid_profile_binding"}
        revision = data.get("revision", 0) if loaded["state"] == "SAVED" else (0 if loaded["state"] == "EMPTY" else None)
        if loaded["state"] == "SAVED" and (isinstance(revision, bool) or not isinstance(revision, int) or revision < 0):
            loaded, data, revision = {"state": "CORRUPT", "reason": "unreadable"}, {}, None
        builtins=dict(BUILTIN_PROVIDERS)
        if self.connections.has_colibri:
            builtins["colibri"]=Provider("colibri","Клиент Нейрополис","Локально",
                "web_alarm.colibri_bridge_transport","Bearer Token · защищённый локальный Bridge")
        result = {"state": loaded["state"], "revision": revision, "ignored": 0,
                  "providers": builtins, "profiles": {}, "models": {}, "invalid_enabled": set()}
        try:
            result["indication"] = {"state": "SAVED" if "indication" in data else "DEFAULT",
                                    "thresholds": self._thresholds(data.get("indication", DEFAULT_THRESHOLDS))}
        except ModelCardRequestError:
            # A damaged display preference does not disable model execution.
            result["indication"] = {"state": "INVALID", "thresholds": dict(DEFAULT_THRESHOLDS)}
        if data.get("models") is not None and not isinstance(data.get("models"), dict):
            result.update(state="CORRUPT", reason="invalid_models")
        if loaded["state"] == "CORRUPT":
            result["reason"] = loaded.get("reason", "unreadable")
        for provider in builtins.values():
            if provider.provider_id != "cloudru":
                result["profiles"][default_profile_id(provider.provider_id)] = self._default_profile(provider.provider_id)
        for key, entry in (data.get("providers") or {}).items() if isinstance(data.get("providers"), dict) else ():
            try:
                if key in builtins or not _ID.fullmatch(key) or not isinstance(entry, dict):
                    raise ValueError
                # A manually added entry never names an adapter module: listing a provider is not support.
                result["providers"][key] = Provider(key, _clean_title(entry.get("display_name")),
                                                    _clean_title(entry.get("country", "—")), None,
                                                    "адаптер отсутствует", source="user")
            except (ValueError, ModelCardRequestError):
                result["ignored"] += 1
        for key, entry in (data.get("profiles") or {}).items() if isinstance(data.get("profiles"), dict) else ():
            try:
                if not _ID.fullmatch(key) or not isinstance(entry, dict) or entry.get("provider") not in result["providers"]:
                    raise ValueError
                revision_value = entry.get("credential_revision", 0)
                if isinstance(revision_value, bool) or not isinstance(revision_value, int) or revision_value < 0:
                    raise ValueError
                result["profiles"][key] = {
                    "profile_id": key, "provider_id": entry["provider"], "title": _clean_title(entry.get("title")),
                    "builtin": key in result["profiles"] and result["profiles"][key]["builtin"],
                    "credential_revision": revision_value,
                    **({"enabled": entry["enabled"]} if entry["provider"] == "cloudru" else {}),
                    **{name: _int_in(name, entry.get(name, PROFILE_DEFAULTS[name])) for name in LIMITS}}
            except (ValueError, ModelCardRequestError):
                result["ignored"] += 1
        for key, entry in (data.get("models") or {}).items() if isinstance(data.get("models"), dict) else ():
            try:
                if not _ID.fullmatch(key) or not isinstance(entry, dict):
                    raise ValueError
                profile_id = entry.get("profile_id")
                if profile_id is not None and profile_id not in result["profiles"]:
                    raise ValueError
                enabled = entry.get("enabled", True)
                if type(enabled) is not bool:
                    result["invalid_enabled"].add(key)
                    raise ValueError
                result["models"][key] = {"enabled": enabled,
                                         **({"display_name": _clean_title(entry["display_name"])} if "display_name" in entry else {}),
                                         "description": _clean_description(entry.get("description", "")),
                                         "params_billion": _clean_params(entry.get("params_billion")),
                                         "profile_id": profile_id, "updated_at": entry.get("updated_at")}
            except (ValueError, ModelCardRequestError):
                result["invalid_enabled"].add(key)
                result["ignored"] += 1
        return result

    @staticmethod
    def _default_profile(provider_id: str) -> dict[str, Any]:
        provider = BUILTIN_PROVIDERS.get(provider_id)
        return {"profile_id": default_profile_id(provider_id), "provider_id": provider_id,
                "title": f"{provider.display_name if provider else provider_id} — основной профиль", "builtin": True,
                "credential_revision": 0, **PROFILE_DEFAULTS}

    @staticmethod
    def _profile_for(settings: dict[str, Any], spec: Any) -> dict[str, Any]:
        chosen = settings["models"].get(spec.model_id, {}).get("profile_id")
        profile = settings["profiles"].get(chosen) if chosen else None
        if profile is None or profile["provider_id"] != spec.provider:
            profile = settings["profiles"].get(default_profile_id(spec.provider)) or ModelCards._default_profile(spec.provider)
        return profile

    # --- connection facts and settings version ---------------------------------------------------------

    def _connection_facts(self, provider: Provider | None) -> dict[str, Any]:
        if provider is None:
            return {"credential": {"source": None, "present": False}, "scope": {"value": None, "label": "—"}}
        present = bool(provider.credential_env) and provider.credential_env in self.environ  # presence only
        scope = None
        if provider.scope_env:
            raw = self.environ.get(provider.scope_env) or provider.default_scope
            scope = raw if isinstance(raw, str) and raw in SCOPE_LABELS else "NONSTANDARD"
        return {"credential": {"source": f"переменная среды {provider.credential_env}" if provider.credential_env else None,
                               "present": present},
                "scope": {"value": scope, "label": SCOPE_LABELS.get(scope, "Нестандартное значение" if scope else "—")}}

    @staticmethod
    def local_version(target_id: str, model_id: str) -> str:
        # target_id binds the authenticated Bridge, Manager, slot and model key.
        identity = json.dumps([target_id, model_id], separators=(",", ":"))
        return hashlib.sha256(identity.encode("ascii")).hexdigest()[:16]

    def _settings_version(self, spec: Any, provider: Provider | None, profile: dict[str, Any],
                          facts: dict[str, Any], permission_revision: str | None = None) -> str:
        """Changes when the key, the API profile, an endpoint or the called model changes; card text,
        parameter count and the freshness period are deliberately outside."""
        material = {
            "provider": spec.provider, "adapter": provider.adapter if provider else None,
            "profile_id": profile["profile_id"], "credential_env": provider.credential_env if provider else None,
            "credential_present": facts["credential"]["present"], "credential_revision": profile["credential_revision"],
            "scope": facts["scope"]["value"], "oauth_url": provider.oauth_url if provider else None,
            "api_url": provider.api_url if provider else None, "provider_model_id": spec.provider_model_id,
            "timeout_seconds": profile["timeout_seconds"],
        }
        if spec.is_local:
            return self.local_version(spec.model_id, spec.provider_model_id)
        if permission_revision is not None:
            material["permission_revision"] = permission_revision
        canonical = json.dumps(material, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("ascii")).hexdigest()[:16]

    # --- API status -------------------------------------------------------------------------------------

    def api_status(self, record: Mapping[str, Any] | None, *, settings_version: str, thresholds: dict[str, int],
                   checks_state: str, registry_enabled: bool, adapter_state: str) -> dict[str, Any]:
        now = self.now()
        record = record or {}
        success_at = _parse_time(record.get("last_success_at"))
        failure_at = _parse_time(record.get("last_failure_at"))
        result: dict[str, Any] = {
            "settings_version": settings_version,
            "last_success_at": record.get("last_success_at") if success_at else None,
            "last_success_source": record.get("last_success_source") if success_at else None,
            "last_generation_at": record.get("last_generation_at") or
                (record.get("last_success_at") if success_at and record.get("last_success_source") == "chat" else None),
            "last_diagnostic_at": record.get("last_diagnostic_at") or
                (record.get("last_success_at") if success_at and record.get("last_success_source") == "diagnostic" else None),
            "last_failure_at": record.get("last_failure_at") if failure_at else None,
            "last_failure": record.get("last_failure") if failure_at else None,
            "age_days": None, "verified": False,
        }

        def verdict(indicator: str, reason: str) -> dict[str, Any]:
            result.update(indicator=indicator, color=INDICATOR_COLORS[indicator], reason=reason)
            return result

        if record.get("settings_version") != settings_version:
            for name in ("last_success_at", "last_success_source", "last_generation_at"):
                result[name] = None
        elif (success_at is not None and checks_state != "CORRUPT"
              and -FUTURE_TOLERANCE <= now - success_at < timedelta(days=30)):
            # Freshness and transport availability are independent, including BUSY.
            result["verified"] = True
        if not registry_enabled:
            return verdict("GRAY", "REGISTRY_DISABLED")
        if adapter_state != "AVAILABLE":
            return verdict("UNKNOWN", "ADAPTER_MISSING")
        if checks_state == "CORRUPT":
            return verdict("UNKNOWN", "STATE_CORRUPT")
        if ((record.get("last_success_at") is not None and success_at is None)
                or (record.get("last_failure_at") is not None and failure_at is None)):
            return verdict("UNKNOWN", "TIMESTAMP_INVALID")
        unknown_at = _parse_time(record.get("last_unknown_at"))
        if record.get("last_unknown_at") is not None and unknown_at is None:
            return verdict("UNKNOWN", "TIMESTAMP_INVALID")

        def newer(kind, at, other, previous):
            if previous is None:
                return True
            cmp = _compare_completion(at, record.get(f"last_{kind}_order"),
                                      previous, record.get(f"last_{other}_order"))
            return cmp > 0 or (cmp == 0 and record.get("last_event") == kind)

        if (unknown_at is not None and newer("unknown", unknown_at, "success", success_at)
                and newer("unknown", unknown_at, "failure", failure_at)):
            return verdict("UNKNOWN", "LAST_OUTCOME_UNKNOWN")
        if (failure_at is not None and record.get("failure_settings_version") == settings_version
                and newer("failure", failure_at, "success", success_at)):
            return verdict("RED_CROSS", "LAST_CHECK_FAILED")
        if success_at is None:
            return verdict("UNKNOWN", "SETTINGS_CHANGED" if failure_at else "NEVER_CONFIRMED")
        if record.get("settings_version") != settings_version:
            return verdict("UNKNOWN", "SETTINGS_CHANGED")
        if success_at > now + FUTURE_TOLERANCE:
            return verdict("UNKNOWN", "TIMESTAMP_INVALID")
        age = max(now - success_at, timedelta(0))
        result["age_days"] = age.days
        if age.days >= 30 or age.days >= thresholds["red"]:
            return verdict("RED_CLOCK", "STALE")
        if age.days >= thresholds["orange"]:
            return verdict("ORANGE", "AGE_ORANGE")
        if age.days >= thresholds["yellow"]:
            return verdict("YELLOW", "AGE_YELLOW")
        return verdict("GREEN", "CONFIRMED")

    def _checks(self) -> dict[str, Any]:
        loaded = self._load(self.checks_path, CHECKS_SCHEMA)
        checks = loaded["data"].get("checks", {}) if loaded["state"] == "SAVED" else {}
        if not isinstance(checks, dict):
            return {"state": "CORRUPT", "checks": {}}
        return {"state": loaded["state"], "checks": {k: v for k, v in checks.items() if isinstance(v, dict)}}

    # --- view preferences: manual order of each column and favourites ------------------------------------

    def _present(self) -> dict[str, list[str]]:
        """Connection ids each board column shows now, in their natural order (the registry for API)."""
        columns = self.connections.catalog()["columns"]
        return {section: [c["connection_id"] for c in columns.get(column, {}).get("connections", [])
                          if isinstance(c, dict) and isinstance(c.get("connection_id"), str)]
                for section, (column, _) in BOARD_COLUMNS.items()}

    def _view(self) -> dict[str, Any]:
        """The stored arrangement; a damaged file is reported (natural order, no favourites), never replaced."""
        empty = {section: [] for section in VIEW_SECTIONS}
        loaded = self._load(self.view_path, VIEW_SCHEMA)
        if loaded["state"] != "SAVED":
            return {"state": loaded["state"], "revision": 0 if loaded["state"] == "EMPTY" else None, "stored": empty,
                    "layout": _layout({}) if loaded["state"] == "EMPTY" else dict(_DAMAGED_LAYOUT)}
        data, stored = loaded["data"], {}
        revision, sections = data.get("revision"), data.get("sections")
        valid = not isinstance(revision, bool) and isinstance(revision, int) and revision >= 0 and isinstance(sections, dict)
        for section in VIEW_SECTIONS if valid else ():
            ids = sections.get(section, [])
            if (not isinstance(ids, list) or len(set(map(str, ids))) != len(ids)
                    or not all(isinstance(x, str) and _CONNECTION_ID.fullmatch(x) for x in ids)):
                valid = False
                break
            stored[section] = list(ids)
        if not valid:
            return {"state": "CORRUPT", "revision": None, "stored": empty, "layout": dict(_DAMAGED_LAYOUT)}
        return {"state": "SAVED", "revision": revision, "stored": stored, "layout": _layout(data)}

    def view(self, present: dict[str, list[str]] | None = None) -> dict[str, Any]:
        """Effective board: stored order of the ids present now, then new ids in natural order; favourites are
        stored references to ids present anywhere. Stored ids that are absent now are kept, only not shown."""
        present = present if present is not None else self._present()
        stored = self._view()
        sections, hidden = {}, 0
        for section in BOARD_COLUMNS:
            here = set(present[section])
            kept = [x for x in stored["stored"][section] if x in here]
            sections[section] = kept + [x for x in present[section] if x not in kept]
            hidden += len(stored["stored"][section]) - len(kept)
        everywhere = {x for ids in present.values() for x in ids}
        sections["favorites"] = [x for x in stored["stored"]["favorites"] if x in everywhere]
        hidden += len(stored["stored"]["favorites"]) - len(sections["favorites"])
        layout = stored["layout"]  # windows of entries absent now are kept, only not shown (no broken window)
        windows = [dict(w) for w in layout["windows"] if w["connection_id"] in everywhere]
        return {"state": stored["state"], "revision": stored["revision"], "sections": sections, "hidden": hidden,
                "layout": {"state": layout["state"], "revision": layout["revision"], "windows": windows,
                           "hidden": len(layout["windows"]) - len(windows)}}

    def save_view(self, body: Mapping[str, Any]) -> dict[str, Any]:
        """Replace the order of one column (a complete permutation of what it shows) or the favourites (any ids
        shown now). Refused when the arrangement or the list of entries changed since ``base_revision``."""
        if set(body) - {"base_revision", "section", "order"}:
            raise ModelCardRequestError("unknown fields: " + ", ".join(sorted(set(body) - {"base_revision", "section", "order"})))
        section, order = body.get("section"), body.get("order")
        if section not in VIEW_SECTIONS:
            raise ModelCardRequestError("section must be one of: " + ", ".join(VIEW_SECTIONS))
        if (not isinstance(order, list)
                or not all(isinstance(x, str) and _CONNECTION_ID.fullmatch(x) for x in order)):
            raise ModelCardRequestError("order must be a list of connection ids <kind>:<provider>:<id>")
        if len(set(order)) != len(order):
            raise ModelCardRequestError("order repeats a connection id")
        if section != "favorites" and any(x.split(":", 1)[0] != BOARD_COLUMNS[section][1] for x in order):
            raise ModelCardRequestError(f"the {section} column holds only {BOARD_COLUMNS[section][1]} connections")
        present = self._present()
        visible = {x for ids in present.values() for x in ids} if section == "favorites" else set(present[section])
        if not set(order) <= visible or (section != "favorites" and set(order) != visible):
            raise SettingsConflictError("the list of entries changed since it was read; reload and repeat")
        lock = self._locked()
        try:
            current = self._view()
            if body.get("base_revision") != current["revision"]:
                raise SettingsConflictError("the board arrangement changed since it was read; reload and repeat")
            if current["state"] == "CORRUPT" or current["layout"]["state"] == "CORRUPT":
                self._set_aside(self.view_path)
            stored = dict(current["stored"])
            stored[section] = list(order) + [x for x in stored[section] if x not in visible and x not in order]
            data = {"schema": VIEW_SCHEMA, "version": SCHEMA_VERSION, "revision": (current["revision"] or 0) + 1, "sections": stored}
            if current["layout"]["state"] == "SAVED":  # the windows survive an order change (absent: the old schema stays)
                data["layout"] = {"revision": current["layout"]["revision"], "windows": current["layout"]["windows"]}
            self._write(self.view_path, data)
        finally:
            lock.release()
        return self.view(present)

    def save_layout(self, body: Mapping[str, Any]) -> dict[str, Any]:
        """Open, move (and raise) or close the pinned window of one entry: ``{connection_id, window: {x, y} | null}``.
        One window per entry; the last opened or moved one is on top. The layout has its own revision inside the view
        file: a moved window never makes a column order stale, and pages changing different windows lose nothing."""
        if set(body) != {"connection_id", "window"}:
            raise ModelCardRequestError("the layout takes exactly: connection_id, window")
        connection_id, window = body["connection_id"], body["window"]
        if not isinstance(connection_id, str) or not _CONNECTION_ID.fullmatch(connection_id):
            raise ModelCardRequestError("connection_id must be <kind>:<provider>:<id>")
        if window is not None and not (isinstance(window, dict) and set(window) == {"x", "y"}
                                       and _coordinate(window["x"]) and _coordinate(window["y"])):
            raise ModelCardRequestError(f"window must be null or {{x, y}} in whole pixels within ±{MAX_LAYOUT_COORD}")
        present = self._present()
        if window is not None and connection_id not in {x for ids in present.values() for x in ids}:
            raise SettingsConflictError("the entry is not shown now; reload and repeat")
        lock = self._locked()
        try:
            current = self._view()
            layout = current["layout"]
            windows = [w for w in layout["windows"] if w["connection_id"] != connection_id]
            if window is None and len(windows) == len(layout["windows"]) and layout["state"] != "CORRUPT":
                return self.view(present)  # closing a window that is not open changes nothing
            if window is not None:
                windows.append({"connection_id": connection_id, "x": window["x"], "y": window["y"]})
            if len(windows) > MAX_WINDOWS:
                raise ModelCardRequestError(f"at most {MAX_WINDOWS} pinned windows")
            if current["state"] == "CORRUPT" or layout["state"] == "CORRUPT":
                self._set_aside(self.view_path)
            self._write(self.view_path, {"schema": VIEW_SCHEMA, "version": SCHEMA_VERSION, "revision": current["revision"] or 0,
                                         "sections": current["stored"],
                                         "layout": {"revision": (layout["revision"] or 0) + 1, "windows": windows}})
        finally:
            lock.release()
        return self.view(present)

    # --- the read model -------------------------------------------------------------------------------

    def _context(self, *, snapshot=None) -> dict[str, Any]:
        from .ultra_connections import _registry  # the one registry import of the EVM

        if snapshot is None:
            # Cloud chat readback and execution settings must not wait for Client.
            snapshot = self.connections.registry_snapshot(refresh=self.connections.colibri_mode != "READ_ONLY")
        registry,targets,_state=snapshot
        return {"registry":registry,"snapshot":snapshot,
                "targets":{t["target_id"]:t for t in targets},
                "settings":self._settings(),"checks":self._checks(),
                "gigachat_runtime":self.gigachat_runtime() if self.gigachat_runtime else None,
                "tk":read_tk_assignments(self.tk_state_path,_registry()),
                "chat":self.connections.selection("chat",registry=registry)}

    def _spec(self, registry: Any, model_id: Any) -> Any:
        if not isinstance(model_id, str) or not _ID.fullmatch(model_id):
            raise ModelCardRequestError("model_id must be a short lowercase id")
        spec = registry.MODEL_REGISTRY.get(model_id)
        if spec is None:
            raise UnknownModelCardError(f"no model {model_id!r} in the shared registry")
        return spec

    def _card(self, ctx: dict[str, Any], spec: Any) -> dict[str, Any]:
        settings = ctx["settings"]
        provider = settings["providers"].get(spec.provider)
        profile = self._profile_for(settings, spec)
        facts = self._connection_facts(provider)
        runtime = ctx.get("gigachat_runtime") if spec.provider == "gigachat" else None
        revision = runtime[3] if runtime is not None else None
        version = self._settings_version(spec, provider, profile, facts, revision)
        connection_id = connection_id_for(spec)
        record = ctx["checks"]["checks"].get(connection_id)
        entry = settings["models"].get(spec.model_id, {})
        params = entry.get("params_billion")
        target = ctx.get("targets", {}).get(spec.model_id)
        adapter = "AVAILABLE" if target is not None else (_adapter_state(provider) if provider else "MISSING")
        status = self.api_status(record, settings_version=version, thresholds=settings["indication"]["thresholds"],
                                 checks_state=ctx["checks"]["state"],
                                 registry_enabled=bool(spec.enabled or spec.provider == "cloudru" or target is not None),
                                 adapter_state=adapter)
        enabled = (settings["state"] != "CORRUPT" and spec.model_id not in settings["invalid_enabled"]
                   and bool(entry.get("enabled", True)))
        if spec.provider == "cloudru":
            enabled = enabled and profile.get("enabled") is True
        availability = None
        if runtime is not None:
            state, reason, session, _ = runtime
            availability = state if state != "INACTIVE" else "UNVERIFIED"
            if state == "ACTIVE":
                if spec.provider_model_id not in session._available:
                    availability = "UNAVAILABLE"
                elif not any(c.model_id == spec.model_id for c in session.approval.contracts):
                    availability = "NOT_APPROVED"
                else:
                    availability = "AVAILABLE"
            status.update(runtime_reason=reason, availability=availability)
        last_output = None
        out = self._current_output(record) if isinstance(record, dict) else None
        if out is not None:
            last_output = {"kind": out.get("kind"), "at": out.get("at"),
                           "text": safe_text(out.get("text", ""), profile["diagnostic_limit_chars"])}
        catalog_only = target is not None and self.connections.colibri_mode == "READ_ONLY"
        indicator, reason = status["indicator"], status["reason"]
        if settings["state"] == "CORRUPT" or spec.model_id in settings["invalid_enabled"]:
            indicator, reason = "UNKNOWN", "STATE_CORRUPT"
        elif not enabled:
            indicator, reason = "GRAY", "MODEL_DISABLED"
        elif spec.provider == "cloudru" and reason == "NEVER_CONFIRMED":
            indicator, reason = "UNKNOWN", "EXTERNAL_NOT_VERIFIED"
        elif target is not None and status["reason"] == "NEVER_CONFIRMED":
            # Availability and BUSY are properties of the current slot.
            indicator = "UNKNOWN"
            reason = "LOCAL_CATALOG_ONLY" if catalog_only else "LOCAL_OFFLINE_UNVERIFIED"
        elif spec.enabled and availability == "UNAVAILABLE":
            indicator, reason = "RED_CROSS", "MODEL_UNAVAILABLE"
        status.update(indicator=indicator, color=INDICATOR_COLORS[indicator], reason=reason)
        return {
            **({"local_target": {**{k:target[k] for k in ("target_id","instance_id","model_id","status",
                "manager_name","slot_id","execution_mode","capabilities","limits")},
                "bridge_mode": self.connections.colibri_mode, "catalog_state": ctx["snapshot"][2]}}
                if target is not None else {}),
            "connection_id": connection_id, "model_id": spec.model_id, "display_name": entry.get("display_name", spec.display_name),
            "provider_id": spec.provider, "provider_model_id": spec.provider_model_id,
            "registry_enabled": bool(spec.enabled),
            "enabled": enabled, "is_local": bool(spec.is_local),
            **({"profile_enabled": profile.get("enabled") is True,
                "model_enabled": entry.get("enabled", True)} if spec.provider == "cloudru" else {}),
            "params_billion": params, "params_source": "user" if params is not None else "unknown",
            "description": entry.get("description", ""), "profile_id": profile["profile_id"],
            "settings_version": version, "roles": role_states(spec.model_id, ctx["tk"], ctx["chat"]),
            "api": status, "last_output": last_output,
            "last_diagnostic_reply": (safe_text(record.get("last_diagnostic_reply", ""), profile["diagnostic_limit_chars"])
                                      if isinstance(record, dict) else ""),
            "last_reply_at": record.get("last_reply_at") if isinstance(record, dict) else None,
        }

    def catalog(self) -> dict[str, Any]:
        """Everything the EVM cards show, including explicitly bound catalog reads."""
        ctx = self._context(snapshot=self.connections.registry_snapshot())
        settings, tk = ctx["settings"], ctx["tk"]
        providers = []
        for provider in settings["providers"].values():
            facts = self._connection_facts(provider)
            providers.append({
                "provider_id": provider.provider_id, "display_name": provider.display_name,
                "country": provider.country, "source": provider.source, "adapter": provider.adapter,
                "adapter_state": _adapter_state(provider), "auth": provider.auth,
                "oauth_url": provider.oauth_url, "api_url": provider.api_url, **facts})
        return {
            "network_calls": None if self.connections.has_colibri else 0,
            "settings": {"state": settings["state"], "revision": settings["revision"], "ignored": settings["ignored"],
                         **({"reason": settings["reason"]} if "reason" in settings else {})},
            "indication": settings["indication"],
            "checks": {"state": ctx["checks"]["state"]},
            "roles_source": {"state": tk["state"], "fallbacks": tk["fallbacks"],
                             "chat_state": ctx["chat"].get("state"),
                             **({"reason": tk["reason"]} if "reason" in tk else {})},
            "role_definitions": [{"role": r.role, "label": r.label, "hint": r.hint, "exists": r.exists,
                                  "runs": r.runs, "linked_to": r.linked_to} for r in ROLES],
            "providers": providers,
            "profiles": list(settings["profiles"].values()),
            "limits": {"description": MAX_DESCRIPTION, "params_billion": MAX_PARAMS_BILLION,
                       **{name: list(bounds) for name, bounds in LIMITS.items()}},
            "test_message": TEST_MESSAGE,
            "live_check": {"authorized": bool(self.checker.authorized),
                           "reason": None if self.checker.authorized else self.checker.reason},
            "cards": [self._card(ctx, spec) for spec in ctx["registry"].list_model_specs()],
            "view": self.view({section:[c["connection_id"] for c in
                self.connections.catalog(snapshot=ctx["snapshot"])["columns"][column]["connections"]]
                for section,(column,_) in BOARD_COLUMNS.items()}) if self.connections.has_colibri else self.view(),
        }

    def card(self, model_id: Any) -> dict[str, Any]:
        ctx = self._context()
        return self._card(ctx, self._spec(ctx["registry"], model_id))

    def execution_snapshot(self, model_id: str) -> dict[str, Any]:
        """Non-secret EVM profile captured for a newly accepted Ordinary Turn."""
        ctx = self._context()
        spec = self._spec(ctx["registry"], model_id)
        if ctx["settings"]["state"] == "CORRUPT":
            raise ModelCardsStoreError("EVM settings require review")
        card = self._card(ctx, spec)
        profile = self._profile_for(ctx["settings"], spec)
        return {"profile_id": profile["profile_id"], "settings_version": card["settings_version"],
                "timeout_seconds": profile["timeout_seconds"]}

    def is_enabled(self, model_id: str) -> bool:
        """One durable EVM switch; corrupt settings fail closed for new sends."""
        settings = self._settings()
        if isinstance(model_id, str) and model_id.startswith("cloudru_"):
            model = settings["models"].get(model_id, {})
            profile = settings["profiles"].get(model.get("profile_id"), {})
            return (settings["state"] != "CORRUPT" and model_id not in settings["invalid_enabled"]
                    and model.get("enabled") is True and profile.get("provider_id") == "cloudru"
                    and profile.get("enabled") is True)
        return (settings["state"] != "CORRUPT" and model_id not in settings["invalid_enabled"]
                and settings["models"].get(model_id, {}).get("enabled", True) is True)

    def set_enabled(self, model_id: Any, body: Mapping[str, Any]) -> dict[str, Any]:
        if (type(body) is not dict or set(body) != {"base_revision", "enabled"}
                or type(body["enabled"]) is not bool or type(body["base_revision"]) is not int):
            raise ModelCardRequestError("expected base_revision and boolean enabled")
        snapshot=self.connections.registry_snapshot()
        spec = self._spec(snapshot[0],model_id)
        if spec.provider == "cloudru":
            raise CheckRefusedError("External API generation is not available")
        lock = self._locked()
        try:
            current = self._settings()
            if current["state"] == "CORRUPT" or current["invalid_enabled"]:
                raise ModelCardsStoreError("EVM settings require review")
            if body["base_revision"] != current["revision"]:
                raise SettingsConflictError("settings changed since they were read; reload and repeat")
            raw = self._load(self.settings_path, SETTINGS_SCHEMA)["data"]
            models = dict(raw.get("models") or {})
            entry = dict(models.get(spec.model_id) or {})
            entry["enabled"] = body["enabled"]
            models[spec.model_id] = entry
            self._write(self.settings_path, {**raw, "schema": SETTINGS_SCHEMA, "version": SCHEMA_VERSION,
                                             "revision": current["revision"] + 1, "models": models})
        finally:
            lock.release()
        if spec.is_local:
            # A disappearing producer must not turn a committed switch into a
            # misleading failed write. Read the same validated snapshot.
            ctx=self._context(snapshot=snapshot)
            return self._card(ctx,spec)
        return self.card(spec.model_id)

    # --- writes -------------------------------------------------------------------------------------------

    def save_indication(self, body: Mapping[str, Any]) -> dict[str, Any]:
        if type(body.get("base_revision")) is not int:
            raise ModelCardRequestError("expected base_revision for EVM indication settings")
        if body.keys() == {"base_revision", "reset"} and body["reset"] is True:
            thresholds = dict(DEFAULT_THRESHOLDS)
        elif body.keys() == {"base_revision", "thresholds"}:
            thresholds = self._thresholds(body["thresholds"])
        else:
            raise ModelCardRequestError("expected thresholds or reset")
        lock = self._locked()
        try:
            current = self._settings()
            if current["state"] == "CORRUPT":
                raise ModelCardsStoreError("EVM settings require review")
            if body["base_revision"] != current["revision"]:
                raise SettingsConflictError("settings changed since they were read; reload and repeat")
            raw = self._load(self.settings_path, SETTINGS_SCHEMA)["data"]
            profiles = raw.get("profiles")
            if isinstance(profiles, dict):
                for entry in profiles.values():
                    if isinstance(entry, dict):
                        entry.pop("freshness_days", None)
            revision = current["revision"] + 1
            self._write(self.settings_path, {**raw, "schema": SETTINGS_SCHEMA, "version": SCHEMA_VERSION,
                                             "revision": revision, "indication": thresholds})
        finally:
            lock.release()
        return {"state": "SAVED", "thresholds": thresholds, "revision": revision}

    def save_settings(self, model_id: Any, body: Mapping[str, Any]) -> dict[str, Any]:
        """Card data of one model and the profile serving it, in one atomic write; refused when the
        settings changed since ``base_revision`` (another window saved first)."""
        allowed = {"base_revision", "description", "params_billion", "profile_id", "profile"}
        if set(body) - allowed:
            raise ModelCardRequestError("unknown fields: " + ", ".join(sorted(set(body) - allowed)))
        spec = self._spec(self.connections.registry_snapshot()[0], model_id)
        if spec.provider == "cloudru":
            raise ModelCardRequestError("Use the external API configuration route")
        if spec.is_local:
            raise ModelCardRequestError("Local execution profile is owned by Colibri")
        description = _clean_description(body.get("description", ""))
        params = _clean_params(body.get("params_billion"))
        profile_changes = body.get("profile") or {}
        if not isinstance(profile_changes, dict) or set(profile_changes) - set(LIMITS):
            raise ModelCardRequestError("profile accepts only " + ", ".join(LIMITS))
        lock = self._locked()
        try:
            current = self._settings()
            if current["invalid_enabled"]:
                raise ModelCardsStoreError("EVM enabled state requires review")
            if body.get("base_revision") != current["revision"]:
                raise SettingsConflictError("settings changed since they were read; reload and repeat")
            profile_id = body.get("profile_id") or self._profile_for(current, spec)["profile_id"]
            profile = current["profiles"].get(profile_id)
            if profile is None or profile["provider_id"] != spec.provider:
                raise ModelCardRequestError("profile_id must name a profile of this model's provider")
            for name, value in profile_changes.items():
                profile = {**profile, name: _int_in(name, value)}
            if current["state"] == "CORRUPT":
                self._set_aside(self.settings_path)
                raw: dict[str, Any] = {}
            else:
                raw = self._load(self.settings_path, SETTINGS_SCHEMA)["data"]
            models = dict(raw.get("models") or {}) if isinstance(raw.get("models"), dict) else {}
            profiles = dict(raw.get("profiles") or {}) if isinstance(raw.get("profiles"), dict) else {}
            providers = dict(raw.get("providers") or {}) if isinstance(raw.get("providers"), dict) else {}
            models[spec.model_id] = {**dict(models.get(spec.model_id) or {}), "description": description, "params_billion": params, "profile_id": profile_id,
                                     "updated_at": self.now().isoformat()}
            profiles[profile_id] = {**profiles.get(profile_id, {}), "provider": profile["provider_id"], "title": profile["title"],
                                    "credential_revision": profile["credential_revision"],
                                    **{name: profile[name] for name in LIMITS}}
            self._write(self.settings_path, {**raw, "schema": SETTINGS_SCHEMA, "version": SCHEMA_VERSION,
                                             "revision": (current["revision"] or 0) + 1, "models": models,
                                             "profiles": profiles, "providers": providers})
        finally:
            lock.release()
        return self.card(spec.model_id)

    def _record(self, connection_id: str, update: Callable[[dict[str, Any]], bool | None]) -> bool:
        lock = self._locked()
        try:
            loaded = self._checks()
            if loaded["state"] == "CORRUPT":
                self._set_aside(self.checks_path)
                checks: dict[str, Any] = {}
            else:
                checks = loaded["checks"]
            record = dict(checks.get(connection_id) or {})
            if update(record) is False:
                return False
            checks[connection_id] = record
            if len(json.dumps({"schema": CHECKS_SCHEMA, "version": SCHEMA_VERSION, "checks": checks},
                              ensure_ascii=False, indent=2).encode("utf-8")) + 1 > MAX_STORE_BYTES:
                raise ModelCardsStoreError("api_checks.json reached its bounded size; evidence was not changed")
            self._write(self.checks_path, {"schema": CHECKS_SCHEMA, "version": SCHEMA_VERSION, "checks": checks})
            return True
        finally:
            lock.release()

    @staticmethod
    def _mark_chat_turn(record: dict[str, Any], turn_id: str) -> bool:
        """Durable cross-outcome dedup; the short visible history cannot be the replay fence."""
        seen = record.get("seen_chat_turn_ids")
        if seen is None:
            history = record.get("history")
            seen = ([entry["turn_id"] for entry in history if type(entry) is dict
                     and type(entry.get("turn_id")) is str] if type(history) is list else [])
            seen.extend(value for value in (record.get("last_success_turn_id"), record.get("last_failure_turn_id"))
                        if type(value) is str and value not in seen)
        if (type(seen) is not list or any(type(value) is not str or not 0 < len(value) <= 128 for value in seen)
                or type(turn_id) is not str or not 0 < len(turn_id) <= 128):
            raise ModelCardsStoreError("chat Turn dedup evidence is invalid")
        if turn_id in seen:
            return False
        record["seen_chat_turn_ids"] = [*seen, turn_id]
        return True

    @staticmethod
    def _diagnostic_problem(kind: str, at: str, code: str = "") -> dict[str, str]:
        # Only known categories may reach the UI. Never echo a transport exception or response body.
        if kind == "unknown":
            text = "Исход проверки неизвестен. Ответ не подтверждён. Автоматического повтора нет."
        elif code in ("provider_http_401", "provider_http_403"):
            text = f"Провайдер отказал в доступе (HTTP {code[-3:]}). Проверьте ключ и права подключения."
        else:
            text = "Проверка завершилась ошибкой. Проверьте настройки подключения и доступ к модели."
        return {"kind": kind, "at": at, "text": text}

    @classmethod
    def _current_output(cls, record: Mapping[str, Any]) -> dict[str, Any] | None:
        out = record.get("last_output")
        out = out if isinstance(out, dict) else None
        at = record.get("last_diagnostic_at")
        # H78 kept the preceding reply on a FAILED/UNKNOWN Turn and tagged it as chat.
        # Match the diagnostic timestamp, never a later ordinary chat event. No migration on read.
        if not isinstance(at, str) or (out and (out.get("kind") != "reply" or out.get("at") == at)):
            return out
        history = record.get("history")
        if isinstance(history, list):
            for item in reversed(history):
                if isinstance(item, dict) and item.get("at") == at:
                    if item.get("outcome") == "FAILED":
                        return cls._diagnostic_problem("error", at, item.get("code", ""))
                    if item.get("outcome") == "UNKNOWN":
                        return cls._diagnostic_problem("unknown", at)
                    return out
        if at == record.get("last_failure_at"):
            return cls._diagnostic_problem("error", at)
        # A long run of ordinary turns can evict the matching H78 history entry.
        # Without evidence of the outcome do not resurface the preceding reply as current.
        return cls._diagnostic_problem("unknown", at)

    @staticmethod
    def _diagnostic_reply(record: dict[str, Any], at: str, reply: str) -> None:
        text = safe_text(reply, 8192)
        record.update(last_diagnostic_reply=text, last_reply_at=at,
                      last_output={"kind": "reply", "at": at, "text": text})

    def record_success(self, connection_id: str, settings_version: str, *, source: str, reply: str | None,
                       limit: int) -> None:
        at = self.now().isoformat()

        def update(record: dict[str, Any]) -> None:
            record.pop("last_success_order", None)
            record.update(settings_version=settings_version, last_success_at=at,
                          last_success_source=source, last_event="success")
            if source == "diagnostic":
                record.pop("last_diagnostic_order", None)
                record["last_diagnostic_at"] = at
                if reply is not None:
                    record.pop("last_reply_order", None)
                    self._diagnostic_reply(record, at, reply)
            record["history"] = [*((record.get("history") if type(record.get("history")) is list else [])[-49:]),
                                 {"at": at, "outcome": "CONFIRMED", "source": source,
                                  "settings_version": settings_version}]

        self._record(connection_id, update)

    def record_failure(self, connection_id: str, settings_version: str, *, code: str, message: str,
                       limit: int) -> None:
        at = self.now().isoformat()
        failure = {"code": safe_text(code, 60), "message": safe_text(message, MAX_ERROR_TEXT)}

        def update(record: dict[str, Any]) -> None:
            record.pop("last_diagnostic_order", None)
            record.pop("last_failure_order", None)
            record.update(last_diagnostic_at=at, last_failure_at=at, last_failure=failure,
                          failure_settings_version=settings_version, last_event="failure")
            record["last_output"] = {"kind": "error", "at": at,
                                     "text": safe_text(f"{failure['code']}: {failure['message']}", limit)}
            record["history"] = [*((record.get("history") if type(record.get("history")) is list else [])[-49:]),
                                 {"at": at, "outcome": "FAILED", "code": failure["code"],
                                  "settings_version": settings_version}]

        self._record(connection_id, update)

    def record_unknown(self, connection_id: str, settings_version: str, *, code: str, limit: int) -> None:
        """An interrupted diagnostic with no confirmed Turn invalidates older green evidence."""
        at = self.now().isoformat()
        safe_code = safe_text(code, 60)

        def update(record: dict[str, Any]) -> None:
            record.pop("last_diagnostic_order", None)
            record.pop("last_unknown_order", None)
            record.update(last_diagnostic_at=at, last_unknown_at=at, last_event="unknown")
            record["last_output"] = {"kind": "unknown", "at": at,
                                     "text": safe_text("Исход проверки неизвестен: " + safe_code, limit)}
            record["history"] = [*((record.get("history") if type(record.get("history")) is list else [])[-49:]),
                                 {"at": at, "outcome": "UNKNOWN", "source": "diagnostic",
                                  "code": safe_code, "settings_version": settings_version}]

        self._record(connection_id, update)

    def _diagnostic_completion(self, turn_id: str, card: dict[str, Any],
                               outcome: str) -> tuple[datetime, list[Any] | None] | None:
        """Read the committed Turn before taking the card lock. Never date a Turn by callback time."""
        import run_store

        # The Ordinary checker only passes the Turn ID. Its verified personal Workspace
        # is shared by the Cloud and native diagnostic paths. Run ID == Turn ID.
        service = getattr(self.checker, "service", None)
        if service is None:
            return None
        _, root, wid = service._consent_workspace()
        if root is None:
            return None
        summary = run_store.load_run_summary(root, turn_id)
        if not summary:
            return None
        turn = summary["turn"]
        admission = turn["ordinary_admission"]
        profile = admission["evm_profile"]
        state, expected = {"CONFIRMED": ("SUCCEEDED", "turn_result"),
                           "FAILED": ("FAILED", "turn_failed"),
                           "UNKNOWN": ("UNKNOWN", "turn_uncertain")}[outcome]
        if (turn["state"] != state
                or turn["workspace_id"] != wid or turn["turn_id"] != turn_id or turn["run_id"] != turn_id
                or turn["references"]["model_ref"] != card["model_id"]
                or turn["references"]["context_ref"] != "evm-check:" + turn["idempotency_key"]
                or profile["profile_id"] != card["profile_id"]
                or profile["settings_version"] != card["settings_version"]):
            return None

        # An in-flight duplicate may report UNKNOWN without a terminal record.
        # It must not consume the dedup slot of the still running Turn.
        events = run_store.load_stream_records(root, turn_id, "SERVER")
        if (not events or events[-1]["event"] != expected
                or events[-1]["payload"]["attempt_id"] != turn["attempt_id"]):
            return None
        at = datetime.fromtimestamp(events[-1]["timestamp"], timezone.utc)

        # The workspace writer commits a terminal attempt and its SERVER event in
        # the same critical section. Its append position is stable even if the
        # clock repeats or goes backwards. Never use reservation order or the
        # revision observed on a later read. No budget decision or mutation here.
        ledger = run_store.load_workspace_run_index(root)["budget_ledger"]
        if ledger["workspace_id"] != wid:
            return None
        entries = ledger["events"]
        encoded = json.dumps(entries, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
        if hashlib.sha256(encoded.encode()).hexdigest() != ledger["events_sha256"]:
            return None
        positions = [i for i, item in enumerate(entries)
                     if item["op"] == "terminal" and item["provider_attempt_id"] == turn["attempt_id"]]
        if not positions and events[-1]["payload"].get("execution") == "not_started":
            return at, None
        if len(positions) != 1:
            return None
        stream = hashlib.sha256(ledger["ledger_id"].encode()).hexdigest()
        return at, [stream, positions[0]]

    def _record_chat(self, model_id: str, settings_version: str, turn_id: str | None,
                     diagnostic: bool, outcome: str, *, reply: str | None = None, code: str = "",
                     completed_at: float | None = None, local_model: str | None = None) -> bool:
        if local_model is not None:
            # Use only the committed, verified STANDARD completion. A new
            # catalog entry or a restarted Manager cannot transfer this proof.
            if (diagnostic or outcome != "CONFIRMED" or not turn_id or completed_at is None
                    or not re.fullmatch(r"tgt_[a-f0-9]{64}", model_id)
                    or settings_version != self.local_version(model_id, local_model)):
                return False
            connection = "local:colibri:" + model_id
        else:
            ctx = self._context()
            spec = self._spec(ctx["registry"], model_id)
            card = self._card(ctx, spec)
            if (spec.is_local or settings_version != card["settings_version"]
                    or not (card["enabled"] if spec.provider == "cloudru" else card["registry_enabled"])):
                return False
            connection = card["connection_id"]
        order = None
        committed = diagnostic and isinstance(turn_id, str) and turn_id.startswith("turn_")
        if committed:
            try:
                completion = self._diagnostic_completion(turn_id, card, outcome)
            except (OSError, ValueError, TypeError, KeyError, OverflowError):
                return False
            if completion is None:
                return False
            when, order = completion
        else:
            when = self.now() if completed_at is None else datetime.fromtimestamp(completed_at, timezone.utc)
            if completed_at is not None and when > self.now() + FUTURE_TOLERANCE:
                return False
        at = when.isoformat()
        source = "diagnostic" if diagnostic else "chat"
        kind = {"CONFIRMED": "success", "FAILED": "failure", "UNKNOWN": "unknown"}[outcome]
        entry = {"at": at, "outcome": outcome, "source": source,
                 "settings_version": settings_version, "turn_id": turn_id}
        if order:
            entry["order"] = order
        text = safe_text(reply, 8192) if diagnostic and reply is not None else None
        if kind == "failure":
            entry["code"] = safe_text(code, 60)

        def update(record: dict[str, Any]) -> bool:
            if local_model is None and (committed or completed_at is not None):
                # The settings file and the checks file share this lock. Do not
                # publish across a rebind while reading the completion evidence.
                current = self._settings()
                if current["state"] == "CORRUPT":
                    return False
                if current["revision"] != ctx["settings"]["revision"]:
                    fresh = self._card({**ctx, "settings": current}, spec)
                    if fresh["settings_version"] != settings_version or not fresh["enabled"]:
                        return False
            if turn_id is not None and not self._mark_chat_turn(record, turn_id):
                return False

            def advances(field: str) -> bool:
                previous = _parse_time(record.get(field + "_at"))
                return previous is None or _compare_completion(
                    when, order, previous, record.get(field + "_order")) >= 0

            def mark(field: str) -> None:
                record[field + "_at"] = at
                if order:
                    record[field + "_order"] = order
                else:
                    record.pop(field + "_order", None)

            # These maxima are independent. A late success can still be the last
            # good reply, without replacing a newer failure or unknown outcome.
            last = record.get("last_event")
            if last not in ("success", "failure", "unknown") or advances("last_" + last):
                record["last_event"] = kind
            if advances("last_" + kind):
                mark("last_" + kind)
                record["last_" + kind + "_turn_id"] = turn_id
                if kind == "success":
                    record.update(settings_version=settings_version, last_success_source=source)
                elif kind == "failure":
                    record.update(last_failure={"code": entry["code"], "message": "Turn did not succeed"},
                                  failure_settings_version=settings_version)
            if diagnostic:
                if advances("last_diagnostic"):
                    mark("last_diagnostic")
                    record["last_output"] = ({"kind": "reply", "at": at, "text": text or ""}
                                             if kind == "success" else self._diagnostic_problem(
                                                 "error" if kind == "failure" else "unknown", at, code))
                if kind == "success" and text is not None and advances("last_reply"):
                    mark("last_reply")
                    record["last_diagnostic_reply"] = text
            elif kind == "success" and advances("last_generation"):
                mark("last_generation")

            history = record.get("history")
            history = history[-50:] if type(history) is list else []
            pos = len(history)
            while pos and isinstance(history[pos - 1], dict):
                before = history[pos - 1]
                prior = _parse_time(before.get("at"))
                if prior is None or _compare_completion(when, order, prior, before.get("order")) >= 0:
                    break
                pos -= 1
            history.insert(pos, entry)
            record["history"] = history[-50:]
            return True

        return self._record(connection, update)

    def record_chat_success(self, model_id: str, settings_version: str, *, turn_id: str | None = None,
                            diagnostic: bool = False, reply: str | None = None,
                            completed_at: float | None = None, local_model: str | None = None) -> bool:
        return self._record_chat(model_id, settings_version, turn_id, diagnostic, "CONFIRMED",
                                 reply=reply, completed_at=completed_at, local_model=local_model)

    def record_chat_failure(self, model_id: str, settings_version: str, *, code: str, turn_id: str,
                            diagnostic: bool = False) -> bool:
        return self._record_chat(model_id, settings_version, turn_id, diagnostic, "FAILED", code=code)

    def record_chat_unknown(self, model_id: str, settings_version: str, *, turn_id: str,
                            diagnostic: bool = False) -> bool:
        return self._record_chat(model_id, settings_version, turn_id, diagnostic, "UNKNOWN")

    def run_check(self, model_id: Any) -> dict[str, Any]:
        """One fixed short test message through the configured checker; nothing is sent while the live
        check is not authorised, and a simulated answer never confirms the model."""
        ctx = self._context()
        spec = self._spec(ctx["registry"], model_id)
        card = self._card(ctx, spec)
        if spec.is_local:
            raise CheckRefusedError("Local LIVE check is not authorised")
        if not spec.enabled or not card["enabled"]:
            raise CheckRefusedError(f"model {spec.model_id!r} is disabled")
        if card["api"]["reason"] == "ADAPTER_MISSING":
            raise CheckRefusedError(f"provider {spec.provider!r} has no adapter")
        if not self.checker.authorized:
            return {"outcome": "LIVE_CHECK_NOT_AUTHORIZED", "message": self.checker.reason, "network_calls": 0,
                    "test_message": TEST_MESSAGE, "card": card}
        provider = ctx["settings"]["providers"][spec.provider]
        profile = self._profile_for(ctx["settings"], spec)
        version = card["settings_version"]  # captured before the call: a concurrent change cannot be confirmed
        request = CheckRequest(card["connection_id"], spec.model_id, spec.provider, spec.provider_model_id,
                               provider.api_url, profile["timeout_seconds"], TEST_MESSAGE)
        try:
            result = self.checker.check(request)
        except CheckRefusedError:
            raise
        except Exception as exc:  # without a completed Turn, the physical send state may be unknown
            result = CheckResult(ok=False, live=True, uncertain=True, error_code="checker_unknown",
                                 error_message=type(exc).__name__)
        limit = profile["diagnostic_limit_chars"]
        if not result.live:
            outcome = "SIMULATED"
            text = safe_text(result.reply or result.error_message or "", limit)
        elif result.uncertain:
            outcome = "UNKNOWN"
            if result.turn_id is None:
                self.record_unknown(card["connection_id"], version, code=result.error_code or "unknown", limit=limit)
            else:
                self.record_chat_unknown(spec.model_id, version, turn_id=result.turn_id)
            text = safe_text(result.error_code or "unknown", limit)
        elif result.ok:
            outcome = "CONFIRMED"
            if result.turn_id is None:
                self.record_success(card["connection_id"], version, source="diagnostic", reply=result.reply or "", limit=limit)
            else:
                self.record_chat_success(spec.model_id, version, turn_id=result.turn_id)
            text = safe_text(result.reply or "", limit)
        else:
            outcome = "FAILED"
            if result.turn_id is None:
                self.record_failure(card["connection_id"], version, code=result.error_code or "check_failed",
                                    message=result.error_message or "", limit=limit)
            else:
                self.record_chat_failure(spec.model_id, version, code=result.error_code or "check_failed", turn_id=result.turn_id)
            text = safe_text(f"{result.error_code or 'check_failed'}: {result.error_message or ''}", limit)
        return {"outcome": outcome, "text": text, "test_message": TEST_MESSAGE, "card": self.card(spec.model_id)}
