"""Unit tests for ``ads_transparency_client.parsers``."""

from __future__ import annotations

import pytest

from ads_transparency_client.models import AdFormat
from ads_transparency_client.parsers import (
    AdContent,
    classify_format,
    extract_image_url,
    extract_video_link,
    parse_ad_content,
)


class TestParseAdContent:
    def test_extracts_title_and_body(self) -> None:
        html = """
        <html><body>
          <div aria-level="3">Buy Now</div>
          <div data-highlight-id-inside="36">Special offer ends soon</div>
        </body></html>
        """
        result = parse_ad_content(html)
        assert result.ad_title == "Buy Now"
        assert result.ad_body == "Special offer ends soon"

    def test_returns_empty_for_missing_elements(self) -> None:
        html = "<html><body><p>no ad markers</p></body></html>"
        result = parse_ad_content(html)
        assert result == AdContent()

    def test_empty_html_returns_empty(self) -> None:
        assert parse_ad_content("") == AdContent()

    def test_malformed_html_does_not_raise(self) -> None:
        result = parse_ad_content("<<<>><<div")
        assert isinstance(result, AdContent)


class TestExtractVideoLink:
    def test_extracts_googlevideo_url(self) -> None:
        html = '<script>var x = "<![CDATA[https://r1.googlevideo.com/v.mp4?sig=abc]]>";</script>'
        result = extract_video_link(html)
        assert "googlevideo.com" in result
        assert "v.mp4" in result

    def test_returns_empty_when_no_video(self) -> None:
        html = "<html>no video here</html>"
        assert extract_video_link(html) == ""

    def test_empty_input_returns_empty(self) -> None:
        assert extract_video_link("") == ""

    def test_decodes_unicode_escape(self) -> None:
        html = "<![CDATA[https://r.googlevideo.com/v.mp4?sig=\\u003d]]>"
        result = extract_video_link(html)
        assert "googlevideo.com" in result
        # = -> "="
        assert result.endswith("sig==")

    def test_preserves_utf8_characters(self) -> None:
        # Regression: unicode_escape decode would mangle é to Ã©.
        html = "<![CDATA[https://r1.googlevideo.com/v?title=Pe\\u00f1a&sig=café]]>"
        result = extract_video_link(html)
        assert "Peña" in result
        assert "café" in result
        assert "Ã" not in result

    def test_strips_html_around_url_via_regex(self) -> None:
        # Regression: the previous implementation just split on ']' after CDATA,
        # which kept surrounding HTML. We now regex-extract just the URL.
        html = "<![CDATA[ <source src='https://r.googlevideo.com/v.mp4'> ]]>"
        result = extract_video_link(html)
        assert result == "https://r.googlevideo.com/v.mp4"
        assert "<source" not in result
        assert "'" not in result


class TestExtractImageUrl:
    def test_extracts_googleusercontent_img(self) -> None:
        html = (
            "<html><body>"
            '<img src="https://lh3.googleusercontent.com/abc/creative.png">'
            "</body></html>"
        )
        assert extract_image_url(html) == ("https://lh3.googleusercontent.com/abc/creative.png")

    def test_skips_tracker_pixels(self) -> None:
        html = (
            '<img src="https://example.com/tracker.png" width="1" height="1">'
            '<img src="https://lh3.googleusercontent.com/real.png">'
        )
        assert extract_image_url(html) == "https://lh3.googleusercontent.com/real.png"

    def test_returns_empty_when_no_image(self) -> None:
        assert extract_image_url("<html></html>") == ""

    def test_empty_input_returns_empty(self) -> None:
        assert extract_image_url("") == ""

    def test_handles_multi_src_attribute(self) -> None:
        # BeautifulSoup returns a list for srcset-like attrs; we take the first.
        html = '<img src=["https://lh3.googleusercontent.com/a.png", "x"]>'
        assert "googleusercontent.com" in extract_image_url(html)


class TestClassifyFormat:
    @pytest.mark.parametrize(
        ("link", "expected"),
        [
            ("https://example.com/ad.html", AdFormat.TEXT),
            ("https://example.com/page", AdFormat.TEXT),
            ("https://example.com/ad.png", AdFormat.IMAGE),
            ("https://example.com/ad.JPG", AdFormat.IMAGE),
            ("https://example.com/ad.jpeg", AdFormat.IMAGE),
            ("https://example.com/ad.gif", AdFormat.IMAGE),
            ("https://example.com/ad.webp", AdFormat.IMAGE),
        ],
    )
    def test_link_based_classification(self, link: str, expected: AdFormat) -> None:
        assert classify_format(link) is expected

    def test_video_marker_overrides_link(self) -> None:
        result = classify_format("https://example.com/page", has_video_marker=True)
        assert result is AdFormat.VIDEO

    def test_googlevideo_in_link_is_video(self) -> None:
        result = classify_format("https://r.googlevideo.com/v.mp4")
        assert result is AdFormat.VIDEO

    def test_empty_link_is_text(self) -> None:
        assert classify_format("") is AdFormat.TEXT

    @pytest.mark.parametrize(
        ("link", "expected"),
        [
            # Regression: substring matching classified these as IMAGE.
            ("https://example.com/foo.png.metadata", AdFormat.TEXT),
            ("https://example.com/v.png.mp4", AdFormat.TEXT),  # splitext sees .mp4
            ("https://example.com/some.path/png", AdFormat.TEXT),
            # But real extensions still classify correctly.
            ("https://example.com/x.bmp", AdFormat.IMAGE),
            ("https://example.com/x.svg", AdFormat.IMAGE),
        ],
    )
    def test_uses_splitext_not_substring(self, link: str, expected: AdFormat) -> None:
        assert classify_format(link) is expected


class TestAdContent:
    def test_equality(self) -> None:
        assert AdContent(ad_title="a", ad_body="b") == AdContent(ad_title="a", ad_body="b")
        assert AdContent(ad_title="a") != AdContent(ad_title="b")
        assert AdContent() != "not an AdContent"

    def test_repr(self) -> None:
        result = repr(AdContent(ad_title="a", ad_body="b"))
        assert "AdContent" in result
        assert "a" in result
