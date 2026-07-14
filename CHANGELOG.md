# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial public release as `ads-transparency-client`.
- Synchronous client `AdsTransparencyClient` with full Google Ads Transparency API coverage.
- Asynchronous client `AsyncAdsTransparencyClient` mirroring the sync API.
- Typed models via `msgspec.Struct` (`Region`, `Advertiser`, `AdCreativeBrief`, `AdCreativeDetail`, `CreativeSearchResult`, `CreativeListPage`).
- Region registry with 240+ supported regions (ISO 3166-1 alpha-2 codes).
- HTTP transport layer with configurable retries, timeouts, and lazy cookie initialization.
- Exception hierarchy rooted at `AdsTransparencyError`.
- `py.typed` marker for PEP 561 type information.
- `Retry-After` header parsing now supports both delta-seconds and HTTP-date forms (RFC 7231).
- HTTP 502/503/504 are now retried on POST endpoints too (`httpx-retries` defaults exclude POST — explicitly overridden).
- Async transport serialises concurrent cookie bootstrap via `asyncio.Lock` (no more N×GET `/` on first concurrent batch).
- `CreativeListPage` now implements the full `Sequence` protocol — indexing and slicing work alongside `len()` and iteration.
- `get_ad_creative_detail` extracts `image_url` directly from the HTML payload (`<img src="...">` on `googleusercontent.com`) rather than echoing the permalink.
- New `extract_image_url` parser helper exposed alongside the existing `extract_video_link`.

### Changed
- `AdCreativeBrief.format` and `AdCreativeBrief.last_shown` are now `Optional` — they return `None` (rather than a fabricated value) when the API omits them. **BREAKING.**
- `CreativeSearchResult.advertiser` is now `Advertiser | None` — `None` when no suggestion matched, instead of a sentinel `Advertiser(id="", name="")`. **BREAKING.**
- `search_creative_ads` no longer fires a redundant `get_advertiser_by_domain` request whose result was discarded.
- `get_ad_creative_brief` and `get_ad_creative_detail` now share a single permalink fetch (was 2×).
- `classify_format` uses `os.path.splitext` instead of substring matching — URLs like `/foo.png.metadata` no longer mis-classify as IMAGE.
- `_ensure_cookies` validates the bootstrap response status — HTTP 4xx/5xx now raises `RequestError` immediately instead of silently marking cookies initialised.
- `_RETRY_STATUS_CODES` excludes 500 (usually permanent, not transient).
- Chrome UA updated to stable 138 (was 131); `_CHROME_MAJOR` constant added for future bumps.
- `authority` HTTP/2 pseudo-header is dropped on HTTP/1.1 connections (was leaking as a regular header).
- `build_search_suggestions_payload` default `offset` is now `0` (was `10`, looked like a typo).
- Error message bodies are truncated to 200 chars with a trailing ellipsis for easier diagnosis.

### Fixed
- `extract_video_link` no longer mangles UTF-8 characters via `bytes.decode("unicode_escape")` (e.g. `é` → `Ã©`). `\uXXXX` escapes are decoded via regex.
- `_coerce_int` now raises `ParseError` on garbage input (was silently returning `0`) and rejects non-ASCII digit strings like Arabic-Indic `١٢٣`.
- `_coerce_date` returns `None` for unparseable input (was returning `date.today()` — a misleading fallback).
- HTTP 500 no longer triggers retries (was retrying due to over-broad status list).

### Security
- Timeouts enforced on every HTTP request (no hanging sockets).
- No credentials logged at any level.
- Input validation for `domain`, `region`, and `count` parameters.

[Unreleased]: https://github.com/danielce/ads-transparency-client/compare/HEAD
