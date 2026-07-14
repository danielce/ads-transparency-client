"""Synchronous client for the Ads Transparency Center."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from types import TracebackType
from typing import TYPE_CHECKING, Self

import httpx

from ._base import (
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
from .constants import (
    BASE_URL,
    DEFAULT_RETRIES,
    DEFAULT_RETRY_BACKOFF_FACTOR,
    MAX_PAGE_SIZE,
    SEARCH_CREATIVES_ENDPOINT,
    SEARCH_SUGGESTIONS_ENDPOINT,
)
from .exceptions import CreativeNotFoundError
from .models import (
    AdCreativeBrief,
    AdCreativeDetail,
    AdSuggestion,
    Advertiser,
    CreativeListPage,
    CreativeSearchResult,
)
from .parsers import extract_image_url, extract_video_link, parse_ad_content
from .payload import (
    auth_user_empty,
    auth_user_zero,
    build_advertiser_lookup_payload,
    build_search_creatives_payload,
    build_search_suggestions_payload,
)
from .regions import ANYWHERE, REGISTRY
from .transport import HttpTransport

if TYPE_CHECKING:
    from .models import Region


class AdsTransparencyClient:
    """Synchronous client for Google's Ads Transparency Center.

    Example:
        ```python
        with AdsTransparencyClient(region="PL") as client:
            advertiser = client.get_advertiser_by_domain("example.com")
            if advertiser:
                for creative_id in client.iter_creative_ads(advertiser.id):
                    detail = client.get_ad_creative_detail(advertiser.id, creative_id)
                    print(detail.ad_title)
        ```
    """

    def __init__(
        self,
        *,
        region: str = ANYWHERE,
        proxy: str | None = None,
        timeout: float | httpx.Timeout | None = None,
        retries: int = DEFAULT_RETRIES,
        retry_backoff_factor: float = DEFAULT_RETRY_BACKOFF_FACTOR,
        http2: bool = False,
        headers: Mapping[str, str] | None = None,
        user_agent: str | None = None,
        base_url: str = BASE_URL,
        transport: HttpTransport | None = None,
    ) -> None:
        # RegionNotSupportedError propagates from REGISTRY.get() for unknown codes.
        self._region = region
        self._region_resolved: Region | None = REGISTRY.get(region) if region != ANYWHERE else None

        if transport is not None:
            self._transport = transport
        else:
            merged_headers: dict[str, str] = dict(headers) if headers else {}
            if user_agent:
                merged_headers["user-agent"] = user_agent
            self._transport = HttpTransport(
                base_url=base_url,
                region=region,
                headers=merged_headers or None,
                proxy=proxy,
                timeout=timeout,
                retries=retries,
                retry_backoff_factor=retry_backoff_factor,
                http2=http2,
            )

    # ------------------------------------------------------------- properties

    @property
    def region(self) -> str:
        """Region code passed at construction (``"anywhere"`` if unfiltered)."""
        return self._region

    # -------------------------------------------------------------- lifecycle

    def close(self) -> None:
        """Close the underlying HTTP transport. Idempotent."""
        self._transport.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    # ------------------------------------------------------------ public API

    def get_all_search_suggestions(self, keyword: str) -> list[AdSuggestion]:
        """Fetch every search suggestion for ``keyword``."""
        if not keyword or not keyword.strip():
            err = "keyword must be a non-empty string"
            raise ValueError(err)

        form = build_search_suggestions_payload(keyword.strip())
        response = self._transport.post(
            SEARCH_SUGGESTIONS_ENDPOINT,
            params=auth_user_zero(),
            data=form,
        )
        return parse_search_suggestions(response.json())

    def get_first_search_suggestion(self, keyword: str) -> AdSuggestion | None:
        """Return the first suggestion for ``keyword``, or ``None`` if none."""
        suggestions = self.get_all_search_suggestions(keyword)
        return suggestions[0] if suggestions else None

    def get_advertiser_by_domain(self, domain: str) -> Advertiser | None:
        """Look up an advertiser by domain or URL. Returns ``None`` if no match."""
        normalized = normalize_domain(domain)
        form = build_advertiser_lookup_payload(normalized)
        response = self._transport.post(
            SEARCH_CREATIVES_ENDPOINT,
            params=auth_user_empty(),
            data=form,
        )
        return parse_advertiser(response.json())

    def get_creative_ads_by_advertiser(
        self,
        advertiser_id: str,
        *,
        count: int = 40,
    ) -> CreativeListPage:
        """Fetch up to ``count`` creative IDs for ``advertiser_id``.

        Iterates internally to honor counts larger than ``MAX_PAGE_SIZE``.
        """
        validate_count(count)
        validate_advertiser_id(advertiser_id)

        region_codes: list[int] | None = (
            [self._region_resolved.numeric_id] if self._region_resolved else None
        )

        results: list[str] = []
        next_token: str | None = None
        while len(results) < count:
            page_size = min(MAX_PAGE_SIZE, count - len(results))
            form = build_search_creatives_payload(
                advertiser_id=advertiser_id,
                limit=page_size,
                region_codes=region_codes,
                page_token=next_token,
            )
            response = self._transport.post(
                SEARCH_CREATIVES_ENDPOINT,
                params=auth_user_empty(),
                data=form,
            )
            page = parse_creative_ids(response.json())
            results.extend(page.creative_ids)

            if not page.next_page_token:
                break
            next_token = page.next_page_token

        return CreativeListPage(
            creative_ids=tuple(results[:count]),
            next_page_token=next_token if len(results) >= count else None,
        )

    def iter_creative_ads(self, advertiser_id: str) -> Iterator[str]:
        """Lazily yield every creative ID for ``advertiser_id`` (paginated)."""
        validate_advertiser_id(advertiser_id)
        region_codes: list[int] | None = (
            [self._region_resolved.numeric_id] if self._region_resolved else None
        )
        next_token: str | None = None
        while True:
            form = build_search_creatives_payload(
                advertiser_id=advertiser_id,
                limit=MAX_PAGE_SIZE,
                region_codes=region_codes,
                page_token=next_token,
            )
            response = self._transport.post(
                SEARCH_CREATIVES_ENDPOINT,
                params=auth_user_empty(),
                data=form,
            )
            page = parse_creative_ids(response.json())
            yield from page.creative_ids
            if not page.next_page_token:
                break
            next_token = page.next_page_token

    def search_creative_ads(
        self,
        keyword: str,
        *,
        count: int = 40,
    ) -> CreativeSearchResult:
        """Search creatives by ``keyword``.

        Resolves the keyword to the most relevant advertiser suggestion and
        returns its creatives. ``advertiser`` is ``None`` when the keyword
        produced zero suggestions — callers should check before dereferencing.
        """
        validate_count(count)
        suggestion = self.get_first_search_suggestion(keyword)
        if suggestion is None:
            return CreativeSearchResult(
                advertiser=None,
                ad_count=0,
                creative_ids=(),
            )

        creative_ids: tuple[str, ...] = ()
        if suggestion.ad_count > 0:
            page = self.get_creative_ads_by_advertiser(
                suggestion.advertiser.id,
                count=count,
            )
            creative_ids = page.creative_ids

        return CreativeSearchResult(
            advertiser=suggestion.advertiser,
            ad_count=suggestion.ad_count,
            creative_ids=creative_ids,
        )

    def get_ad_creative_brief(
        self,
        advertiser_id: str,
        creative_id: str,
    ) -> AdCreativeBrief:
        """Fetch compact metadata for a single creative.

        The Ads Transparency Center does not document a per-creative API, so
        the brief is built from the creative permalink response. ``format``
        and ``last_shown`` are ``None`` when the page does not expose them.
        """
        response = self._fetch_creative_page(advertiser_id, creative_id)
        return self._build_brief(response, advertiser_id, creative_id)

    def get_ad_creative_detail(
        self,
        advertiser_id: str,
        creative_id: str,
    ) -> AdCreativeDetail:
        """Fetch full detail for a creative (brief + extracted content).

        Extraction is unconditional: we always attempt to pull title/body
        text, image URL, and video URL from the page. Empty strings mean
        the corresponding element was not found.
        """
        response = self._fetch_creative_page(advertiser_id, creative_id)
        brief = self._build_brief(response, advertiser_id, creative_id)

        html = response.text
        content = parse_ad_content(html)
        return AdCreativeDetail(
            brief=brief,
            ad_title=content.ad_title,
            ad_body=content.ad_body,
            image_url=extract_image_url(html),
            video_url=extract_video_link(html),
        )

    # --------------------------------------------------------------- internals

    def _fetch_creative_page(
        self,
        advertiser_id: str,
        creative_id: str,
    ) -> httpx.Response:
        validate_advertiser_id(advertiser_id)
        if not creative_id or not creative_id.strip():
            err = "creative_id must be a non-empty string"
            raise ValueError(err)

        permalink = creative_permalink(advertiser_id, creative_id)
        response = self._transport.get(permalink)
        if not response.text:
            err = f"Empty response when fetching creative {creative_id}"
            raise CreativeNotFoundError(err)
        return response

    @staticmethod
    def _build_brief(
        response: httpx.Response,
        advertiser_id: str,
        creative_id: str,
    ) -> AdCreativeBrief:
        payload = response.json() if looks_like_json(response.text) else {}
        return parse_creative_brief(
            payload,
            advertiser_id=advertiser_id,
            creative_id=creative_id,
            link=str(response.url),
        )


__all__ = ["AdsTransparencyClient"]
