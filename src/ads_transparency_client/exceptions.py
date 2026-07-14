"""Exception hierarchy for the Ads Transparency client."""

from __future__ import annotations


class AdsTransparencyError(Exception):
    """Base class for every error raised by this library."""


class RegionNotSupportedError(AdsTransparencyError):
    """Region code is not ISO 3166-1 alpha-2 or is unknown to this library."""


class TransportError(AdsTransparencyError):
    """Base class for HTTP/network failures."""


class RequestTimeoutError(TransportError):
    """Server did not respond within the configured timeout."""


class RateLimitError(TransportError):
    """Google responded with HTTP 429 (or Retry-After was honoured until exhaustion)."""

    def __init__(self, message: str, *, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class AuthenticationError(TransportError):
    """Google responded with HTTP 401 or 403."""


class RequestError(TransportError):
    """Generic HTTP/network failure not covered by a more specific subclass."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class ParseError(AdsTransparencyError):
    """API response could not be decoded into the expected schema."""


class CreativeNotFoundError(AdsTransparencyError):
    """Requested creative does not exist or has been removed."""


__all__ = [
    "AdsTransparencyError",
    "AuthenticationError",
    "CreativeNotFoundError",
    "ParseError",
    "RateLimitError",
    "RegionNotSupportedError",
    "RequestError",
    "RequestTimeoutError",
    "TransportError",
]
