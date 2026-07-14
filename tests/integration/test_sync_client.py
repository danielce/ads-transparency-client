"""Integration tests for :class:`AdsTransparencyClient`.

All tests use :class:`httpx.MockTransport` so they run fully offline.
Fixtures mimic the shape of real Google Ads Transparency responses.
"""

from __future__ import annotations

from urllib.parse import parse_qs

import httpx
import pytest

from ads_transparency_client import AdsTransparencyClient
from ads_transparency_client.exceptions import (
    AdsTransparencyError,
    CreativeNotFoundError,
    RegionNotSupportedError,
)
from ads_transparency_client.transport import HttpTransport

_SEARCH_SUGGESTIONS_RESPONSE = {
    "1": [
        {
            "1": {
                "1": "ACME Corp",
                "2": "adv-abc123",
                "4": {"2": {"2": 47}},
            },
        },
        {
            "1": {
                "1": "ACME Subsidiary",
                "2": "adv-def456",
            },
        },
    ]
}

_ADVERTISER_LOOKUP_RESPONSE = {
    "1": [
        {"1": "adv-abc123", "12": "ACME Corp", "2": "cr-1"},
        {"1": "adv-other", "12": "Other", "2": "cr-2"},
    ]
}

_CREATIVES_PAGE_1 = {
    "1": [{"2": f"cr-{i:03d}"} for i in range(100)],
    "2": "page-2-token",
}
_CREATIVES_PAGE_2 = {
    "1": [{"2": f"cr-{i:03d}"} for i in range(100, 150)],
    "2": None,
}


def _make_handler(
    *,
    suggestions: object = _SEARCH_SUGGESTIONS_RESPONSE,
    advertiser: object = _ADVERTISER_LOOKUP_RESPONSE,
    creatives_pages: tuple[object, ...] = (_CREATIVES_PAGE_1, _CREATIVES_PAGE_2),
) -> object:
    """Build a MockTransport handler that serves the canned responses."""
    page_iter = iter(creatives_pages)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/":
            return httpx.Response(200)
        if "SearchSuggestions" in request.url.path:
            return httpx.Response(200, json=suggestions)
        if "SearchCreatives" in request.url.path:
            # The body is URL-encoded form data; ``f.req`` carries the JSON.
            form = parse_qs(request.content.decode("utf-8"))
            freq = form.get("f.req", [""])[0]
            # Domain lookup omits the "13" (advertiser-ids) key entirely;
            # creative-listing requests include it. We branch on that.
            if '"13":' not in freq:
                return httpx.Response(200, json=advertiser)
            try:
                return httpx.Response(200, json=next(page_iter))
            except StopIteration:
                return httpx.Response(200, json={"1": [], "2": None})
        return httpx.Response(404)

    return handler


@pytest.fixture
def client() -> AdsTransparencyClient:
    transport = HttpTransport(transport=httpx.MockTransport(_make_handler()))
    return AdsTransparencyClient(transport=transport)


class TestConstruction:
    def test_default_region_anywhere(self, client: AdsTransparencyClient) -> None:
        assert client.region == "anywhere"

    def test_context_manager(self) -> None:
        with AdsTransparencyClient(
            transport=HttpTransport(transport=httpx.MockTransport(_make_handler()))
        ) as c:
            assert c.region == "anywhere"

    def test_unknown_region_raises(self) -> None:
        with pytest.raises(RegionNotSupportedError):
            AdsTransparencyClient(region="ZZ")

    def test_known_region_accepted(self) -> None:
        transport = HttpTransport(transport=httpx.MockTransport(_make_handler()))
        with AdsTransparencyClient(region="PL", transport=transport) as c:
            assert c.region == "PL"

    def test_close_idempotent(self, client: AdsTransparencyClient) -> None:
        client.close()
        client.close()


class TestSearchSuggestions:
    def test_get_all_suggestions(self, client: AdsTransparencyClient) -> None:
        suggestions = client.get_all_search_suggestions("acme")
        assert len(suggestions) == 2
        assert suggestions[0].advertiser.name == "ACME Corp"
        assert suggestions[0].advertiser.id == "adv-abc123"
        assert suggestions[0].ad_count == 47

    def test_get_first_suggestion(self, client: AdsTransparencyClient) -> None:
        first = client.get_first_search_suggestion("acme")
        assert first is not None
        assert first.advertiser.name == "ACME Corp"

    def test_empty_keyword_raises(self, client: AdsTransparencyClient) -> None:
        with pytest.raises(ValueError, match="keyword"):
            client.get_all_search_suggestions("")

    def test_whitespace_keyword_raises(self, client: AdsTransparencyClient) -> None:
        with pytest.raises(ValueError, match="keyword"):
            client.get_all_search_suggestions("   ")

    def test_no_suggestions_returns_empty_list(self) -> None:
        handler = _make_handler(suggestions={"1": []})
        transport = HttpTransport(transport=httpx.MockTransport(handler))
        with AdsTransparencyClient(transport=transport) as c:
            assert c.get_all_search_suggestions("xyz") == []

    def test_first_suggestion_returns_none_when_empty(self) -> None:
        handler = _make_handler(suggestions={"1": []})
        transport = HttpTransport(transport=httpx.MockTransport(handler))
        with AdsTransparencyClient(transport=transport) as c:
            assert c.get_first_search_suggestion("xyz") is None


class TestAdvertiserByDomain:
    def test_finds_advertiser(self, client: AdsTransparencyClient) -> None:
        advertiser = client.get_advertiser_by_domain("acme.com")
        assert advertiser is not None
        assert advertiser.id == "adv-abc123"
        assert advertiser.name == "ACME Corp"

    def test_normalizes_url(self, client: AdsTransparencyClient) -> None:
        advertiser = client.get_advertiser_by_domain("https://ACME.com/path")
        assert advertiser is not None
        assert advertiser.name == "ACME Corp"

    def test_returns_none_when_no_match(self) -> None:
        handler = _make_handler(advertiser={"1": []})
        transport = HttpTransport(transport=httpx.MockTransport(handler))
        with AdsTransparencyClient(transport=transport) as c:
            assert c.get_advertiser_by_domain("nomatch.test") is None

    def test_invalid_domain_raises(self, client: AdsTransparencyClient) -> None:
        with pytest.raises(ValueError, match="domain"):
            client.get_advertiser_by_domain("")

    def test_unparseable_domain_raises(self, client: AdsTransparencyClient) -> None:
        with pytest.raises(ValueError, match="hostname"):
            client.get_advertiser_by_domain(":::bad:::")


class TestCreativeAdsByAdvertiser:
    def test_default_count(self, client: AdsTransparencyClient) -> None:
        page = client.get_creative_ads_by_advertiser("adv-abc123")
        assert len(page.creative_ids) == 40
        assert page.creative_ids[0] == "cr-000"

    def test_explicit_count(self, client: AdsTransparencyClient) -> None:
        page = client.get_creative_ads_by_advertiser("adv-abc123", count=10)
        assert len(page.creative_ids) == 10

    def test_count_greater_than_page_size_paginates(self, client: AdsTransparencyClient) -> None:
        page = client.get_creative_ads_by_advertiser("adv-abc123", count=150)
        assert len(page.creative_ids) == 150
        # The first page yielded 100, the second 50 — the loop fetched both.
        assert page.creative_ids[0] == "cr-000"
        assert page.creative_ids[100] == "cr-100"

    def test_count_exactly_one_page_no_pagination(self, client: AdsTransparencyClient) -> None:
        # Boundary: count == MAX_PAGE_SIZE (100) — single page, no second fetch.
        page = client.get_creative_ads_by_advertiser("adv-abc123", count=100)
        assert len(page.creative_ids) == 100
        # First page has 100 IDs and a next-token, but we don't follow it
        # because we already have count items.
        assert page.creative_ids[0] == "cr-000"

    def test_count_one_over_page_size_triggers_second_fetch(
        self, client: AdsTransparencyClient
    ) -> None:
        # Boundary: count == MAX_PAGE_SIZE + 1 (101) — must fetch second page.
        page = client.get_creative_ads_by_advertiser("adv-abc123", count=101)
        assert len(page.creative_ids) == 101
        # First ID from page 1, last ID from page 2.
        assert page.creative_ids[0] == "cr-000"
        assert page.creative_ids[100] == "cr-100"

    def test_zero_count_raises(self, client: AdsTransparencyClient) -> None:
        with pytest.raises(ValueError, match="positive"):
            client.get_creative_ads_by_advertiser("x", count=0)

    def test_negative_count_raises(self, client: AdsTransparencyClient) -> None:
        with pytest.raises(ValueError, match="positive"):
            client.get_creative_ads_by_advertiser("x", count=-5)

    def test_huge_count_raises(self, client: AdsTransparencyClient) -> None:
        with pytest.raises(ValueError, match="exceeds"):
            client.get_creative_ads_by_advertiser("x", count=100_000)

    def test_count_at_hard_limit_accepted(self) -> None:
        # Boundary: 10_000 is allowed (hard cap). Use an empty-pages mock so
        # we don't actually fetch 10_000 creatives.
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                return httpx.Response(200)
            if "SearchCreatives" in request.url.path:
                return httpx.Response(200, json={"1": [], "2": None})
            return httpx.Response(404)

        transport = HttpTransport(transport=httpx.MockTransport(handler))
        with AdsTransparencyClient(transport=transport) as c:
            page = c.get_creative_ads_by_advertiser("adv-abc123", count=10_000)
        assert page.creative_ids == ()

    def test_count_one_over_hard_limit_rejected(self, client: AdsTransparencyClient) -> None:
        with pytest.raises(ValueError, match="exceeds"):
            client.get_creative_ads_by_advertiser("adv-abc123", count=10_001)

    def test_empty_advertiser_id_raises(self, client: AdsTransparencyClient) -> None:
        with pytest.raises(ValueError, match="advertiser_id"):
            client.get_creative_ads_by_advertiser("")


class TestIterCreativeAds:
    def test_yields_all_ids(self, client: AdsTransparencyClient) -> None:
        all_ids = list(client.iter_creative_ads("adv-abc123"))
        # Two pages: 100 + 50 = 150
        assert len(all_ids) == 150

    def test_lazy_iteration(self, client: AdsTransparencyClient) -> None:
        gen = client.iter_creative_ads("adv-abc123")
        first = next(gen)
        assert first == "cr-000"


class TestSearchCreativeAds:
    def test_full_search(self, client: AdsTransparencyClient) -> None:
        result = client.search_creative_ads("acme", count=5)
        assert result.advertiser.name == "ACME Corp"
        assert result.advertiser.id == "adv-abc123"
        assert result.ad_count == 47
        assert len(result.creative_ids) == 5

    def test_no_suggestions_returns_empty(self) -> None:
        handler = _make_handler(suggestions={"1": []})
        transport = HttpTransport(transport=httpx.MockTransport(handler))
        with AdsTransparencyClient(transport=transport) as c:
            result = c.search_creative_ads("xyz")
            assert result.advertiser is None
            assert result.ad_count == 0
            assert result.creative_ids == ()


class TestErrorPropagation:
    def test_request_error_transparent(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                return httpx.Response(200)
            return httpx.Response(500, text="internal error")

        transport = HttpTransport(transport=httpx.MockTransport(handler))
        with (
            AdsTransparencyClient(transport=transport) as c,
            pytest.raises(AdsTransparencyError),
        ):
            c.get_all_search_suggestions("acme")

    def test_500_not_retried_by_default(self) -> None:
        # 500 is intentionally NOT in the default retry set — it's usually
        # a permanent server error, not transient.
        call_count = 0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal call_count
            if request.url.path == "/":
                return httpx.Response(200)
            call_count += 1
            return httpx.Response(500, text="permanent error")

        transport = HttpTransport(transport=httpx.MockTransport(handler))
        with (
            AdsTransparencyClient(transport=transport) as c,
            pytest.raises(AdsTransparencyError),
        ):
            c.get_all_search_suggestions("acme")
        assert call_count == 1

    def test_502_retried_until_success(self) -> None:
        # 502 IS retried; verify we eventually succeed after a transient error.
        states = ["502", "502", "200"]

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                return httpx.Response(200)
            state = states.pop(0) if states else "200"
            if state == "200":
                return httpx.Response(200, json={"1": []})
            return httpx.Response(int(state), text="bad gateway")

        transport = HttpTransport(
            transport=httpx.MockTransport(handler), retries=3, retry_backoff_factor=0.0
        )
        with AdsTransparencyClient(transport=transport) as c:
            suggestions = c.get_all_search_suggestions("acme")
        assert suggestions == []


_TEXT_AD_HTML = """
<html><body>
  <div aria-level="3">Limited Time Offer</div>
  <div data-highlight-id-inside="36">Buy our product now!</div>
</body></html>
"""


class TestGetAdCreativeBriefAndDetail:
    def test_brief_uses_permalink_and_classifies_text(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                return httpx.Response(200)
            if request.url.path.startswith("/advertiser/"):
                return httpx.Response(200, text=_TEXT_AD_HTML)
            return httpx.Response(404)

        transport = HttpTransport(transport=httpx.MockTransport(handler))
        with AdsTransparencyClient(transport=transport) as c:
            brief = c.get_ad_creative_brief("adv-1", "cr-1")
            assert brief.advertiser_id == "adv-1"
            assert brief.creative_id == "cr-1"
            # The link is the resolved permalink URL.
            assert "advertiser/adv-1/creative/cr-1" in brief.link

    def test_brief_empty_response_raises(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                return httpx.Response(200)
            return httpx.Response(200, text="")

        transport = HttpTransport(transport=httpx.MockTransport(handler))
        with (
            AdsTransparencyClient(transport=transport) as c,
            pytest.raises(CreativeNotFoundError),
        ):
            c.get_ad_creative_brief("adv-1", "cr-1")

    def test_brief_empty_creative_id_raises(self, client: AdsTransparencyClient) -> None:
        with pytest.raises(ValueError, match="creative_id"):
            client.get_ad_creative_brief("adv-1", "")

    def test_detail_extracts_text_content(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                return httpx.Response(200)
            return httpx.Response(200, text=_TEXT_AD_HTML)

        transport = HttpTransport(transport=httpx.MockTransport(handler))
        with AdsTransparencyClient(transport=transport) as c:
            detail = c.get_ad_creative_detail("adv-1", "cr-1")
            # TEXT ads extract title and body from HTML.
            assert detail.ad_title == "Limited Time Offer"
            assert detail.ad_body == "Buy our product now!"

    def test_detail_extracts_image_url_from_html(self) -> None:
        # Regression: previously brief.link (the permalink) was incorrectly
        # used as image_url. We now extract the actual <img src> from HTML.
        html_with_image = """
        <html><body>
          <div aria-level="3">Ad title</div>
          <div data-highlight-id-inside="36">Ad body</div>
          <img src="https://lh3.googleusercontent.com/creative.png">
        </body></html>
        """

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                return httpx.Response(200)
            return httpx.Response(200, text=html_with_image)

        transport = HttpTransport(transport=httpx.MockTransport(handler))
        with AdsTransparencyClient(transport=transport) as c:
            detail = c.get_ad_creative_detail("adv-1", "cr-1")
        assert detail.image_url == "https://lh3.googleusercontent.com/creative.png"
        # Permalink should NOT leak into image_url.
        assert "advertiser/adv-1/creative/cr-1" not in detail.image_url

    def test_detail_extracts_video_url_from_html(self) -> None:
        html_with_video = """
        <html><body>
          <div aria-level="3">Ad title</div>
          <script>var x = "<![CDATA[https://r1.googlevideo.com/v.mp4?sig=abc]]>";</script>
        </body></html>
        """

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                return httpx.Response(200)
            return httpx.Response(200, text=html_with_video)

        transport = HttpTransport(transport=httpx.MockTransport(handler))
        with AdsTransparencyClient(transport=transport) as c:
            detail = c.get_ad_creative_detail("adv-1", "cr-1")
        assert "googlevideo.com" in detail.video_url
        assert "v.mp4" in detail.video_url

    def test_detail_fetches_permalink_only_once(self) -> None:
        # Regression: previously get_ad_creative_detail called
        # get_ad_creative_brief internally, then re-fetched the same URL
        # for content extraction. Both methods now share one fetch.
        fetch_count = 0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal fetch_count
            if request.url.path == "/":
                return httpx.Response(200)
            if request.url.path.startswith("/advertiser/"):
                fetch_count += 1
                return httpx.Response(200, text=_TEXT_AD_HTML)
            return httpx.Response(404)

        transport = HttpTransport(transport=httpx.MockTransport(handler))
        with AdsTransparencyClient(transport=transport) as c:
            c.get_ad_creative_detail("adv-1", "cr-1")
        assert fetch_count == 1
