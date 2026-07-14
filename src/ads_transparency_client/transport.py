"""HTTP transport layers (sync + async) wrapping :mod:`httpx`.

Responsibilities:

- Apply default browser-like headers.
- Configure timeouts and proxies.
- Wrap an inner transport with ``httpx_retries.RetryTransport`` so transient
  HTTP 429/5xx and network errors get retried with exponential backoff.
- Lazily fetch cookies from ``BASE_URL`` on the first real request, rather
  than in ``__init__`` — keeps construction side-effect free and testable.
- Translate non-2xx responses into the project's typed exception hierarchy.

Both :class:`HttpTransport` and :class:`AsyncHttpTransport` expose the same
shape of public methods so the sync and async clients can mirror each other
closely.
"""

from __future__ import annotations

import asyncio
import email.utils
import logging
from collections.abc import Mapping
from datetime import UTC, datetime
from types import TracebackType
from typing import Self

import httpx
from httpx_retries import Retry, RetryTransport

from .constants import (
    BASE_URL,
    DEFAULT_CONNECT_TIMEOUT_SECONDS,
    DEFAULT_HEADERS,
    DEFAULT_POOL_TIMEOUT_SECONDS,
    DEFAULT_READ_TIMEOUT_SECONDS,
    DEFAULT_RETRIES,
    DEFAULT_RETRY_BACKOFF_FACTOR,
    DEFAULT_WRITE_TIMEOUT_SECONDS,
)
from .exceptions import (
    AuthenticationError,
    RateLimitError,
    RequestError,
    RequestTimeoutError,
)
from .regions import ANYWHERE

logger = logging.getLogger(__name__)

# 500 intentionally excluded — usually a permanent server error, not transient.
_RETRY_STATUS_CODES: frozenset[int] = frozenset({429, 502, 503, 504})
_RETRYABLE_EXCEPTIONS: tuple[type[Exception], ...] = (
    httpx.TimeoutException,
    httpx.TransportError,
    httpx.RemoteProtocolError,
)
# httpx-retries' default ``allowed_methods`` excludes POST — which would silently
# disable retries for our RPC endpoints (all POST). Our POSTs are effectively
# idempotent queries, so we explicitly allow them.
_RETRYABLE_METHODS: frozenset[str] = frozenset({"GET", "HEAD", "POST", "PUT", "DELETE", "OPTIONS"})
_HTTP_TOO_MANY_REQUESTS = 429
_HTTP_UNAUTHORIZED = 401
_HTTP_FORBIDDEN = 403
_ERROR_BODY_PREVIEW_LENGTH = 200


def _build_retry(retries: int, backoff_factor: float) -> Retry:
    return Retry(
        total=retries,
        backoff_factor=backoff_factor,
        status_forcelist=_RETRY_STATUS_CODES,
        retry_on_exceptions=_RETRYABLE_EXCEPTIONS,
        respect_retry_after_header=True,
        allowed_methods=_RETRYABLE_METHODS,
    )


def _merge_headers(headers: Mapping[str, str] | None, *, http2: bool) -> dict[str, str]:
    """Merge defaults with caller overrides.

    The ``authority`` pseudo-header is HTTP/2-only — emitting it on HTTP/1.1
    produces an invalid regular header. Drop it unless ``http2`` is true.
    """
    merged: dict[str, str] = dict(DEFAULT_HEADERS)
    if not http2:
        merged.pop("authority", None)
    if headers:
        merged.update(headers)
    return merged


def _default_timeout(timeout: float | httpx.Timeout | None) -> httpx.Timeout:
    if isinstance(timeout, httpx.Timeout):
        return timeout
    if timeout is None:
        return httpx.Timeout(
            connect=DEFAULT_CONNECT_TIMEOUT_SECONDS,
            read=DEFAULT_READ_TIMEOUT_SECONDS,
            write=DEFAULT_WRITE_TIMEOUT_SECONDS,
            pool=DEFAULT_POOL_TIMEOUT_SECONDS,
        )
    return httpx.Timeout(timeout)


def _truncate(text: str, limit: int = _ERROR_BODY_PREVIEW_LENGTH) -> str:
    if len(text) <= limit:
        return text
    return f"{text[:limit]}…"


def _raise_for_status(response: httpx.Response, *, method: str, path: str) -> None:
    if response.is_success:
        return

    status = response.status_code
    context = f"{method} {path}"

    if status == _HTTP_TOO_MANY_REQUESTS:
        retry_after = _parse_retry_after(response.headers.get("retry-after"))
        err = f"Rate limited on {context}"
        raise RateLimitError(err, retry_after=retry_after)
    if status in (_HTTP_UNAUTHORIZED, _HTTP_FORBIDDEN):
        err = f"Authentication/authorization error on {context}: {status}"
        raise AuthenticationError(err)
    err = f"HTTP {status} on {context}: {_truncate(response.text)}"
    raise RequestError(err, status_code=status)


def _parse_retry_after(value: str | None) -> float | None:
    """Parse a ``Retry-After`` header (RFC 7231).

    Supports both forms:
    - delta-seconds (``"120"``).
    - HTTP-date (``"Wed, 21 Oct 2015 07:28:00 GMT"``).

    Returns ``None`` if absent or unparseable. Negative deltas clamp to 0.
    """
    if not value:
        return None
    stripped = value.strip()
    try:
        return max(0.0, float(stripped))
    except ValueError:
        pass
    try:
        parsed = email.utils.parsedate_to_datetime(stripped)
    except (TypeError, ValueError):
        return None
    if parsed is None:
        return None
    parsed_tz = parsed.tzinfo or UTC
    now = datetime.now(tz=parsed_tz)
    delta = (parsed - now).total_seconds()
    return max(0.0, delta)


class HttpTransport:
    """Synchronous HTTP transport for the Ads Transparency Center API."""

    def __init__(
        self,
        *,
        base_url: str = BASE_URL,
        region: str = ANYWHERE,
        headers: Mapping[str, str] | None = None,
        proxy: str | None = None,
        timeout: float | httpx.Timeout | None = None,
        retries: int = DEFAULT_RETRIES,
        retry_backoff_factor: float = DEFAULT_RETRY_BACKOFF_FACTOR,
        http2: bool = False,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._region = region
        self._cookies_initialised = False

        retry = _build_retry(retries, retry_backoff_factor)
        # Proxy is configured once, on the inner transport, so it is applied
        # before the retry wrapper. We do NOT also set it on the outer Client
        # — doing both can produce surprising precedence behaviour in httpx.
        inner_transport: httpx.BaseTransport = transport or httpx.HTTPTransport(
            http2=http2,
            proxy=proxy,
        )
        retry_transport = RetryTransport(transport=inner_transport, retry=retry)

        self._client = httpx.Client(
            base_url=self._base_url,
            headers=_merge_headers(headers, http2=http2),
            timeout=_default_timeout(timeout),
            transport=retry_transport,
            follow_redirects=True,
        )

    # --------------------------------------------------------- properties

    @property
    def region(self) -> str:
        return self._region

    @property
    def cookies_initialised(self) -> bool:
        return self._cookies_initialised

    # ----------------------------------------------------------------- core

    def request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, str] | None = None,
        data: Mapping[str, str] | None = None,
        cookies_required: bool = True,
        extra_headers: Mapping[str, str] | None = None,
    ) -> httpx.Response:
        if cookies_required:
            self._ensure_cookies()

        request_headers = dict(extra_headers) if extra_headers else None
        try:
            response = self._client.request(
                method,
                path,
                params=params,
                data=data,
                headers=request_headers,
            )
        except httpx.TimeoutException as exc:
            err = f"Request to {method} {path} timed out: {exc}"
            raise RequestTimeoutError(err) from exc
        except httpx.HTTPError as exc:
            err = f"Network error talking to {method} {path}: {exc}"
            raise RequestError(err) from exc

        _raise_for_status(response, method=method, path=path)
        return response

    def get(
        self,
        path: str,
        *,
        params: Mapping[str, str] | None = None,
        cookies_required: bool = True,
    ) -> httpx.Response:
        return self.request("GET", path, params=params, cookies_required=cookies_required)

    def post(
        self,
        path: str,
        *,
        params: Mapping[str, str] | None = None,
        data: Mapping[str, str] | None = None,
        cookies_required: bool = True,
    ) -> httpx.Response:
        return self.request(
            "POST", path, params=params, data=data, cookies_required=cookies_required
        )

    # ---------------------------------------------------------- lifecycle

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    # ---------------------------------------------------------- internals

    def _ensure_cookies(self) -> None:
        if self._cookies_initialised:
            return
        params = {"region": self._region} if self._region != ANYWHERE else None
        logger.debug("Initialising session cookies for region=%s", self._region)
        try:
            response = self._client.get("/", params=params)
        except httpx.HTTPError as exc:
            err = f"Failed to initialise session cookies: {exc}"
            raise RequestError(err) from exc
        if not response.is_success:
            err = (
                f"Session cookie bootstrap failed: HTTP {response.status_code} "
                f"from {_truncate(response.text)}"
            )
            raise RequestError(err, status_code=response.status_code)
        self._cookies_initialised = True


class AsyncHttpTransport:
    """Asynchronous HTTP transport for the Ads Transparency Center API.

    Mirrors :class:`HttpTransport` 1:1 but uses :class:`httpx.AsyncClient` and
    ``await`` semantics.
    """

    def __init__(
        self,
        *,
        base_url: str = BASE_URL,
        region: str = ANYWHERE,
        headers: Mapping[str, str] | None = None,
        proxy: str | None = None,
        timeout: float | httpx.Timeout | None = None,
        retries: int = DEFAULT_RETRIES,
        retry_backoff_factor: float = DEFAULT_RETRY_BACKOFF_FACTOR,
        http2: bool = False,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._region = region
        self._cookies_initialised = False
        # Serialises concurrent first-request cookie bootstrap. Without this,
        # N concurrent requests on a fresh client each fire a GET "/" before
        # any of them sets the flag.
        self._cookies_lock = asyncio.Lock()

        retry = _build_retry(retries, retry_backoff_factor)
        inner_transport: httpx.AsyncBaseTransport = transport or httpx.AsyncHTTPTransport(
            http2=http2,
            proxy=proxy,
        )
        retry_transport = RetryTransport(transport=inner_transport, retry=retry)

        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            headers=_merge_headers(headers, http2=http2),
            timeout=_default_timeout(timeout),
            transport=retry_transport,
            follow_redirects=True,
        )

    # --------------------------------------------------------- properties

    @property
    def region(self) -> str:
        return self._region

    @property
    def cookies_initialised(self) -> bool:
        return self._cookies_initialised

    # ----------------------------------------------------------------- core

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, str] | None = None,
        data: Mapping[str, str] | None = None,
        cookies_required: bool = True,
        extra_headers: Mapping[str, str] | None = None,
    ) -> httpx.Response:
        if cookies_required:
            await self._ensure_cookies()

        request_headers = dict(extra_headers) if extra_headers else None
        try:
            response = await self._client.request(
                method,
                path,
                params=params,
                data=data,
                headers=request_headers,
            )
        except httpx.TimeoutException as exc:
            err = f"Request to {method} {path} timed out: {exc}"
            raise RequestTimeoutError(err) from exc
        except httpx.HTTPError as exc:
            err = f"Network error talking to {method} {path}: {exc}"
            raise RequestError(err) from exc

        _raise_for_status(response, method=method, path=path)
        return response

    async def get(
        self,
        path: str,
        *,
        params: Mapping[str, str] | None = None,
        cookies_required: bool = True,
    ) -> httpx.Response:
        return await self.request("GET", path, params=params, cookies_required=cookies_required)

    async def post(
        self,
        path: str,
        *,
        params: Mapping[str, str] | None = None,
        data: Mapping[str, str] | None = None,
        cookies_required: bool = True,
    ) -> httpx.Response:
        return await self.request(
            "POST",
            path,
            params=params,
            data=data,
            cookies_required=cookies_required,
        )

    # ---------------------------------------------------------- lifecycle

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    # ---------------------------------------------------------- internals

    async def _ensure_cookies(self) -> None:
        if self._cookies_initialised:
            return
        async with self._cookies_lock:
            if self._cookies_initialised:  # double-checked locking
                return
            params = {"region": self._region} if self._region != ANYWHERE else None
            logger.debug("Initialising session cookies for region=%s", self._region)
            try:
                response = await self._client.get("/", params=params)
            except httpx.HTTPError as exc:
                err = f"Failed to initialise session cookies: {exc}"
                raise RequestError(err) from exc
            if not response.is_success:
                err = (
                    f"Session cookie bootstrap failed: HTTP {response.status_code} "
                    f"from {_truncate(response.text)}"
                )
                raise RequestError(err, status_code=response.status_code)
            self._cookies_initialised = True


__all__ = [
    "AsyncHttpTransport",
    "HttpTransport",
]
