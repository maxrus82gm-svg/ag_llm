"""Shared request validation and typed errors for the local API."""

from __future__ import annotations

from typing import Any, Mapping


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


def _require_object(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ApiError(400, "invalid_body", "request body must be a JSON object")
    return value


def _optional_query_text(query: Mapping[str, list[str]], key: str) -> str | None:
    values = query.get(key)
    if values is None:
        return None
    if len(values) != 1 or not values[0].strip():
        raise ApiError(400, "invalid_query", f"{key} must appear once and be non-empty")
    return values[0].strip()
