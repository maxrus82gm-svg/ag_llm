"""Personal directories in the existing EVM settings document.

An API profile groups connections. It is not a credential, a Turn admission or
a second model registry. Old profile_id values remain connection identifiers.
"""
from __future__ import annotations

import asyncio
import re
from uuid import uuid4

from .model_cards import (CheckRefusedError, LIMITS, ROLES, TEST_MESSAGE, ModelCardRequestError, ModelCardsStoreError,
                          SettingsConflictError, _clean_description, _clean_params, _clean_title,
                          _int_in, default_profile_id)

DEFAULT = "main"
DESTINATIONS = ("chat", "blueprints")
TEMPLATE_KEYS = {"provider_id", "protocol", "base_url", *LIMITS}


def groups(raw):
    saved = raw.get("api_profiles", {})
    if type(saved) is not dict:
        raise ModelCardsStoreError("Invalid API profile directory")
    result = {DEFAULT: {"title": "Основной"}}
    for owner, value in saved.items():
        if (not isinstance(owner, str) or not re.fullmatch(r"[a-f0-9]{32}", owner) or not isinstance(value, dict)
                or set(value) != {"title"} or not isinstance(value["title"], str)
                or _clean_title(value["title"]) != value["title"]):
            raise ModelCardsStoreError("Invalid API profile")
        result[owner] = {"title": value["title"]}
    return result


def require_access(raw, owner, connection=None):
    """Single policy point for profile switches, edits and catalog reads.

    Presently these are personal UI groups within one authorised Studio.
    No extra login is claimed. A future UI lock belongs here, never in Turn.
    """
    if type(owner) is not str or owner not in groups(raw):
        raise ModelCardRequestError("Unknown API profile")
    if connection is not None and connection.get("api_profile", DEFAULT) != owner:
        raise ModelCardRequestError("Connection belongs to another API profile")


def add_group(raw, title):
    title = _clean_title(title)
    if any(v["title"].casefold() == title.casefold() for v in groups(raw).values()):
        raise ModelCardRequestError("API profile name already exists")
    owner = uuid4().hex
    raw["api_profiles"] = {**raw.get("api_profiles", {}), owner: {"title": title}}
    return owner


MESSAGE_LIMIT = 500


def check_message(value):
    if (type(value) is not str or not value.strip() or len(value) > MESSAGE_LIMIT or
            any(not char.isprintable() and char != "\n" for char in value)):
        raise ModelCardRequestError("Expected a visible test message of 1–500 characters")
    return value


def ratings(value):
    if (type(value) is not list or not all(type(v) is str for v in value)
            or len(set(value)) != len(value) or set(value) - {role.role for role in ROLES}):
        raise ModelCardRequestError("Invalid personal role ratings")
    return list(value)


def destinations(model):
    # The old selector exposed all its registered models, subject to normal
    # availability. Neither preference changes enablement or execution.
    values = model.get("destinations", {field: True for field in DESTINATIONS})
    if type(values) is not dict or set(values) != set(DESTINATIONS) or not all(type(v) is bool for v in values.values()):
        raise ModelCardsStoreError("Invalid model visibility")
    # Keep the H77 pair readable by older installations, even after rollback.
    if type(model.get("overview", True)) is not bool:
        raise ModelCardsStoreError("Invalid overview preference")
    return {**values, "overview":model.get("overview", True)}


def present(cards, response, session):
    """Augment the published H76 contract, checking that the two reads agree."""
    revision, _, models, raw = cards._external_snapshot()
    if revision != response["revision"]:
        raise SettingsConflictError("Settings changed; reload and repeat")
    directory = response["constructor"]
    directory.update(default_test_message=TEST_MESSAGE, message_limit=MESSAGE_LIMIT, api_profiles=groups(raw), limits={k:list(v) for k,v in LIMITS.items()})
    checker = cards.checker
    directory["cloudru_diagnostics"] = hasattr(checker, "cloud_available") and checker.cloud_available()
    for pid, item in directory["profiles"].items():
        stored = raw.get("profiles", {}).get(pid, {})
        owner = stored.get("api_profile", DEFAULT)
        require_access(raw, owner)
        item["api_profile"] = owner
        item["test_message"] = check_message(stored.get("test_message", TEST_MESSAGE))
    for mid, entry in directory["models"].items():
        model = models.get(mid, {})
        if entry["provider_id"] == "cloudru":
            from model_registry import cloudru_text_candidate
            entry["text_candidate"] = cloudru_text_candidate(entry["provider_model_id"])
        entry.update(destinations(model), ratings=ratings(model.get("ratings", [])))
        for name in ("description", "params_billion"):
            if name in model:
                entry[name] = model[name]
    return {**response, "profile_session": session}


def definition(cards, data):
    if type(data) is not dict or type(data.get("provider_id")) is not str or type(data.get("protocol")) is not str:
        raise ModelCardRequestError("Invalid API connection")
    # Use the same public protocol definitions as the constructor. An input
    # address is only compared here. It is never passed to a network client.
    provider = cards._public_directory({}, {})["providers"].get(data["provider_id"])
    if not provider or data.get("base_url") != provider["base_url"] or data["protocol"] not in provider["protocols"]:
        raise ModelCardRequestError("Unsupported API address or protocol")
    return provider["protocols"][data["protocol"]]


def template(cards, values):
    if type(values) is not dict or set(values) != TEMPLATE_KEYS:
        raise ModelCardRequestError("A provider template contains connection parameters only")
    definition(cards, values)
    return {**values, **{k:_int_in(k,values[k]) for k in LIMITS}}


def connection_edit(cards, values):
    fields = TEMPLATE_KEYS | {"profile_id", "title"}
    if type(values) is not dict or not fields <= values.keys() <= fields | {"api_key", "test_message"}:
        raise ModelCardRequestError("Invalid connection fields")
    definition(cards, values)
    return {k:v for k,v in values.items() if k != "base_url"}


def apply_selections(cards, models, rows, pid, provider, protocol):
    """Validate all changes in memory before credential I/O or publication."""
    from model_registry import MODEL_REGISTRY

    if type(rows) is not list:
        raise ModelCardRequestError("Expected model selections")
    seen, texts = set(), []
    fields = {"provider_model_id", *DESTINATIONS}
    extras = {"overview":cards._model_switch, "ratings":ratings, "display_name":_clean_title, "description":_clean_description, "params_billion":_clean_params}
    for row in rows:
        if type(row) is not dict or not fields <= row.keys() <= fields | extras.keys():
            raise ModelCardRequestError("Invalid model selection fields")
        wire = cards._wire_id(row["provider_model_id"])
        if wire in seen:
            raise ModelCardRequestError("Duplicate model selection")
        seen.add(wire)
        if protocol.auth == "dpapi":
            mid = cards._cloud_model_id(pid, wire)
            model = dict(models.get(mid, {}), provider_model_id=wire)
        else:
            mid = next((s.model_id for s in MODEL_REGISTRY.values() if not s.is_local
                        and s.provider == provider and s.provider_model_id == wire), None)
            if not mid or models.get(mid, {}).get("profile_id", default_profile_id(provider)) != pid:
                raise ModelCardRequestError("Native model must keep its registered connection")
            model = dict(models.get(mid, {}))
        model["profile_id"] = pid
        model["destinations"] = {field:cards._model_switch(row[field]) for field in DESTINATIONS}
        for field, validator in extras.items():
            if field in row:
                model[field] = validator(row[field])
        models[mid] = model
        texts.extend(v for v in model.values() if isinstance(v, str))
    return texts


def verified_preview(cards, mid, preview):
    """No client-selected endpoint, prompt, context or credential."""
    from model_registry import cloudru_text_candidate
    revision, profiles, models, raw = cards._external_snapshot()
    if type(preview.get("revision")) is not int or preview.get("revision") != revision:
        raise SettingsConflictError("Stale diagnostic preview")
    card = cards.card(mid)
    pid = card["profile_id"]
    provider = card["provider_id"]
    if (provider not in ("cloudru", "gigachat") or card["is_local"] or not card["enabled"]
            or (provider == "gigachat" and not card["registry_enabled"])
            or (provider == "cloudru" and not cloudru_text_candidate(card["provider_model_id"]))):
        raise CheckRefusedError("Model is disabled or incompatible")
    row = profiles.get(pid, {})
    require_access(raw, preview.get("api_profile"), row)
    message = check_message(row.get("test_message", TEST_MESSAGE))
    cards._protect_text(profiles, [message])
    nonce = preview.get("request_id")
    if type(nonce) is not str or not re.fullmatch(r"[a-f0-9]{32}", nonce):
        raise ModelCardRequestError("Invalid diagnostic request identity")
    expected = dict(revision=revision, api_profile=row.get("api_profile", DEFAULT), profile_id=pid,
                    model_id=mid, provider_id=provider, provider_model_id=card["provider_model_id"],
                    settings_version=card["settings_version"], message=message, request_id=nonce)
    if preview != expected or cards._external_snapshot()[0] != revision:
        raise SettingsConflictError("Preview changed")
    return card, message, _int_in("diagnostic_limit_chars", row.get("diagnostic_limit_chars", 1000))


def catalog(cards, body, access):
    """Explicit, credential-safe GET /models. No model check, admission or save."""
    from .cloudru_transport import CloudRuTransport, InvalidStream

    revision, profiles, _, raw = cards._external_snapshot()
    if type(body["base_revision"]) is not int or body["base_revision"] != revision:
        raise SettingsConflictError("Settings changed; reload and repeat")
    info = body["catalog_draft"]
    fields = {"profile_id","provider_id","protocol","base_url","timeout_seconds"}
    if type(info) is not dict or set(info) not in (fields, fields | {"api_key"}):
        raise ModelCardRequestError("Invalid catalog parameters")
    proto = definition(cards, info)
    pid = info["profile_id"]
    timeout = _int_in("timeout_seconds", info["timeout_seconds"])
    if pid is not None and type(pid) is not str:
        raise ModelCardRequestError("Invalid connection")
    current = profiles.get(pid)
    if pid is not None and current is None and not (
            proto["auth"] == "server" and pid == default_profile_id(info["provider_id"])):
        raise ModelCardRequestError("Unknown connection")
    require_access(raw, body["api_profile"], current if current else ({} if pid else None))
    if current and (current["provider"] != info["provider_id"]
                    or current.get("protocol", info["protocol"]) != info["protocol"]):
        raise ModelCardRequestError("Incorrect catalog binding")

    def result(outcome, rows=()):
        return {"outcome":outcome, "models":list(dict.fromkeys(rows)), "generation_confirmed":False}

    if not proto["catalog"]:
        if "api_key" in info:
            raise ModelCardRequestError("Server credentials only")
        if info["provider_id"] == "gigachat" and hasattr(cards.checker, "server_catalog"):
            try:
                native = cards.checker.server_catalog()
            except Exception:
                return result("CATALOG_UNAVAILABLE")
            if native is not None:
                if cards._external_snapshot()[0] != revision:
                    raise SettingsConflictError("Catalog changed")
                available, cached = native
                from model_registry import list_model_specs
                known = [s.provider_model_id for s in list_model_specs() if s.provider == "gigachat"
                         and not s.is_local and s.provider_model_id in available]
                return {**result("CATALOG_READ" if known else "CATALOG_EMPTY", known), "session_catalog":cached}
        return result("CATALOG_UNSUPPORTED")
    if proto["auth"] != "dpapi" or info["provider_id"] != "cloudru" or access is None:
        raise CheckRefusedError("Catalog access unavailable")
    if current and not current["enabled"]:
        raise CheckRefusedError("Connection disabled")
    fixture = access()
    if "api_key" in info:
        key = info["api_key"]
        if type(key) is not str or not re.fullmatch(r"[!-~]{1,4096}", key):
            raise ModelCardRequestError("Invalid API key")
        pin = revision

        def lookup(expected):
            return key if cards._external_snapshot()[0] == expected else None
    else:
        pin = cards.catalog_pin(pid, revision)

        def lookup(expected):
            return cards.external_fixture_key(expected, profile_id=pid) if cards.catalog_pin(pid, revision) == expected else None
    try:
        transport = CloudRuTransport(fixture, lookup, pin)
        rows = asyncio.run(transport.catalog_models(timeout))
    except TimeoutError:
        answer = result("CATALOG_TIMEOUT")
    except InvalidStream as error:
        code = str(error)
        answer = result("CATALOG_DENIED" if code in {"catalog_http_401","catalog_http_403"} else
                        "CATALOG_UNSUPPORTED" if code in {"catalog_http_404","catalog_http_405","catalog_http_501"} else
                        "CATALOG_UNAVAILABLE")
    except Exception as error:
        # Keep the HTTP implementation in the transport. Network libraries
        # can wrap the socket/asyncio deadline. Never serialize their messages.
        seen = set()
        while error and id(error) not in seen and not isinstance(error, TimeoutError):
            seen.add(id(error))
            error = error.__cause__ or error.__context__
        answer = result("CATALOG_TIMEOUT" if isinstance(error, TimeoutError) else "CATALOG_UNAVAILABLE")
    else:
        answer = result("CATALOG_READ" if rows else "CATALOG_EMPTY", rows)
    if cards._external_snapshot()[0] != revision:
        raise SettingsConflictError("Catalog connection changed")
    return {**answer, "synthetic": fixture is not None}
