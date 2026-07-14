"""Ads Transparency Center client (sync + async).

Public API:

```python
from ads_transparency_client import AdsTransparencyClient, Region

with AdsTransparencyClient(region="PL") as client:
    advertiser = client.get_advertiser_by_domain("example.com")
```
"""

from __future__ import annotations

import logging

from .async_client import AsyncAdsTransparencyClient
from .client import AdsTransparencyClient
from .exceptions import (
    AdsTransparencyError,
    AuthenticationError,
    CreativeNotFoundError,
    ParseError,
    RateLimitError,
    RegionNotSupportedError,
    RequestError,
    RequestTimeoutError,
    TransportError,
)
from .models import (
    AdCreativeBrief,
    AdCreativeDetail,
    AdFormat,
    AdSuggestion,
    Advertiser,
    CreativeListPage,
    CreativeSearchResult,
    Region,
)
from .regions import ANYWHERE, REGISTRY, RegionRegistry, get_region

try:
    from ._version import __version__
except ImportError:  # pragma: no cover - dev fallback before hatch-vcs ran
    __version__ = "0.0.0+unknown"

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())

__all__ = [
    "ANYWHERE",
    "REGISTRY",
    "AdCreativeBrief",
    "AdCreativeDetail",
    "AdFormat",
    "AdSuggestion",
    "AdsTransparencyClient",
    "AdsTransparencyError",
    "Advertiser",
    "AsyncAdsTransparencyClient",
    "AuthenticationError",
    "CreativeListPage",
    "CreativeNotFoundError",
    "CreativeSearchResult",
    "ParseError",
    "RateLimitError",
    "Region",
    "RegionNotSupportedError",
    "RegionRegistry",
    "RequestError",
    "RequestTimeoutError",
    "TransportError",
    "__version__",
    "get_region",
]
