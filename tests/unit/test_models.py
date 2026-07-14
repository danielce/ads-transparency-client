"""Unit tests for ``ads_transparency_client.models``."""

from __future__ import annotations

import datetime

import pytest

from ads_transparency_client.models import (
    AdCreativeBrief,
    AdCreativeDetail,
    AdFormat,
    AdSuggestion,
    Advertiser,
    CreativeListPage,
    CreativeSearchResult,
    Region,
)


class TestAdFormat:
    def test_from_int_valid(self) -> None:
        assert AdFormat.from_int(1) is AdFormat.TEXT
        assert AdFormat.from_int(2) is AdFormat.IMAGE
        assert AdFormat.from_int(3) is AdFormat.VIDEO

    def test_from_int_invalid_raises(self) -> None:
        with pytest.raises(ValueError, match="Unknown ad format code"):
            AdFormat.from_int(99)

    def test_str_uses_default_int_enum_behavior(self) -> None:
        # We deliberately do NOT override __str__ — IntEnum's default keeps
        # f"{AdFormat.TEXT}" integrable with int math/serialization.
        assert str(AdFormat.TEXT) == str(1)
        assert AdFormat.TEXT.name == "TEXT"

    def test_int_enum_behavior(self) -> None:
        assert int(AdFormat.TEXT) == 1
        assert AdFormat(2) is AdFormat.IMAGE


class TestRegion:
    def test_frozen(self) -> None:
        region = Region(name="Poland", code="PL", numeric_id=2616)
        with pytest.raises(AttributeError):
            region.name = "Germany"  # type: ignore[misc]

    def test_equality_and_hash(self) -> None:
        a = Region(name="Poland", code="PL", numeric_id=2616)
        b = Region(name="Poland", code="PL", numeric_id=2616)
        c = Region(name="Germany", code="DE", numeric_id=2276)
        assert a == b
        assert hash(a) == hash(b)
        assert a != c
        assert {a, b, c} == {a, c}


class TestAdvertiser:
    def test_frozen(self) -> None:
        adv = Advertiser(id="123", name="ACME")
        with pytest.raises(AttributeError):
            adv.id = "456"  # type: ignore[misc]

    def test_default_fields_immutable(self) -> None:
        adv = Advertiser(id="1", name="X")
        assert adv.id == "1"


class TestAdSuggestion:
    def test_optional_domain_defaults_to_none(self) -> None:
        s = AdSuggestion(advertiser=Advertiser(id="1", name="ACME"), ad_count=5)
        assert s.domain is None

    def test_with_domain(self) -> None:
        s = AdSuggestion(
            advertiser=Advertiser(id="1", name="ACME"),
            ad_count=0,
            domain="acme.com",
        )
        assert s.domain == "acme.com"


class TestAdCreativeBrief:
    def test_construction(self) -> None:
        brief = AdCreativeBrief(
            advertiser_id="adv1",
            creative_id="cr1",
            format=AdFormat.TEXT,
            last_shown=datetime.date(2024, 1, 15),
            link="https://example.com/ad",
        )
        assert brief.advertiser_id == "adv1"
        assert brief.format is AdFormat.TEXT
        assert brief.last_shown == datetime.date(2024, 1, 15)

    def test_format_and_last_shown_can_be_none(self) -> None:
        # New contract: when the API omits these fields, we surface None
        # rather than fabricating a value.
        brief = AdCreativeBrief(
            advertiser_id="adv1",
            creative_id="cr1",
            format=None,
            last_shown=None,
            link="https://example.com/ad",
        )
        assert brief.format is None
        assert brief.last_shown is None


class TestAdCreativeDetail:
    def test_default_strings_empty(self) -> None:
        brief = AdCreativeBrief(
            advertiser_id="a",
            creative_id="c",
            format=AdFormat.IMAGE,
            last_shown=datetime.date(2024, 1, 1),
            link="x",
        )
        detail = AdCreativeDetail(brief=brief)
        assert detail.ad_title == ""
        assert detail.ad_body == ""
        assert detail.image_url == ""
        assert detail.video_url == ""

    def test_composition_with_brief(self) -> None:
        brief = AdCreativeBrief(
            advertiser_id="a",
            creative_id="c",
            format=AdFormat.VIDEO,
            last_shown=datetime.date(2024, 6, 6),
            link="https://r.example/v",
        )
        detail = AdCreativeDetail(brief=brief, video_url="https://video")
        assert detail.brief == brief
        assert detail.video_url == "https://video"


class TestCreativeListPage:
    def test_iterable_and_len(self) -> None:
        page = CreativeListPage(creative_ids=("a", "b", "c"), next_page_token=None)
        assert len(page) == 3
        assert list(page) == ["a", "b", "c"]

    def test_indexing_works(self) -> None:
        # Regression: previously defined __iter__/__len__ but not __getitem__,
        # so len(page) worked but page[0] raised TypeError.
        page = CreativeListPage(creative_ids=("a", "b", "c"), next_page_token=None)
        assert page[0] == "a"
        assert page[-1] == "c"

    def test_slicing_works(self) -> None:
        page = CreativeListPage(creative_ids=("a", "b", "c", "d"), next_page_token=None)
        assert page[1:3] == ("b", "c")

    def test_next_page_token_optional(self) -> None:
        page = CreativeListPage(creative_ids=("a",), next_page_token="tok")
        assert page.next_page_token == "tok"


class TestCreativeSearchResult:
    def test_construction(self) -> None:
        result = CreativeSearchResult(
            advertiser=Advertiser(id="1", name="ACME"),
            ad_count=10,
            creative_ids=("c1", "c2"),
        )
        assert result.ad_count == 10
        assert result.creative_ids == ("c1", "c2")

    def test_advertiser_can_be_none(self) -> None:
        # New contract: no-match result has advertiser=None instead of a magic empty Advertiser.
        result = CreativeSearchResult(
            advertiser=None,
            ad_count=0,
            creative_ids=(),
        )
        assert result.advertiser is None
