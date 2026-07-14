"""Opaque API request payloads.

The Ads Transparency Center RPC endpoint uses stringified numeric JSON keys
(``"1"``, ``"2"``, ``"12"`` …). Wrapping them in ``TypedDict`` with renamed
fields would lose ergonomics; instead, this module exposes small, typed
helpers that build the ``{f.req: <json>}`` form-data dict directly.

Every helper returns a ready-to-send ``dict[str, str]`` — the encoded JSON
preserves the original numeric-key shape that Google's RPC service expects.
"""

from __future__ import annotations

import json
from typing import Any, Final

REQ_KEY: Final[str] = "f.req"
"""Form-data key under which Google expects the JSON-encoded RPC body."""

_AUTH_USER_ZERO: Final[dict[str, str]] = {"authuser": "0"}
_AUTH_USER_EMPTY: Final[dict[str, str]] = {"authuser": ""}


def _wrap(body: dict[str, Any]) -> dict[str, str]:
    """Encode a typed body dict into the ``{f.req: <json>}`` form data."""
    encoded = json.dumps(body, separators=(",", ":"))
    return {REQ_KEY: encoded}


def build_search_suggestions_payload(
    keyword: str, *, limit: int = 10, offset: int = 0
) -> dict[str, str]:
    """Body of the ``SearchSuggestions`` RPC.

    Encodes to ``{"1": <keyword>, "2": <limit>, "3": <offset>}``.
    """
    return _wrap({"1": keyword, "2": limit, "3": offset})


def build_search_creatives_payload(
    *,
    advertiser_id: str,
    limit: int,
    region_codes: list[int] | None = None,
    page_token: str | None = None,
) -> dict[str, str]:
    """Body of the ``SearchCreatives`` RPC for an advertiser lookup.

    Encodes to ``{"2": <limit>, "3": {"12": ..., "13": ...}, "7": {"1": 1}}``
    plus ``"4": <token>`` when ``page_token`` is truthy and ``"3"."8": [...]``
    when ``region_codes`` is non-empty.
    """
    filters: dict[str, Any] = {
        "12": {"1": "", "2": True},
        "13": {"1": [advertiser_id]},
    }
    if region_codes:
        filters["8"] = list(region_codes)

    body: dict[str, Any] = {
        "2": limit,
        "3": filters,
        "7": {"1": 1},
    }
    if page_token:
        body["4"] = page_token
    return _wrap(body)


def build_advertiser_lookup_payload(domain: str, *, limit: int = 40) -> dict[str, str]:
    """Body of the ``SearchCreatives`` RPC for a domain-based advertiser lookup.

    Encodes to ``{"2": <limit>, "3": {"12": {"1": <domain>}}}``.
    """
    return _wrap(
        {
            "2": limit,
            "3": {"12": {"1": domain}},
        }
    )


def auth_user_zero() -> dict[str, str]:
    """Query-string params for endpoints that expect ``authuser=0``."""
    return dict(_AUTH_USER_ZERO)


def auth_user_empty() -> dict[str, str]:
    """Query-string params for endpoints that expect ``authuser=`` (empty)."""
    return dict(_AUTH_USER_EMPTY)


__all__ = [
    "REQ_KEY",
    "auth_user_empty",
    "auth_user_zero",
    "build_advertiser_lookup_payload",
    "build_search_creatives_payload",
    "build_search_suggestions_payload",
]
