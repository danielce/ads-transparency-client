"""Hard-coded constants for the Ads Transparency Center API."""

from __future__ import annotations

from typing import Final

BASE_URL: Final[str] = "https://adstransparency.google.com"
"""Root of the public Ads Transparency Center web app."""

SEARCH_SUGGESTIONS_ENDPOINT: Final[str] = "/anji/_/rpc/SearchService/SearchSuggestions"
SEARCH_CREATIVES_ENDPOINT: Final[str] = "/anji/_/rpc/SearchService/SearchCreatives"

DEFAULT_TIMEOUT_SECONDS: Final[float] = 30.0
DEFAULT_CONNECT_TIMEOUT_SECONDS: Final[float] = 10.0
DEFAULT_READ_TIMEOUT_SECONDS: Final[float] = 30.0
DEFAULT_WRITE_TIMEOUT_SECONDS: Final[float] = 10.0
DEFAULT_POOL_TIMEOUT_SECONDS: Final[float] = 5.0

DEFAULT_RETRIES: Final[int] = 3
DEFAULT_RETRY_BACKOFF_FACTOR: Final[float] = 0.5

MAX_PAGE_SIZE: Final[int] = 100
"""Maximum number of creatives the API returns per request."""

#: Stable Chrome version tracked in CODEOWNERS / docs/maintenance.md.
#: Update together with the ``sec-ch-ua`` brand-version below.
_CHROME_MAJOR: Final[int] = 138

DEFAULT_USER_AGENT: Final[str] = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    f"Chrome/{_CHROME_MAJOR}.0.0.0 Safari/537.36"
)
"""A current stable Chrome UA string. Override via ``AdsTransparencyClient(user_agent=...)``.

To update: bump ``_CHROME_MAJOR`` and the matching ``sec-ch-ua`` brand-version
below. See ``docs/maintenance.md`` for the cadence.
"""

DEFAULT_HEADERS: Final[dict[str, str]] = {
    "authority": "adstransparency.google.com",
    "accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,"
        "image/avif,image/webp,image/apng,*/*;q=0.8,"
        "application/signed-exchange;v=b3;q=0.7"
    ),
    "accept-language": "en-US,en;q=0.9",
    "sec-ch-ua": (
        f'"Chromium";v="{_CHROME_MAJOR}", "Not_A Brand";v="24", "Google Chrome";v="{_CHROME_MAJOR}"'
    ),
    "sec-ch-ua-arch": '"x86"',
    "sec-ch-ua-bitness": '"64"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-model": '""',
    "sec-ch-ua-platform": '"Windows"',
    "sec-ch-ua-platform-version": '"15.0.0"',
    "sec-ch-ua-wow64": "?0",
    "sec-fetch-dest": "document",
    "sec-fetch-mode": "navigate",
    "sec-fetch-site": "none",
    "sec-fetch-user": "?1",
    "upgrade-insecure-requests": "1",
    "user-agent": DEFAULT_USER_AGENT,
}
"""Default browser-like headers. Merge/override with ``AdsTransparencyClient(headers=...)``.

Note: ``authority`` is an HTTP/2 pseudo-header; the transport drops it on
HTTP/1.1 connections.
"""

__all__ = [
    "BASE_URL",
    "DEFAULT_CONNECT_TIMEOUT_SECONDS",
    "DEFAULT_HEADERS",
    "DEFAULT_POOL_TIMEOUT_SECONDS",
    "DEFAULT_READ_TIMEOUT_SECONDS",
    "DEFAULT_RETRIES",
    "DEFAULT_RETRY_BACKOFF_FACTOR",
    "DEFAULT_TIMEOUT_SECONDS",
    "DEFAULT_USER_AGENT",
    "DEFAULT_WRITE_TIMEOUT_SECONDS",
    "MAX_PAGE_SIZE",
    "SEARCH_CREATIVES_ENDPOINT",
    "SEARCH_SUGGESTIONS_ENDPOINT",
]
