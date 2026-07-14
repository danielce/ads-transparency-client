"""Integration tests for :class:`AsyncAdsTransparencyClient`.

Mirrors ``test_sync_client.py`` but with ``await`` semantics. All tests use
:class:`httpx.MockTransport` so they run fully offline.
"""

from __future__ import annotations

import asyncio
from urllib.parse import parse_qs

import httpx
import pytest

from ads_transparency_client import AsyncAdsTransparencyClient
from ads_transparency_client.exceptions import (
    AdsTransparencyError,
    CreativeNotFoundError,
    RegionNotSupportedError,
)
from ads_transparency_client.transport import AsyncHttpTransport

_SEARCH_SUGGESTIONS_RESPONSE = {
    "1": [
        {
            "1": {
                "1": "ACME Corp",
                "2": "adv-abc123",
                "4": {"2": {"2": 47}},
            },
        },
    ]
}

_ADVERTISER_LOOKUP_RESPONSE = {"1": [{"1": "adv-abc123", "12": "ACME Corp", "2": "cr-1"}]}

_CREATIVES_PAGE_1 = {
    "1": [{"2": f"cr-{i:03d}"} for i in range(100)],
    "2": "page-2-token",
}
_CREATIVES_PAGE_2 = {
    "1": [{"2": f"cr-{i:03d}"} for i in range(100, 150)],
    "2": None,
}


def _make_async_handler(
    *,
    suggestions: object = _SEARCH_SUGGESTIONS_RESPONSE,
    advertiser: object = _ADVERTISER_LOOKUP_RESPONSE,
    creatives_pages: tuple[object, ...] = (_CREATIVES_PAGE_1, _CREATIVES_PAGE_2),
) -> object:
    page_iter = iter(creatives_pages)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/":
            return httpx.Response(200)
        if "SearchSuggestions" in request.url.path:
            return httpx.Response(200, json=suggestions)
        if "SearchCreatives" in request.url.path:
            form = parse_qs(request.content.decode("utf-8"))
            freq = form.get("f.req", [""])[0]
            if '"13":' not in freq:
                return httpx.Response(200, json=advertiser)
            try:
                return httpx.Response(200, json=next(page_iter))
            except StopIteration:
                return httpx.Response(200, json={"1": [], "2": None})
        return httpx.Response(404)

    return handler


@pytest.fixture
async def client() -> AsyncAdsTransparencyClient:
    transport = AsyncHttpTransport(transport=httpx.MockTransport(_make_async_handler()))
    return AsyncAdsTransparencyClient(transport=transport)


class TestConstruction:
    async def test_default_region_anywhere(self, client: AsyncAdsTransparencyClient) -> None:
        assert client.region == "anywhere"

    async def test_async_context_manager(self) -> None:
        async with AsyncAdsTransparencyClient(
            transport=AsyncHttpTransport(transport=httpx.MockTransport(_make_async_handler()))
        ) as c:
            assert c.region == "anywhere"

    async def test_unknown_region_raises(self) -> None:
        with pytest.raises(RegionNotSupportedError):
            AsyncAdsTransparencyClient(region="ZZ")

    async def test_known_region_accepted(self) -> None:
        transport = AsyncHttpTransport(transport=httpx.MockTransport(_make_async_handler()))
        async with AsyncAdsTransparencyClient(region="PL", transport=transport) as c:
            assert c.region == "PL"


class TestSearchSuggestions:
    async def test_get_all_suggestions(self, client: AsyncAdsTransparencyClient) -> None:
        suggestions = await client.get_all_search_suggestions("acme")
        assert len(suggestions) == 1
        assert suggestions[0].advertiser.name == "ACME Corp"
        assert suggestions[0].advertiser.id == "adv-abc123"
        assert suggestions[0].ad_count == 47

    async def test_get_first_suggestion(self, client: AsyncAdsTransparencyClient) -> None:
        first = await client.get_first_search_suggestion("acme")
        assert first is not None
        assert first.advertiser.name == "ACME Corp"

    async def test_first_suggestion_none_when_empty(self) -> None:
        handler = _make_async_handler(suggestions={"1": []})
        transport = AsyncHttpTransport(transport=httpx.MockTransport(handler))
        async with AsyncAdsTransparencyClient(transport=transport) as c:
            assert await c.get_first_search_suggestion("xyz") is None

    async def test_empty_keyword_raises(self, client: AsyncAdsTransparencyClient) -> None:
        with pytest.raises(ValueError, match="keyword"):
            await client.get_all_search_suggestions("")


class TestAdvertiserByDomain:
    async def test_finds_advertiser(self, client: AsyncAdsTransparencyClient) -> None:
        advertiser = await client.get_advertiser_by_domain("acme.com")
        assert advertiser is not None
        assert advertiser.id == "adv-abc123"

    async def test_returns_none_when_no_match(self) -> None:
        handler = _make_async_handler(advertiser={"1": []})
        transport = AsyncHttpTransport(transport=httpx.MockTransport(handler))
        async with AsyncAdsTransparencyClient(transport=transport) as c:
            assert await c.get_advertiser_by_domain("nomatch.test") is None


class TestCreativeAdsByAdvertiser:
    async def test_default_count(self, client: AsyncAdsTransparencyClient) -> None:
        page = await client.get_creative_ads_by_advertiser("adv-abc123")
        assert len(page.creative_ids) == 40

    async def test_explicit_count(self, client: AsyncAdsTransparencyClient) -> None:
        page = await client.get_creative_ads_by_advertiser("adv-abc123", count=10)
        assert len(page.creative_ids) == 10

    async def test_paginates_when_count_exceeds_page_size(
        self, client: AsyncAdsTransparencyClient
    ) -> None:
        page = await client.get_creative_ads_by_advertiser("adv-abc123", count=150)
        assert len(page.creative_ids) == 150
        assert page.creative_ids[100] == "cr-100"

    async def test_zero_count_raises(self, client: AsyncAdsTransparencyClient) -> None:
        with pytest.raises(ValueError, match="positive"):
            await client.get_creative_ads_by_advertiser("x", count=0)


class TestIterCreativeAds:
    async def test_yields_all_ids(self, client: AsyncAdsTransparencyClient) -> None:
        ids = [cid async for cid in client.iter_creative_ads("adv-abc123")]
        assert len(ids) == 150

    async def test_lazy_first_id(self, client: AsyncAdsTransparencyClient) -> None:
        gen = client.iter_creative_ads("adv-abc123")
        first = await gen.__anext__()
        assert first == "cr-000"


class TestSearchCreativeAds:
    async def test_full_search(self, client: AsyncAdsTransparencyClient) -> None:
        result = await client.search_creative_ads("acme", count=5)
        assert result.advertiser.name == "ACME Corp"
        assert result.ad_count == 47
        assert len(result.creative_ids) == 5


_TEXT_AD_HTML = """
<html><body>
  <div aria-level="3">Limited Time Offer</div>
  <div data-highlight-id-inside="36">Buy now!</div>
</body></html>
"""


class TestCreativeBriefAndDetail:
    async def test_brief_extracts_link(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                return httpx.Response(200)
            return httpx.Response(200, text=_TEXT_AD_HTML)

        transport = AsyncHttpTransport(transport=httpx.MockTransport(handler))
        async with AsyncAdsTransparencyClient(transport=transport) as c:
            brief = await c.get_ad_creative_brief("adv-1", "cr-1")
            assert brief.advertiser_id == "adv-1"
            assert "advertiser/adv-1/creative/cr-1" in brief.link

    async def test_brief_returns_none_format_for_html(self) -> None:
        # Regression: previously fabricated TEXT format from URL extension.
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                return httpx.Response(200)
            return httpx.Response(200, text=_TEXT_AD_HTML)

        transport = AsyncHttpTransport(transport=httpx.MockTransport(handler))
        async with AsyncAdsTransparencyClient(transport=transport) as c:
            brief = await c.get_ad_creative_brief("adv-1", "cr-1")
        assert brief.format is None
        assert brief.last_shown is None

    async def test_brief_empty_response_raises(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                return httpx.Response(200)
            return httpx.Response(200, text="")

        transport = AsyncHttpTransport(transport=httpx.MockTransport(handler))
        async with AsyncAdsTransparencyClient(transport=transport) as c:
            with pytest.raises(CreativeNotFoundError):
                await c.get_ad_creative_brief("adv-1", "cr-1")

    async def test_detail_extracts_text_content(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                return httpx.Response(200)
            return httpx.Response(200, text=_TEXT_AD_HTML)

        transport = AsyncHttpTransport(transport=httpx.MockTransport(handler))
        async with AsyncAdsTransparencyClient(transport=transport) as c:
            detail = await c.get_ad_creative_detail("adv-1", "cr-1")
            assert detail.ad_title == "Limited Time Offer"
            assert detail.ad_body == "Buy now!"

    async def test_detail_extracts_image_url_from_html(self) -> None:
        # Regression: previously brief.link (permalink) was used as image_url.
        html_with_image = (
            '<html><body><img src="https://lh3.googleusercontent.com/creative.png"></body></html>'
        )

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                return httpx.Response(200)
            return httpx.Response(200, text=html_with_image)

        transport = AsyncHttpTransport(transport=httpx.MockTransport(handler))
        async with AsyncAdsTransparencyClient(transport=transport) as c:
            detail = await c.get_ad_creative_detail("adv-1", "cr-1")
        assert detail.image_url == "https://lh3.googleusercontent.com/creative.png"


class TestErrorPropagation:
    async def test_request_error_transparent(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/":
                return httpx.Response(200)
            return httpx.Response(500, text="oops")

        transport = AsyncHttpTransport(transport=httpx.MockTransport(handler))
        async with AsyncAdsTransparencyClient(transport=transport) as c:
            with pytest.raises(AdsTransparencyError):
                await c.get_all_search_suggestions("acme")


class TestConcurrency:
    async def test_concurrent_requests_init_cookies_once(self) -> None:
        # Regression: previously the async transport had no lock around
        # _ensure_cookies, so N concurrent first-requests would each fire
        # a GET "/" before any of them set the flag.
        cookie_init_count = 0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal cookie_init_count
            if request.url.path == "/":
                cookie_init_count += 1
                return httpx.Response(200)
            if "SearchSuggestions" in request.url.path:
                return httpx.Response(200, json={"1": []})
            return httpx.Response(404)

        transport = AsyncHttpTransport(transport=httpx.MockTransport(handler))
        async with AsyncAdsTransparencyClient(transport=transport) as c:
            await asyncio.gather(*(c.get_all_search_suggestions("acme") for _ in range(10)))
        assert cookie_init_count == 1
