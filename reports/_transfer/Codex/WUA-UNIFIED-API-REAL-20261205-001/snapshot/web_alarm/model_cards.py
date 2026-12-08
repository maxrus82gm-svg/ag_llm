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
MAX_VIEW_IDS = 500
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
    ),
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

    def external_specs(self):
        from model_registry import ModelSpec
        loaded = self._load(self.settings_path, SETTINGS_SCHEMA)
        if loaded["state"] != "SAVED":
            return ()
        try:
            entry = self._external_entry(loaded["data"])
        except (ModelCardsStoreError, ModelCardRequestError):
            return ()
        if entry is None:
            return ()
        return (ModelSpec(self.EXTERNAL_MODEL_ID, "GigaChat 4 Ultra", "cloudru",
                          self.EXTERNAL_WIRE_ID, enabled=False),)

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
        return revision, self._external_entry(raw), raw

    def _external_profile(self):
        return self._external_snapshot()[:2]

    def external_pin(self):
        """Ephemeral internal reference; not serialized to the browser or Turn."""
        revision, entry = self._external_profile()
        if entry is None or not entry["enabled"]:
            return None
        return revision, entry["credential_id"], entry["timeout_seconds"]

    def external_fixture_key(self, expected):
        from .external_api_secrets import SecretError, read_credential
        if expected is None or self.external_pin() != expected:
            return None
        try:
            key = read_credential(self.settings_path.parent, expected[1])
        except SecretError:
            return None
        return key if self.external_pin() == expected else None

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

    def _template_values(self, values, *, credential=False):
        if type(values) is not dict or values.keys() != self.API_FIELDS.keys() - {"api_key"}:
            raise ModelCardRequestError("Invalid API template fields")
        if not any((not credential or t["auth"] == "dpapi") and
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
        return {k: {"values": self._template_values(v)} for k, v in saved.items()}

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
            entry = self._external_entry(raw)
            if entry:
                from .external_api_secrets import read_credential, SecretError
                try:
                    secret = read_credential(self.settings_path.parent, entry["credential_id"])
                except SecretError:
                    raise ModelCardsStoreError("Protected API key requires review") from None
                if secret in values["title"]:
                    raise ModelCardRequestError("Invalid template title")
            templates[tid] = values
        else:
            raise ModelCardRequestError("Unknown or protected template")
        self._write(self.settings_path, {**raw, "schema": SETTINGS_SCHEMA, "version": SCHEMA_VERSION,
                                        "revision": revision + 1, "api_templates": templates})
        return self.external_api()

    def external_api(self):
        from .external_api_secrets import credential_state
        revision, entry, raw = self._external_snapshot()
        templates = {"cloudru": {"builtin": True, "values": {
            "title": "Neuropolis Cloud.ru", "base_url": self.EXTERNAL_URL,
            "provider_model_id": self.EXTERNAL_WIRE_ID, "timeout_seconds": 30}}, **self._templates(raw)}
        credential = None if entry is None else credential_state(self.settings_path.parent, entry["credential_id"])
        return {"constructor": {"fields": self.API_FIELDS, "templates": templates,
                                "model_id": self.EXTERNAL_MODEL_ID, "targets": self._api_targets()},
                "revision": revision, "provider": "Cloud.ru", "base_url": self.EXTERNAL_URL,
                "provider_model_id": self.EXTERNAL_WIRE_ID, "generation_allowed": False,
                "connection": None if entry is None else {
                    "title": entry["title"], "timeout_seconds": entry["timeout_seconds"],
                    "enabled": entry["enabled"],
                    "credential_present": credential == "VALID",
                    "state": "CONFIGURED_NOT_VERIFIED" if credential == "VALID" else "CREDENTIAL_REQUIRES_REVIEW"}}

    def save_external_api(self, body):
        from .external_api_secrets import (SecretError, protect_secret, write_credential,
                                           read_credential, remove_credential, verify_profile_paths)
        import uuid
        if type(body) is not dict or type(body.get("base_revision")) is not int:
            raise ModelCardRequestError("Expected base_revision")
        delete = body.keys() == {"base_revision", "delete"} and body["delete"] is True
        toggle = body.keys() == {"base_revision", "enabled"} and type(body["enabled"]) is bool
        edit = {"base_revision", "title", "timeout_seconds"}
        template = body.keys() == {"base_revision", "template"}
        if "base_url" in body or "provider_model_id" in body:
            self._template_values({k:v for k,v in body.items() if k not in ("base_revision","api_key")}, credential=True)
            body = {k:v for k,v in body.items() if k not in ("base_url","provider_model_id")}
        if not (template or delete or toggle or set(body) in (edit, edit | {"api_key"})):
            raise ModelCardRequestError("Invalid external API fields")
        try:
            verify_profile_paths(self.settings_path, self.lock_path)
        except SecretError:
            raise ModelCardsStoreError("External API storage requires review") from None
        lock = self._locked()
        try:
            try:
                verify_profile_paths(self.settings_path, self.lock_path)
            except SecretError:
                raise ModelCardsStoreError("External API storage requires review") from None
            current = self._settings()
            if current["state"] == "CORRUPT" or current["invalid_enabled"]:
                raise ModelCardsStoreError("EVM settings require review")
            if current["revision"] != body["base_revision"]:
                raise SettingsConflictError("Settings changed; reload and repeat")
            raw = self._load(self.settings_path, SETTINGS_SCHEMA)["data"]
            if template:
                return self._edit_template(raw, body["template"], current["revision"])
            self._templates(raw)
            previous = self._external_entry(raw)
            new_path = None
            if delete:
                if previous is None:
                    return self.external_api()
                raw = {k: v for k, v in raw.items() if k != "external_api"}
            elif toggle:
                if previous is None:
                    raise ModelCardRequestError("No external API connection")
                raw = {**raw, "external_api": {**previous, "enabled": body["enabled"]}}
            else:
                title = _clean_title(body["title"])
                timeout = body["timeout_seconds"]
                if type(timeout) is not int or not 5 <= timeout <= 120:
                    raise ModelCardRequestError("Timeout must be 5 to 120 seconds")
                if "api_key" not in body:
                    if previous is None:
                        raise ModelCardRequestError("API key required for a new connection")
                    identity = previous["credential_id"]
                    try:
                        if read_credential(self.settings_path.parent, identity) in title:
                            raise ModelCardRequestError("Invalid API key or title")
                    except SecretError:
                        raise ModelCardsStoreError("Protected API key requires replacement") from None
                else:
                    key = body["api_key"]
                    if type(key) is not str or (key and (key in title or any(key in t["title"] for t in raw.get("api_templates", {}).values()))):
                        raise ModelCardRequestError("Invalid API key or title")
                    try:
                        sealed = protect_secret(key)
                        identity = uuid.uuid4().hex
                        new_path = write_credential(self.settings_path.parent, identity, sealed)
                    except (SecretError, OSError):
                        raise ModelCardsStoreError("Protected API key storage failed") from None
                raw = {**raw, "external_api": {"title": title, "credential_id": identity,
                                               "timeout_seconds": timeout,
                                               "enabled": previous["enabled"] if previous else True}}
            try:
                self._write(self.settings_path, {**raw, "schema": SETTINGS_SCHEMA,
                    "version": SCHEMA_VERSION, "revision": current["revision"] + 1})
            except ModelCardsStoreError:
                if new_path is not None:
                    try:
                        new_path.unlink(missing_ok=True)
                    except OSError:
                        pass
                raise
            cleanup = True
            if previous is not None and (delete or new_path is not None):
                cleanup = remove_credential(self.settings_path.parent, previous["credential_id"])
            return {**self.external_api(), "old_credential_cleanup": cleanup}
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
            "age_days": None,
        }

        def verdict(indicator: str, reason: str) -> dict[str, Any]:
            result.update(indicator=indicator, color=INDICATOR_COLORS[indicator], reason=reason)
            return result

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
        if unknown_at is not None and (success_at is None or unknown_at > success_at or
                (unknown_at == success_at and record.get("last_event") == "unknown")) and (
                failure_at is None or unknown_at > failure_at or
                (unknown_at == failure_at and record.get("last_event") == "unknown")):
            return verdict("UNKNOWN", "LAST_OUTCOME_UNKNOWN")
        if (failure_at is not None and record.get("failure_settings_version") == settings_version
                and (success_at is None or failure_at > success_at or
                     (failure_at == success_at and record.get("last_event") == "failure"))):
            return verdict("RED_CROSS", "LAST_CHECK_FAILED")
        if success_at is None:
            return verdict("UNKNOWN", "SETTINGS_CHANGED" if failure_at else "NEVER_CONFIRMED")
        if record.get("settings_version") != settings_version:
            return verdict("UNKNOWN", "SETTINGS_CHANGED")
        if success_at > now + FUTURE_TOLERANCE:
            return verdict("UNKNOWN", "TIMESTAMP_INVALID")
        age = max(now - success_at, timedelta(0))
        result["age_days"] = age.days
        if age.days >= thresholds["red"]:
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
            if (not isinstance(ids, list) or len(ids) > MAX_VIEW_IDS or len(set(map(str, ids))) != len(ids)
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
        if (not isinstance(order, list) or len(order) > MAX_VIEW_IDS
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
        status = self.api_status(record, settings_version=version, thresholds=settings["indication"]["thresholds"],
                                 checks_state=ctx["checks"]["state"], registry_enabled=bool(spec.enabled),
                                 adapter_state=_adapter_state(provider) if provider else "MISSING")
        enabled = (settings["state"] != "CORRUPT" and spec.model_id not in settings["invalid_enabled"]
                   and bool(entry.get("enabled", True)))
        if spec.model_id == self.EXTERNAL_MODEL_ID:
            enabled = enabled and self.is_enabled(spec.model_id)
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
        if isinstance(record, dict) and isinstance(record.get("last_output"), dict):
            out = record["last_output"]
            last_output = {"kind": out.get("kind"), "at": out.get("at"),
                           "text": safe_text(out.get("text", ""), profile["diagnostic_limit_chars"])}
        target=ctx.get("targets",{}).get(spec.model_id)
        catalog_only = target is not None and self.connections.colibri_mode == "READ_ONLY"
        indicator, reason = status["indicator"], status["reason"]
        if settings["state"] == "CORRUPT" or spec.model_id in settings["invalid_enabled"]:
            indicator, reason = "UNKNOWN", "STATE_CORRUPT"
        elif not enabled:
            indicator, reason = "GRAY", "MODEL_DISABLED"
        elif spec.model_id == self.EXTERNAL_MODEL_ID:
            indicator, reason = "UNKNOWN", "EXTERNAL_NOT_VERIFIED"
        elif catalog_only:
            indicator, reason = "UNKNOWN", "LOCAL_CATALOG_ONLY"
        elif spec.enabled and target is not None:
            # Discovery of a synthetic Manager does not confirm a model response.
            indicator, reason = "UNKNOWN", "LOCAL_OFFLINE_UNVERIFIED"
        elif spec.enabled and availability == "UNAVAILABLE":
            indicator, reason = "RED_CROSS", "MODEL_UNAVAILABLE"
        status.update(indicator=indicator, color=INDICATOR_COLORS[indicator], reason=reason)
        return {
            **({"local_target": {**{k:target[k] for k in ("target_id","instance_id","model_id","status",
                "manager_name","slot_id","execution_mode","capabilities","limits")},
                "bridge_mode": self.connections.colibri_mode, "catalog_state": ctx["snapshot"][2]}}
                if target is not None else {}),
            "connection_id": connection_id, "model_id": spec.model_id, "display_name": spec.display_name,
            "provider_id": spec.provider, "provider_model_id": spec.provider_model_id,
            "registry_enabled": bool(spec.enabled),
            "enabled": enabled, "is_local": bool(spec.is_local),
            "params_billion": params, "params_source": "user" if params is not None else "unknown",
            "description": entry.get("description", ""), "profile_id": profile["profile_id"],
            "settings_version": version, "roles": role_states(spec.model_id, ctx["tk"], ctx["chat"]),
            "api": status, "last_output": last_output,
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
        if model_id == self.EXTERNAL_MODEL_ID:
            try:
                _, external = self._external_profile()
            except ModelCardsError:
                return False
            return (settings["state"] != "CORRUPT" and external is not None
                    and external["enabled"])
        return (settings["state"] != "CORRUPT" and model_id not in settings["invalid_enabled"]
                and settings["models"].get(model_id, {}).get("enabled", True) is True)

    def set_enabled(self, model_id: Any, body: Mapping[str, Any]) -> dict[str, Any]:
        if (type(body) is not dict or set(body) != {"base_revision", "enabled"}
                or type(body["enabled"]) is not bool or type(body["base_revision"]) is not int):
            raise ModelCardRequestError("expected base_revision and boolean enabled")
        snapshot=self.connections.registry_snapshot()
        spec = self._spec(snapshot[0],model_id)
        if spec.model_id == self.EXTERNAL_MODEL_ID:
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
        if spec.model_id == self.EXTERNAL_MODEL_ID:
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
            profiles[profile_id] = {"provider": profile["provider_id"], "title": profile["title"],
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

    def record_success(self, connection_id: str, settings_version: str, *, source: str, reply: str | None,
                       limit: int) -> None:
        at = self.now().isoformat()

        def update(record: dict[str, Any]) -> None:
            record.update(settings_version=settings_version, last_success_at=at,
                          last_success_source=source, last_event="success")
            if source == "diagnostic":
                record["last_diagnostic_at"] = at
            if reply is not None:
                record["last_output"] = {"kind": "reply", "at": at, "text": safe_text(reply, 8192)}
            record["history"] = [*((record.get("history") if type(record.get("history")) is list else [])[-49:]),
                                 {"at": at, "outcome": "CONFIRMED", "source": source,
                                  "settings_version": settings_version}]

        self._record(connection_id, update)

    def record_failure(self, connection_id: str, settings_version: str, *, code: str, message: str,
                       limit: int) -> None:
        at = self.now().isoformat()
        failure = {"code": safe_text(code, 60), "message": safe_text(message, MAX_ERROR_TEXT)}

        def update(record: dict[str, Any]) -> None:
            record.update(last_failure_at=at, last_failure=failure,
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
            record.update(last_unknown_at=at, last_event="unknown")
            record["last_output"] = {"kind": "unknown", "at": at,
                                     "text": safe_text("Исход проверки неизвестен: " + safe_code, limit)}
            record["history"] = [*((record.get("history") if type(record.get("history")) is list else [])[-49:]),
                                 {"at": at, "outcome": "UNKNOWN", "source": "diagnostic",
                                  "code": safe_code, "settings_version": settings_version}]

        self._record(connection_id, update)

    def record_chat_success(self, model_id: str, settings_version: str, *, turn_id: str | None = None,
                            diagnostic: bool = False) -> bool:
        """Extension point for an ordinary Ultra Chat answer: it refreshes the confirmation only when the
        server knows the exact model and the settings version the answer was produced with."""
        card = self.card(model_id)
        if settings_version != card["settings_version"] or not card["registry_enabled"]:
            return False
        at = self.now().isoformat()
        source = "diagnostic" if diagnostic else "chat"
        def update(record: dict[str, Any]) -> bool:
            if turn_id is not None and not self._mark_chat_turn(record, turn_id):
                return False
            record.update(settings_version=settings_version, last_success_at=at,
                          last_success_source=source, last_success_turn_id=turn_id, last_event="success")
            record["last_diagnostic_at" if diagnostic else "last_generation_at"] = at
            record["history"] = [*((record.get("history") if type(record.get("history")) is list else [])[-49:]),
                                 {"at": at, "outcome": "CONFIRMED", "source": source,
                                  "settings_version": settings_version, "turn_id": turn_id}]
            return True
        return self._record(card["connection_id"], update)

    def record_chat_failure(self, model_id: str, settings_version: str, *, code: str, turn_id: str,
                            diagnostic: bool = False) -> bool:
        """A failed or uncertain REAL Turn invalidates a prior confirmation once."""
        card = self.card(model_id)
        if settings_version != card["settings_version"] or not card["registry_enabled"]:
            return False
        at = self.now().isoformat()
        safe_code = safe_text(code, 60)
        def update(record: dict[str, Any]) -> bool:
            if not self._mark_chat_turn(record, turn_id):
                return False
            record.update(last_failure_at=at, last_failure={"code": safe_code, "message": "Turn did not succeed"},
                          failure_settings_version=settings_version, last_failure_turn_id=turn_id, last_event="failure")
            if diagnostic:
                record["last_diagnostic_at"] = at
            record["history"] = [*((record.get("history") if type(record.get("history")) is list else [])[-49:]),
                                 {"at": at, "outcome": "FAILED", "source": "chat", "code": safe_code,
                                  "settings_version": settings_version, "turn_id": turn_id}]
            return True
        return self._record(card["connection_id"], update)

    def record_chat_unknown(self, model_id: str, settings_version: str, *, turn_id: str,
                            diagnostic: bool = False) -> bool:
        card = self.card(model_id)
        if settings_version != card["settings_version"] or not card["registry_enabled"]:
            return False
        at = self.now().isoformat()
        def update(record: dict[str, Any]) -> bool:
            if not self._mark_chat_turn(record, turn_id):
                return False
            record.update(last_unknown_at=at, last_unknown_turn_id=turn_id, last_event="unknown")
            if diagnostic:
                record["last_diagnostic_at"] = at
            record["history"] = [*((record.get("history") if type(record.get("history")) is list else [])[-49:]),
                                 {"at": at, "outcome": "UNKNOWN", "source": "chat",
                                  "settings_version": settings_version, "turn_id": turn_id}]
            return True
        return self._record(card["connection_id"], update)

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
