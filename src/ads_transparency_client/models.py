"""Public data models for the Ads Transparency client.

All structs are immutable (``frozen=True``) and hashable where it makes sense,
so they can be used as dict keys, set members, or cache arguments.
"""

from __future__ import annotations

import datetime
from collections.abc import Iterator
from enum import IntEnum

import msgspec


class AdFormat(IntEnum):
    """Creative format returned by the API."""

    TEXT = 1
    IMAGE = 2
    VIDEO = 3

    @classmethod
    def from_int(cls, value: int) -> AdFormat:
        """Convert the API's numeric format code into the enum."""
        try:
            return cls(value)
        except ValueError as exc:
            err = f"Unknown ad format code: {value}"
            raise ValueError(err) from exc


class Region(msgspec.Struct, frozen=True):
    """A geographical region for ad targeting (ISO 3166-1 alpha-2)."""

    name: str
    code: str
    numeric_id: int


class Advertiser(msgspec.Struct, frozen=True):
    """An advertiser entity."""

    id: str
    name: str


class AdSuggestion(msgspec.Struct, frozen=True):
    """A single search suggestion entry."""

    advertiser: Advertiser
    ad_count: int
    domain: str | None = None


class AdCreativeBrief(msgspec.Struct, frozen=True):
    """Compact metadata about a creative.

    ``format`` and ``last_shown`` are ``None`` when the API does not expose
    them — callers must check before relying on these fields.
    """

    advertiser_id: str
    creative_id: str
    format: AdFormat | None
    last_shown: datetime.date | None
    link: str


class AdCreativeDetail(msgspec.Struct, frozen=True):
    """Full creative payload: a brief plus extracted content."""

    brief: AdCreativeBrief
    ad_title: str = ""
    ad_body: str = ""
    image_url: str = ""
    video_url: str = ""


class CreativeListPage(msgspec.Struct, frozen=True):
    """One page of creative IDs returned by ``get_creative_ads_by_advertiser``.

    Implements the :class:`collections.abc.Sequence` protocol over the
    creative IDs — ``len(page)`` and ``page[i]`` both work as expected.
    """

    creative_ids: tuple[str, ...]
    next_page_token: str | None

    def __iter__(self) -> Iterator[str]:
        return iter(self.creative_ids)

    def __len__(self) -> int:
        return len(self.creative_ids)

    def __getitem__(self, index: int | slice) -> str | tuple[str, ...]:
        return self.creative_ids[index]


class CreativeSearchResult(msgspec.Struct, frozen=True):
    """Result of a keyword/domain search for creatives.

    ``advertiser`` is ``None`` when the keyword produced no suggestions —
    callers should check before dereferencing.
    """

    advertiser: Advertiser | None
    ad_count: int
    creative_ids: tuple[str, ...]


__all__ = [
    "AdCreativeBrief",
    "AdCreativeDetail",
    "AdFormat",
    "AdSuggestion",
    "Advertiser",
    "CreativeListPage",
    "CreativeSearchResult",
    "Region",
]
