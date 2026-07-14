"""Pure functions for parsing API responses and HTML payloads.

These helpers have no I/O and no global state — they are trivially testable
and shared between sync and async clients.
"""

from __future__ import annotations

import os
import re
from typing import Final

from bs4 import BeautifulSoup
from bs4.element import NavigableString, Tag

from .models import AdFormat

_AD_BODY_HIGHLIGHT_ID: Final[str] = "36"
_AD_TITLE_ARIA_LEVEL: Final[str] = "3"
_VIDEO_HOST_MARKER: Final[str] = "googlevideo.com"
_CDATA_OPEN: Final[str] = "CDATA["

_IMAGE_EXTENSIONS: Final[frozenset[str]] = frozenset(
    {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp"}
)

# Match a URL that ends with googlevideo.com (optionally followed by a path/query).
# Used after stripping CDATA wrapper to grab only the URL portion.
_GOOGLEVIDEO_URL_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"https?://[^\s\"'<>]*googlevideo\.com[^\s\"'<>]*",
    re.IGNORECASE,
)

# JSON/JS-style \uXXXX escape sequence (e.g. "=" -> "=").
_UNICODE_ESCAPE_PATTERN: Final[re.Pattern[str]] = re.compile(r"\\u([0-9a-fA-F]{4})")


class AdContent:
    """Extracted text content of an HTML ad creative.

    A small dataclass-like container — kept as a plain class (not msgspec.Struct)
    because parsing is best-effort and the values may be ``""``.
    """

    __slots__ = ("ad_body", "ad_title")

    def __init__(self, *, ad_title: str = "", ad_body: str = "") -> None:
        self.ad_title = ad_title
        self.ad_body = ad_body

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, AdContent):
            return NotImplemented
        return self.ad_title == other.ad_title and self.ad_body == other.ad_body

    __hash__ = None  # type: ignore[assignment]

    def __repr__(self) -> str:
        return f"AdContent(ad_title={self.ad_title!r}, ad_body={self.ad_body!r})"


def parse_ad_content(html: str) -> AdContent:
    """Parse the ad title and body out of an HTML creative page.

    Returns an :class:`AdContent` with empty strings for missing fields.
    Never raises on malformed HTML — the caller decides what to do with empties.
    """
    if not html:
        return AdContent()

    soup = BeautifulSoup(html, "lxml")

    body_element = soup.find("div", {"data-highlight-id-inside": _AD_BODY_HIGHLIGHT_ID})
    title_element = soup.find("div", {"aria-level": _AD_TITLE_ARIA_LEVEL})

    return AdContent(
        ad_title=_element_text(title_element),
        ad_body=_element_text(body_element),
    )


# Hosts we consider "real" ad creative images. Google uses googleusercontent.com
# for served images; everything else (trackers, icons, beacons) is ignored.
_IMAGE_HOST_MARKER: Final[str] = "googleusercontent.com"


def extract_image_url(html: str) -> str:
    """Extract the main creative image URL from an HTML payload.

    Walks every ``<img src="...">`` and returns the first URL hosted on
    Google's content delivery domain. Returns ``""`` when no suitable image
    is found — this avoids surfacing tracker pixels, UI chrome, and icons.
    """
    if not html:
        return ""

    soup = BeautifulSoup(html, "lxml")
    for img_tag in soup.find_all("img"):
        src = img_tag.get("src")
        if isinstance(src, list):
            src = src[0] if src else ""
        if isinstance(src, str) and _IMAGE_HOST_MARKER in src:
            return src
    return ""


def _element_text(element: object) -> str:
    """Extract stripped text from a BeautifulSoup element if it is a Tag."""
    if isinstance(element, NavigableString):
        return str(element).strip()
    if isinstance(element, Tag):
        return element.get_text(strip=True)
    return ""


def extract_video_link(html: str) -> str:
    """Extract a ``googlevideo.com`` URL from an HTML payload.

    Google wraps video URLs inside ``<![CDATA[...]]>`` segments. Returns an
    empty string if no video URL is found.

    We decode ``\\uXXXX`` escapes (JSON/JS-style) explicitly via regex —
    ``bytes.decode("unicode_escape")`` would silently re-interpret UTF-8
    bytes as Latin-1 and mangle non-ASCII characters (e.g. ``é`` → ``Ã©``).
    """
    if not html:
        return ""

    for segment in html.split(_CDATA_OPEN):
        if _VIDEO_HOST_MARKER not in segment:
            continue
        raw = segment.split("]]>", 1)[0]
        match = _GOOGLEVIDEO_URL_PATTERN.search(raw)
        if match:
            return _decode_unicode_escapes(match.group(0))
    return ""


def _decode_unicode_escapes(text: str) -> str:
    """Decode ``\\uXXXX`` sequences without affecting UTF-8 chars."""

    def replace(match: re.Match[str]) -> str:
        return chr(int(match.group(1), 16))

    return _UNICODE_ESCAPE_PATTERN.sub(replace, text)


def classify_format(link: str, *, has_video_marker: bool = False) -> AdFormat:
    """Classify a creative based on its link / format hints.

    Extension matching uses :func:`os.path.splitext` rather than substring
    containment — substring matching mis-classifies URLs like
    ``/foo.png.metadata`` as images.

    >>> classify_format("https://example.com/ad.html")
    <AdFormat.TEXT: 1>
    >>> classify_format("https://example.com/ad.png")
    <AdFormat.IMAGE: 2>
    >>> classify_format("https://example.com/v", has_video_marker=True)
    <AdFormat.VIDEO: 3>
    """
    if has_video_marker or _VIDEO_HOST_MARKER in link:
        return AdFormat.VIDEO

    _, ext = os.path.splitext(link)
    if ext.lower() in _IMAGE_EXTENSIONS:
        return AdFormat.IMAGE

    return AdFormat.TEXT


__all__ = [
    "AdContent",
    "classify_format",
    "extract_image_url",
    "extract_video_link",
    "parse_ad_content",
]
