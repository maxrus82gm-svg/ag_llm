"""Dispatch Ultra connection and EVM model-card requests to their services."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from .api_request import ApiError, _optional_query_text, _require_object
from .model_cards import CheckRefusedError, ModelCards
from .ultra_connections import UltraConnections

EXTERNAL_API_ROUTE = ["ultra", "model-cards", "external-api"]

ApiResponse = tuple[int, dict[str, Any]]


def dispatch_model_route(
    method: str,
    parts: list[str],
    query: Mapping[str, list[str]],
    body: Any,
    *,
    connections: UltraConnections,
    model_cards: ModelCards,
    profile_session: str,
    cloudru_check: Callable[..., dict[str, Any]] | None = None,
    catalog_access: Callable[[], Any] | None = None,
) -> ApiResponse | None:
    """Handle a model route, or return None for the server to continue routing."""
    family = parts[:2]
    if family == ["ultra", "connections"]:
        return _dispatch_connections(method, parts, query, body, connections)
    if family != ["ultra", "model-cards"]:
        return None
    if parts == EXTERNAL_API_ROUTE:
        return _dispatch_external_api(
            method, query, body, model_cards, profile_session, cloudru_check, catalog_access
        )
    return _dispatch_model_cards(method, parts, query, body, model_cards, cloudru_check)


def _dispatch_connections(
    method: str,
    parts: list[str],
    query: Mapping[str, list[str]],
    body: Any,
    connections: UltraConnections,
) -> ApiResponse | None:
    if parts == ["ultra", "connections"]:
        if method != "GET":
            raise ApiError(405, "method_not_allowed", "the connections catalog is read-only")
        return 200, connections.catalog()
    if parts == ["ultra", "connections", "selection"]:
        if method == "GET":
            role = _optional_query_text(query, "role") or "chat"
            return 200, {"selection": connections.selection(role)}
        if method == "POST":
            data = _require_object(body)
            return 200, {"selection": connections.select(data.get("role", "chat"), data.get("connection_id"))}
        raise ApiError(405, "method_not_allowed", "selection supports GET and POST")
    return None


def _dispatch_external_api(
    method: str,
    query: Mapping[str, list[str]],
    body: Any,
    model_cards: ModelCards,
    profile_session: str,
    cloudru_check: Callable[..., dict[str, Any]] | None,
    catalog_access: Callable[[], Any] | None,
) -> ApiResponse:
    from . import api_profiles

    if query:
        raise ApiError(400, "invalid_model_card_request", "Query parameters are not supported")
    if method == "GET":
        return 200, api_profiles.present(model_cards, model_cards.external_api(), profile_session)
    if method != "POST":
        raise ApiError(405, "method_not_allowed", "external-api supports GET and POST")

    fields = _require_object(body)
    if set(fields) == {"base_revision", "catalog_profile"}:
        if (cloudru_check is None or type(fields["catalog_profile"]) is not str
                or type(fields["base_revision"]) is not int):
            raise ApiError(403, "catalog_unavailable", "Catalog access is unavailable")
        return 200, cloudru_check(profile_id=fields["catalog_profile"], revision=fields["base_revision"])
    if set(fields) == {"base_revision", "api_profile", "catalog_draft"}:
        return 200, api_profiles.catalog(model_cards, fields, catalog_access)
    if set(fields) == {"select_api_profile"}:
        _, _, _, raw = model_cards._external_snapshot()
        api_profiles.require_access(raw, fields["select_api_profile"])
        state = model_cards.external_api()
    else:
        state = model_cards.save_external_api(fields)
    return 200, api_profiles.present(model_cards, state, profile_session)


def _dispatch_model_cards(
    method: str,
    parts: list[str],
    query: Mapping[str, list[str]],
    body: Any,
    model_cards: ModelCards,
    cloudru_check: Callable[..., dict[str, Any]] | None,
) -> ApiResponse | None:
    if parts == ["ultra", "model-cards"]:
        if method != "GET":
            raise ApiError(405, "method_not_allowed", "the model cards list is read-only")
        if query:
            raise ApiError(400, "invalid_model_card_request", "Query parameters are not supported")
        return 200, model_cards.catalog()
    if parts == ["ultra", "model-cards", "view"]:  # manual order and favourites
        if method != "POST":
            raise ApiError(405, "method_not_allowed", "the board arrangement is saved with POST")
        return 200, {"view": model_cards.save_view(_require_object(body))}
    if parts == ["ultra", "model-cards", "layout"]:  # pinned window position and stacking
        if method != "POST":
            raise ApiError(405, "method_not_allowed", "the window layout is saved with POST")
        return 200, {"view": model_cards.save_layout(_require_object(body))}
    if parts == ["ultra", "model-cards", "indication"]:
        if method != "POST":
            raise ApiError(405, "method_not_allowed", "indication settings require POST")
        if query:
            raise ApiError(400, "invalid_model_card_request", "Query parameters are not supported")
        return 200, {"indication": model_cards.save_indication(_require_object(body))}
    if len(parts) == 4 and parts[3] == "enabled":
        if method != "POST":
            raise ApiError(405, "method_not_allowed", "enabled requires POST")
        return 200, {"card": model_cards.set_enabled(parts[2], _require_object(body))}
    if len(parts) == 4 and parts[3] in {"settings", "check"}:
        if method != "POST":
            raise ApiError(405, "method_not_allowed", f"{parts[3]} requires POST")
        data = _require_object(body)
        if parts[3] == "settings":
            return 200, {"card": model_cards.save_settings(parts[2], data)}
        return _check_model(model_cards, parts[2], data, cloudru_check)
    return None


def _check_model(
    model_cards: ModelCards,
    model_id: str,
    data: dict[str, Any],
    cloudru_check: Callable[..., dict[str, Any]] | None,
) -> ApiResponse:
    if data:
        if set(data) != {"preview"} or type(data["preview"]) is not dict:
            raise ApiError(400, "invalid_model_card_request", "Expected one confirmed preview")
        checker = model_cards.checker
        if not hasattr(checker, "confirm"):
            raise CheckRefusedError("Provider unavailable")
        return 200, checker.confirm(model_cards, model_id, data["preview"])
    if hasattr(model_cards.checker, "confirm") and model_id != model_cards.EXTERNAL_MODEL_ID:
        # Only external preview-based probes have a legacy empty response.
        # Local targets must pass through run_check's existing refusal below.
        card = model_cards.card(model_id)
        if not card["is_local"]:
            checker = model_cards.checker
            return 200, {"outcome": "LIVE_CHECK_NOT_AUTHORIZED", "network_calls": 0,
                         "message": checker.reason or "Preview required", "card": card}
    if model_id == model_cards.EXTERNAL_MODEL_ID and cloudru_check is not None:
        return 200, cloudru_check()
    return 200, model_cards.run_check(model_id)
