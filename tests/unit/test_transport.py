"""Unit tests for ``ads_transparency_client.transport`` and ``_base``."""

from __future__ import annotations

import datetime

import httpx
import pytest

from ads_transparency_client._base import (
    MAX_COUNT_LIMIT,
    _coerce_date,
    _coerce_int,
    creative_permalink,
    looks_like_json,
    normalize_domain,
    parse_advertiser,
    parse_creative_brief,
    parse_creative_ids,
    parse_search_suggestions,
    validate_advertiser_id,
    validate_count,
)
from ads_transparency_client.exceptions import (
    AuthenticationError,
    ParseError,
    RateLimitError,
    RegionNotSupportedError,
    RequestError,
)
from ads_transparency_client.models import AdFormat
from ads_transparency_client.regions import REGISTRY
from ads_transparency_client.transport import (
    HttpTransport,
    _merge_headers,
    _parse_retry_after,
    _truncate,
)

# --------------------------------------------------------------------- _base


class TestParseSearchSuggestions:
    def test_parses_typical_payload(self) -> None:
        payload = {
            "1": [
                {"1": {"1": "ACME", "2": "abc123", "4": {"2": {"2": 42}}}},
                {"1": {"1": "Other", "2": "def456"}},
            ]
        }
        suggestions = parse_search_suggestions(payload)
        assert len(suggestions) == 2
        assert (
            suggestions[0].advertiser == ("ACME", "abc123")
            or suggestions[0].advertiser.id == "abc123"
        )
        assert suggestions[0].advertiser.name == "ACME"
        assert suggestions[0].ad_count == 42
        assert suggestions[1].ad_count == 0

    def test_handles_domain_suggestion(self) -> None:
        payload = {"1": [{"1": {"1": "name", "2": "id"}, "2": {"1": "example.com"}}]}
        suggestions = parse_search_suggestions(payload)
        assert len(suggestions) == 1
        assert suggestions[0].domain == "example.com"

    def test_empty_list(self) -> None:
        assert parse_search_suggestions({"1": []}) == []

    def test_skips_malformed_entries(self) -> None:
        payload = {"1": [{"1": {"1": "ok", "2": "id"}}, {"weird": True}, "not a dict"]}
        suggestions = parse_search_suggestions(payload)
        assert len(suggestions) == 1

    def test_non_dict_payload_raises(self) -> None:
        with pytest.raises(ParseError):
            parse_search_suggestions([1, 2, 3])

    def test_non_list_under_key_1_raises(self) -> None:
        with pytest.raises(ParseError, match="Expected list"):
            parse_search_suggestions({"1": "not a list"})


class TestParseAdvertiser:
    def test_parses_first_ad(self) -> None:
        payload = {"1": [{"1": "adv-1", "12": "ACME"}, {"1": "adv-2", "12": "Other"}]}
        advertiser = parse_advertiser(payload)
        assert advertiser is not None
        assert advertiser.id == "adv-1"
        assert advertiser.name == "ACME"

    def test_returns_none_when_no_ads(self) -> None:
        assert parse_advertiser({"1": []}) is None

    def test_returns_none_when_missing_keys(self) -> None:
        assert parse_advertiser({"1": [{"1": "id-only"}]}) is None

    def test_non_dict_payload_raises(self) -> None:
        with pytest.raises(ParseError):
            parse_advertiser("string")


class TestParseCreativeIds:
    def test_parses_creative_ids(self) -> None:
        payload = {"1": [{"2": "cr1"}, {"2": "cr2"}, {"2": "cr3"}], "2": "next-token"}
        page = parse_creative_ids(payload)
        assert page.creative_ids == ("cr1", "cr2", "cr3")
        assert page.next_page_token == "next-token"

    def test_no_next_page(self) -> None:
        payload = {"1": [{"2": "cr1"}]}
        page = parse_creative_ids(payload)
        assert page.next_page_token is None

    def test_empty_next_page_string_treated_as_none(self) -> None:
        payload = {"1": [{"2": "cr1"}], "2": ""}
        page = parse_creative_ids(payload)
        assert page.next_page_token is None

    def test_skips_ads_without_creative_id(self) -> None:
        payload = {"1": [{"2": "cr1"}, {"other": "field"}, {"2": "cr2"}]}
        page = parse_creative_ids(payload)
        assert page.creative_ids == ("cr1", "cr2")

    def test_non_list_ads_raises(self) -> None:
        with pytest.raises(ParseError):
            parse_creative_ids({"1": "not a list"})


class TestParseCreativeBrief:
    def test_uses_explicit_format_when_present(self) -> None:
        brief = parse_creative_brief(
            {"4": 3},
            advertiser_id="adv",
            creative_id="cr",
            link="https://example.com/v",
        )
        assert brief.format is AdFormat.VIDEO
        assert brief.advertiser_id == "adv"
        assert brief.creative_id == "cr"

    def test_returns_none_format_when_payload_empty(self) -> None:
        brief = parse_creative_brief(
            {},
            advertiser_id="adv",
            creative_id="cr",
            link="https://example.com/ad.png",
        )
        assert brief.format is None
        assert brief.last_shown is None

    def test_parses_iso_date(self) -> None:
        brief = parse_creative_brief(
            {"5": "2024-06-15"},
            advertiser_id="adv",
            creative_id="cr",
            link="",
        )
        assert brief.last_shown == datetime.date(2024, 6, 15)

    def test_invalid_format_raises_parse_error(self) -> None:
        with pytest.raises(ParseError):
            parse_creative_brief(
                {"4": 999},
                advertiser_id="adv",
                creative_id="cr",
                link="x",
            )

    def test_non_dict_raises(self) -> None:
        with pytest.raises(ParseError):
            parse_creative_brief(
                "string",
                advertiser_id="adv",
                creative_id="cr",
                link="x",
            )


class TestNormalizeDomain:
    def test_bare_domain(self) -> None:
        assert normalize_domain("Example.COM") == "example.com"

    def test_url_with_path(self) -> None:
        assert normalize_domain("https://example.com/some/path") == "example.com"

    def test_url_with_port(self) -> None:
        assert normalize_domain("http://example.com:8080/") == "example.com"

    def test_strips_whitespace(self) -> None:
        assert normalize_domain("  example.com  ") == "example.com"

    def test_empty_raises(self) -> None:
        with pytest.raises(ValueError, match="domain"):
            normalize_domain("")

    def test_unparseable_raises(self) -> None:
        with pytest.raises(ValueError, match="hostname"):
            normalize_domain(":::not-a-domain:::")


class TestCreativePermalink:
    def test_path_format(self) -> None:
        link = creative_permalink("adv-1", "cr-2")
        assert link == "/advertiser/adv-1/creative/cr-2"


# ------------------------------------------------------------------ transport


def _build_client_with_handler(
    handler: object,
    *,
    region: str = "anywhere",
) -> httpx.Client:
    """Helper kept for future tests that need a raw httpx.Client."""
    transport = httpx.MockTransport(handler)  # type: ignore[arg-type]
    return httpx.Client(transport=transport, base_url="https://example.test")


class TestHttpTransport:
    def test_context_manager_closes_client(self) -> None:
        with HttpTransport() as transport:
            assert transport is not None

    def test_validates_unknown_region_in_registry(self) -> None:
        with pytest.raises(RegionNotSupportedError):
            REGISTRY.get("XX")

    def test_post_raises_on_429(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(429, headers={"retry-after": "30"})

        # retries=0 so we don't sleep through the 30s Retry-After.
        with HttpTransport(transport=httpx.MockTransport(handler), retries=0) as transport:
            # Skip cookie bootstrap so we test the post directly.
            transport._cookies_initialised = True
            with pytest.raises(RateLimitError) as exc_info:
                transport.post("/x", data={"k": "v"})
            assert exc_info.value.retry_after == 30.0

    def test_post_raises_on_403(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(403)

        with HttpTransport(transport=httpx.MockTransport(handler)) as transport:
            transport._cookies_initialised = True
            with pytest.raises(AuthenticationError):
                transport.post("/x", data={"k": "v"})

    def test_post_raises_on_500(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(500, text="boom")

        with HttpTransport(transport=httpx.MockTransport(handler)) as transport:
            transport._cookies_initialised = True
            with pytest.raises(RequestError) as exc_info:
                transport.post("/x", data={"k": "v"})
            assert exc_info.value.status_code == 500

    def test_lazy_cookie_init_hits_root_first(self) -> None:
        calls: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            calls.append(request.url.path)
            if request.url.path == "/":
                return httpx.Response(200)
            return httpx.Response(200, json={"ok": True})

        with HttpTransport(
            transport=httpx.MockTransport(handler),
            region="PL",
        ) as transport:
            response = transport.post("/api/x", data={"k": "v"})
            assert response.json() == {"ok": True}

        # The bootstrap GET / should have fired before the POST.
        assert calls[0] == "/"
        assert "/api/x" in calls
        # Bootstrap only fires once.
        assert calls.count("/") == 1

    def test_anywhere_omits_region_param(self) -> None:
        seen_params: dict[str, str] = {}

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                seen_params.update(request.url.params)
            return httpx.Response(200)

        with HttpTransport(
            transport=httpx.MockTransport(handler),
            region="anywhere",
        ) as transport:
            transport.post("/api/x", data={"k": "v"})

        # No region query param when region=anywhere.
        assert "region" not in seen_params

    def test_region_passes_region_param(self) -> None:
        seen_params: dict[str, str] = {}

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                seen_params.update(request.url.params)
            return httpx.Response(200)

        with HttpTransport(
            transport=httpx.MockTransport(handler),
            region="PL",
        ) as transport:
            transport.post("/api/x", data={"k": "v"})

        assert seen_params.get("region") == "PL"

    def test_close_is_idempotent(self) -> None:
        transport = HttpTransport()
        transport.close()
        transport.close()  # no error

    def test_cookie_bootstrap_failure_raises(self) -> None:
        # Regression: previously we marked _cookies_initialised=True even on
        # a 4xx/5xx response, so subsequent requests failed with cryptic 403.
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                return httpx.Response(403, text="bot check")
            return httpx.Response(200)

        with (
            HttpTransport(transport=httpx.MockTransport(handler)) as transport,
            pytest.raises(RequestError, match="cookie bootstrap") as exc_info,
        ):
            transport.post("/api/x", data={"k": "v"})
        assert exc_info.value.status_code == 403
        assert transport._cookies_initialised is False


# ------------------------------------------------------------- transport helpers


class TestParseRetryAfter:
    def test_none_returns_none(self) -> None:
        assert _parse_retry_after(None) is None

    def test_empty_string_returns_none(self) -> None:
        assert _parse_retry_after("") is None

    def test_numeric_seconds(self) -> None:
        assert _parse_retry_after("120") == 120.0

    def test_decimal_seconds(self) -> None:
        assert _parse_retry_after("1.5") == 1.5

    def test_negative_seconds_clamped_to_zero(self) -> None:
        # Defensive — RFC says servers shouldn't send negative values.
        assert _parse_retry_after("-5") == 0.0

    def test_http_date_future(self) -> None:
        # A date 2 minutes in the future.
        future = datetime.datetime.now(datetime.UTC) + datetime.timedelta(seconds=120)
        http_date = future.strftime("%a, %d %b %Y %H:%M:%S GMT")
        delta = _parse_retry_after(http_date)
        assert delta is not None
        assert 60 <= delta <= 130  # tolerate scheduling jitter

    def test_http_date_past_clamped_to_zero(self) -> None:
        # A date in the past — already expired.
        past = "Mon, 01 Jan 2000 00:00:00 GMT"
        assert _parse_retry_after(past) == 0.0

    def test_garbage_returns_none(self) -> None:
        assert _parse_retry_after("not-a-date") is None


class TestMergeHeaders:
    def test_drops_authority_for_http1(self) -> None:
        merged = _merge_headers(None, http2=False)
        assert "authority" not in merged
        # Other defaults remain.
        assert "user-agent" in merged

    def test_keeps_authority_for_http2(self) -> None:
        merged = _merge_headers(None, http2=True)
        assert merged["authority"] == "adstransparency.google.com"

    def test_caller_overrides_win(self) -> None:
        merged = _merge_headers({"user-agent": "custom/1.0"}, http2=False)
        assert merged["user-agent"] == "custom/1.0"


class TestTruncate:
    def test_short_text_unchanged(self) -> None:
        assert _truncate("hello") == "hello"

    def test_long_text_gets_ellipsis(self) -> None:
        text = "x" * 300
        result = _truncate(text, limit=50)
        assert result.endswith("…")
        assert len(result) == 51  # 50 chars + ellipsis

    def test_default_limit(self) -> None:
        text = "x" * 300
        result = _truncate(text)
        assert result.endswith("…")


# --------------------------------------------------------------- coerce helpers


class TestCoerceInt:
    def test_int_passthrough(self) -> None:
        assert _coerce_int(42) == 42

    def test_float_truncates(self) -> None:
        assert _coerce_int(3.9) == 3

    def test_str_numeric(self) -> None:
        assert _coerce_int("47") == 47

    def test_str_with_whitespace(self) -> None:
        assert _coerce_int("  47 ") == 47

    def test_none_raises_parse_error(self) -> None:
        with pytest.raises(ParseError):
            _coerce_int(None)

    def test_garbage_string_raises_parse_error(self) -> None:
        with pytest.raises(ParseError):
            _coerce_int("not-a-number")

    def test_rejects_non_ascii_digits(self) -> None:
        # Regression: str.isdigit() returns True for Arabic-Indic digits
        # (e.g. ١٢٣), which would silently parse as 123.
        with pytest.raises(ParseError):
            _coerce_int("١٢٣")

    def test_bool_passes_through_as_zero_or_one(self) -> None:
        # Bools are ints in Python; we don't reject them, just convert.
        assert _coerce_int(value=True) == 1
        assert _coerce_int(value=False) == 0


class TestCoerceDate:
    def test_none_returns_none(self) -> None:
        assert _coerce_date(None) is None

    def test_iso_string(self) -> None:
        assert _coerce_date("2024-06-15") == datetime.date(2024, 6, 15)

    def test_date_passthrough(self) -> None:
        d = datetime.date(2024, 1, 1)
        assert _coerce_date(d) == d

    def test_datetime_extracts_date(self) -> None:
        dt = datetime.datetime(2024, 6, 15, 12, 30)
        assert _coerce_date(dt) == datetime.date(2024, 6, 15)

    def test_garbage_returns_none(self) -> None:
        # Regression: previously fell back to date.today(), which lied to callers.
        assert _coerce_date("not-a-date") is None

    def test_overflowing_int_returns_none(self) -> None:
        # Far-future epoch that overflows date.fromtimestamp.
        assert _coerce_date(10_000_000_000_000_000_000) is None

    def test_bool_returns_none(self) -> None:
        assert _coerce_date(value=True) is None


# ------------------------------------------------------------------- validators


class TestValidateCount:
    def test_zero_rejected(self) -> None:
        with pytest.raises(ValueError, match="positive"):
            validate_count(0)

    def test_negative_rejected(self) -> None:
        with pytest.raises(ValueError, match="positive"):
            validate_count(-1)

    def test_boundary_limit_accepted(self) -> None:
        # The exact limit is allowed.
        validate_count(MAX_COUNT_LIMIT)

    def test_one_over_limit_rejected(self) -> None:
        with pytest.raises(ValueError, match="exceeds"):
            validate_count(MAX_COUNT_LIMIT + 1)


class TestValidateAdvertiserId:
    def test_empty_rejected(self) -> None:
        with pytest.raises(ValueError, match="advertiser_id"):
            validate_advertiser_id("")

    def test_whitespace_rejected(self) -> None:
        with pytest.raises(ValueError, match="advertiser_id"):
            validate_advertiser_id("   ")

    def test_valid_string_accepted(self) -> None:
        validate_advertiser_id("adv-abc1234567890")


class TestLooksLikeJson:
    def test_object(self) -> None:
        assert looks_like_json('{"a": 1}') is True

    def test_array(self) -> None:
        assert looks_like_json("[1, 2]") is True

    def test_html(self) -> None:
        assert looks_like_json("<html>") is False

    def test_whitespace_then_object(self) -> None:
        assert looks_like_json('  {"a": 1}') is True
