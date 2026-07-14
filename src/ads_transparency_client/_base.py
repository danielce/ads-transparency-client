"""Business-logic helpers shared between sync and async clients.

Everything here is a pure function — no I/O, no globals. The sync and async
clients each own transport calls and feed the resulting ``dict`` payloads
into these helpers.
"""

from __future__ import annotations

import datetime
import urllib.parse
from typing import Any, TypeGuard

from .exceptions import ParseError
from .models import (
    AdCreativeBrief,
    AdFormat,
    AdSuggestion,
    Advertiser,
    CreativeListPage,
)

_PAYLOAD_TYPEGUARD_FAIL = "API payload was not a JSON object"


def _is_mapping(value: object) -> TypeGuard[dict[str, Any]]:
    return isinstance(value, dict)


def parse_search_suggestions(payload: object) -> list[AdSuggestion]:
    """Convert ``SearchSuggestions`` response into typed suggestions.

    The endpoint returns ``{"1": [<suggestion>, ...]}``. Each suggestion is
    ``{"1": {"1": <name>, "2": <id>, "4": {"2": {"2": <count>}}}, "2": {"1": <domain>}}``
    where ``"2"`` is only present for domain-driven suggestions.
    """
    if not _is_mapping(payload):
        raise ParseError(_PAYLOAD_TYPEGUARD_FAIL)

    raw_suggestions = payload.get("1", [])
    if not isinstance(raw_suggestions, list):
        raise ParseError("Expected list under response key '1'")

    suggestions: list[AdSuggestion] = []
    for raw in raw_suggestions:
        suggestion = _parse_single_suggestion(raw)
        if suggestion is not None:
            suggestions.append(suggestion)
    return suggestions


def _parse_single_suggestion(raw: object) -> AdSuggestion | None:
    if not _is_mapping(raw):
        return None
    inner = raw.get("1")
    if not _is_mapping(inner):
        return None
    name = inner.get("1")
    adv_id = inner.get("2")
    if not isinstance(name, str) or not isinstance(adv_id, str):
        return None

    domain_raw = raw.get("2")
    domain = domain_raw.get("1") if _is_mapping(domain_raw) else None
    ad_count_raw = _nested(inner, ("4", "2", "2"))
    ad_count = _coerce_int(ad_count_raw) if ad_count_raw is not None else 0

    return AdSuggestion(
        advertiser=Advertiser(id=adv_id, name=name),
        ad_count=ad_count,
        domain=domain if isinstance(domain, str) else None,
    )


def parse_advertiser(payload: object) -> Advertiser | None:
    """Extract the first advertiser from a ``SearchCreatives`` response.

    Used for domain lookups. The endpoint returns ``{"1": [<ad>, ...]}``
    where each ad is ``{"1": <id>, "12": <name>, ...}``.
    """
    if not _is_mapping(payload):
        raise ParseError(_PAYLOAD_TYPEGUARD_FAIL)

    ads = payload.get("1", [])
    if not isinstance(ads, list) or not ads:
        return None

    first = ads[0]
    if not _is_mapping(first):
        return None

    adv_id = first.get("1")
    name = first.get("12")
    if not isinstance(adv_id, str) or not isinstance(name, str):
        return None

    return Advertiser(id=adv_id, name=name)


def parse_creative_ids(payload: object) -> CreativeListPage:
    """Extract creative IDs and pagination token from ``SearchCreatives``.

    Each ad is ``{"2": <creative_id>, ...}``. The next-page token is ``"2"``
    at the top level (``None`` if there are no more pages).
    """
    if not _is_mapping(payload):
        raise ParseError(_PAYLOAD_TYPEGUARD_FAIL)

    ads = payload.get("1", [])
    if not isinstance(ads, list):
        raise ParseError("Expected list under response key '1'")

    creative_ids: list[str] = []
    for ad in ads:
        if _is_mapping(ad):
            creative_id = ad.get("2")
            if isinstance(creative_id, str):
                creative_ids.append(creative_id)

    next_token_raw = payload.get("2")
    next_token: str | None = None
    if isinstance(next_token_raw, str) and next_token_raw:
        next_token = next_token_raw

    return CreativeListPage(
        creative_ids=tuple(creative_ids),
        next_page_token=next_token,
    )


def parse_creative_brief(
    payload: object,
    *,
    advertiser_id: str,
    creative_id: str,
    link: str,
) -> AdCreativeBrief:
    """Build a :class:`AdCreativeBrief` from a per-creative metadata payload.

    The exact schema of the per-creative endpoint is reverse-engineered and
    subject to change. Returns ``None`` for ``format`` and ``last_shown``
    when the payload omits them — the caller should treat the brief as
    best-effort metadata and check before relying on those fields.

    Raises :class:`ParseError` only when the payload is not a JSON object
    (programmer error) or when an explicit ``format`` value cannot be mapped
    to a known :class:`AdFormat`.
    """
    if not _is_mapping(payload):
        err = "Creative metadata payload was not a JSON object"
        raise ParseError(err)

    format_raw = payload.get("4", payload.get("format"))
    ad_format: AdFormat | None = None
    if format_raw is not None:
        try:
            ad_format = AdFormat.from_int(_coerce_int(format_raw))
        except ValueError as exc:
            raise ParseError(str(exc)) from exc

    last_shown = _coerce_date(payload.get("5", payload.get("last_shown")))

    return AdCreativeBrief(
        advertiser_id=advertiser_id,
        creative_id=creative_id,
        format=ad_format,
        last_shown=last_shown,
        link=link,
    )


def normalize_domain(domain: str) -> str:
    """Normalize user-supplied domain/URL for the API request.

    Accepts ``"example.com"``, ``"https://example.com/path"``, ``"example.com:443"``.
    Returns the bare hostname (lowercased).
    """
    candidate = domain.strip()
    if not candidate:
        err = "domain must be a non-empty string"
        raise ValueError(err)

    if "://" not in candidate:
        candidate = f"https://{candidate}"

    parsed = urllib.parse.urlsplit(candidate)
    hostname = parsed.hostname
    if not hostname:
        err = f"Could not extract hostname from {domain!r}"
        raise ValueError(err)
    return hostname.lower()


def creative_permalink(advertiser_id: str, creative_id: str) -> str:
    """Build the canonical public permalink for a creative."""
    return f"/advertiser/{advertiser_id}/creative/{creative_id}"


# --------------------------------------------------------------------------- validators


MAX_COUNT_LIMIT = 10_000
"""Hard upper bound for ``count`` parameters — protects callers from accidental
loops that would page through millions of creatives."""


def validate_count(count: int) -> None:
    if count < 1:
        err = f"count must be a positive integer (got {count!r})"
        raise ValueError(err)
    if count > MAX_COUNT_LIMIT:
        err = f"count {count} exceeds hard limit of {MAX_COUNT_LIMIT}"
        raise ValueError(err)


def validate_advertiser_id(advertiser_id: str) -> None:
    if not advertiser_id or not advertiser_id.strip():
        err = "advertiser_id must be a non-empty string"
        raise ValueError(err)


def looks_like_json(text: str) -> bool:
    stripped = text.lstrip()
    return stripped.startswith(("{", "["))


# --------------------------------------------------------------------------- helpers


def _nested(mapping: dict[str, Any], path: tuple[str, ...]) -> object:
    """Walk a nested dict by keys; returns ``None`` on any miss."""
    current: object = mapping
    for key in path:
        if not _is_mapping(current):
            return None
        current = current.get(key)
    return current


def _coerce_int(value: object) -> int:
    """Coerce a JSON value into an int. Raises ``ParseError`` on garbage.

    Note: ``bool`` is a subclass of ``int`` so we accept it as-is (returns 0/1).
    """
    if isinstance(value, bool):  # must come before int (bool subclasses int)
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        stripped = value.strip()
        # isascii() first — isdigit() alone accepts Arabic-Indic digits etc.
        if stripped.isascii() and stripped.isdigit():
            return int(stripped)
    err = f"Expected an integer, got {type(value).__name__}: {value!r}"
    raise ParseError(err)


def _coerce_date(value: object) -> datetime.date | None:
    """Best-effort parse. Returns ``None`` when the value can't be parsed.

    We intentionally do NOT fall back to ``date.today()`` — returning a
    fabricated date would mislead callers into thinking the API actually
    returned ``last_shown`` information.
    """
    # Reject bool early — it's a subclass of int but never a real timestamp.
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    if isinstance(value, int):
        return _safe_fromtimestamp(value)
    if isinstance(value, str):
        return _parse_date_string(value)
    return None


def _safe_fromtimestamp(value: int) -> datetime.date | None:
    try:
        return datetime.date.fromtimestamp(value)
    except (OSError, ValueError, OverflowError):
        return None


def _parse_date_string(value: str) -> datetime.date | None:
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y"):
        try:
            return datetime.datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


__all__ = [
    "MAX_COUNT_LIMIT",
    "creative_permalink",
    "looks_like_json",
    "normalize_domain",
    "parse_advertiser",
    "parse_creative_brief",
    "parse_creative_ids",
    "parse_search_suggestions",
    "validate_advertiser_id",
    "validate_count",
]
