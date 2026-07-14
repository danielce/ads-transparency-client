"""Unit tests for ``ads_transparency_client.payload``."""

from __future__ import annotations

import json

import pytest

from ads_transparency_client.payload import (
    REQ_KEY,
    build_advertiser_lookup_payload,
    build_search_creatives_payload,
    build_search_suggestions_payload,
)


def _decode(form_data: dict[str, str]) -> dict[str, object]:
    assert set(form_data.keys()) == {REQ_KEY}
    decoded = json.loads(form_data[REQ_KEY])
    assert isinstance(decoded, dict)
    return decoded


class TestSearchSuggestionsPayload:
    def test_keyword_encoded_under_field_1(self) -> None:
        form = build_search_suggestions_payload("acme")
        decoded = _decode(form)
        assert decoded["1"] == "acme"
        assert decoded["2"] == 10
        assert decoded["3"] == 0

    def test_custom_limits(self) -> None:
        form = build_search_suggestions_payload("acme", limit=5, offset=20)
        decoded = _decode(form)
        assert decoded["2"] == 5
        assert decoded["3"] == 20


class TestSearchCreativesPayload:
    def test_basic_request_shape(self) -> None:
        form = build_search_creatives_payload(advertiser_id="abc123", limit=40)
        decoded = _decode(form)
        assert decoded["2"] == 40
        assert decoded["3"]["12"] == {"1": "", "2": True}
        assert decoded["3"]["13"] == {"1": ["abc123"]}
        assert decoded["7"] == {"1": 1}

    def test_page_token_omitted_when_none(self) -> None:
        form = build_search_creatives_payload(advertiser_id="x", limit=10)
        decoded = _decode(form)
        assert "4" not in decoded

    def test_page_token_present_when_provided(self) -> None:
        form = build_search_creatives_payload(advertiser_id="x", limit=10, page_token="next")
        decoded = _decode(form)
        assert decoded["4"] == "next"

    def test_region_codes_included(self) -> None:
        form = build_search_creatives_payload(advertiser_id="x", limit=10, region_codes=[2616])
        decoded = _decode(form)
        assert decoded["3"]["8"] == [2616]

    def test_region_codes_omitted_when_none(self) -> None:
        form = build_search_creatives_payload(advertiser_id="x", limit=10, region_codes=None)
        decoded = _decode(form)
        assert "8" not in decoded["3"]


class TestAdvertiserLookupPayload:
    def test_domain_in_content_filter(self) -> None:
        form = build_advertiser_lookup_payload("example.com")
        decoded = _decode(form)
        assert decoded["3"]["12"] == {"1": "example.com"}

    def test_custom_limit(self) -> None:
        form = build_advertiser_lookup_payload("example.com", limit=10)
        decoded = _decode(form)
        assert decoded["2"] == 10

    def test_no_page_token_for_lookup(self) -> None:
        form = build_advertiser_lookup_payload("example.com")
        decoded = _decode(form)
        assert "4" not in decoded


class TestReqKey:
    def test_value(self) -> None:
        assert REQ_KEY == "f.req"


@pytest.mark.parametrize(
    "advertiser_id",
    ["abc", "ERcKlor4uZA0TQ", "12345"],
)
def test_advertiser_id_round_trip(advertiser_id: str) -> None:
    form = build_search_creatives_payload(advertiser_id=advertiser_id, limit=5)
    decoded = _decode(form)
    assert decoded["3"]["13"]["1"] == [advertiser_id]
