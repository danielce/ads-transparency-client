# ads-transparency-client

[![CI](https://github.com/danielce/ads-transparency-client/actions/workflows/ci.yml/badge.svg)](https://github.com/danielce/ads-transparency-client/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/ads-transparency-client.svg?label=PyPI)](https://pypi.org/project/ads-transparency-client/)
[![Python versions](https://img.shields.io/pypi/pyversions/ads-transparency-client.svg?label=Python)](https://pypi.org/project/ads-transparency-client/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/danielce/ads-transparency-client/blob/main/LICENSE)
[![Docs](https://img.shields.io/badge/docs-mkdocs-blue.svg)](https://danielce.github.io/ads-transparency-client/)
[![codecov](https://codecov.io/github/danielce/ads-transparency-client/graph/badge.svg)](https://codecov.io/github/danielce/ads-transparency-client)

Unofficial Python client (sync + async) for the [**Google Ads Transparency Center**](https://adstransparency.google.com) — fully typed, resilient, zero scraping framework deps.

> **Status:** 0.x — public API may shift between minor versions until 1.0.

## Why

Google exposes a public, unauthenticated RPC endpoint for the Ads Transparency Center, but no SDK. This library wraps it behind a stable Python API so you can:

- Look up advertisers by domain or keyword.
- Enumerate every creative an advertiser is running.
- Fetch per-creative metadata (format, last shown, link).
- Extract ad copy / image / video URL from a creative's HTML.
- Filter by 240+ ISO 3166-1 alpha-2 region codes.

Typical use cases: ad verification, competitive ad intelligence, advertiser research, and academic studies of digital advertising.

## Install

```bash
pip install ads-transparency-client
```

Or with [`uv`](https://docs.astral.sh/uv/):

```bash
uv add ads-transparency-client
```

Optional extras:

```bash
pip install "ads-transparency-client[http2]"   # HTTP/2 support
```

## 30-second tour

### Sync

```python
from ads_transparency_client import AdsTransparencyClient

with AdsTransparencyClient(region="PL") as client:
    advertiser = client.get_advertiser_by_domain("example.com")
    if advertiser:
        for creative_id in client.iter_creative_ads(advertiser.id):
            detail = client.get_ad_creative_detail(advertiser.id, creative_id)
            print(detail.ad_title, detail.video_url)
```

### Async

```python
import asyncio
from ads_transparency_client import AsyncAdsTransparencyClient

async def main() -> None:
    async with AsyncAdsTransparencyClient(region="PL") as client:
        advertiser = await client.get_advertiser_by_domain("example.com")
        if advertiser:
            async for creative_id in client.iter_creative_ads(advertiser.id):
                detail = await client.get_ad_creative_detail(
                    advertiser.id, creative_id
                )
                print(detail.ad_title, detail.video_url)

asyncio.run(main())
```

## Highlights

- **Typed everywhere** — public methods return immutable `msgspec.Struct` models. No `dict[str, Any]` leaks.
- **Sync + async parity** — identical API on `AdsTransparencyClient` and `AsyncAdsTransparencyClient`.
- **Resilient by default** — built-in retry with exponential backoff for HTTP 429/5xx and network errors (via [`httpx-retries`](https://github.com/will-ockmore/httpx-retries)). Honours `Retry-After`.
- **Lazy cookie bootstrap** — construction is side-effect-free. The session is initialized on the first real request, not in `__init__`.
- **Region-aware** — 240+ ISO 3166-1 alpha-2 regions, case-insensitive lookup, immutable registry.
- **DI-friendly** — inject `transport=httpx.MockTransport(...)` to test without a single network call.
- **No `requests` dep** — built on `httpx`, so HTTP/2, async, and modern timeouts work out of the box.

## Public API at a glance

| Method | Returns | Notes |
|---|---|---|
| `get_advertiser_by_domain(domain)` | `Advertiser \| None` | Accepts bare domain or full URL. |
| `get_all_search_suggestions(keyword)` | `list[AdSuggestion]` | |
| `get_first_search_suggestion(keyword)` | `AdSuggestion \| None` | |
| `get_creative_ads_by_advertiser(id, *, count=40)` | `CreativeListPage` | Iterates pages of 100 internally. |
| `iter_creative_ads(id)` | `Iterator[str]` / `AsyncIterator[str]` | Walks every creative ID, lazily. |
| `search_creative_ads(keyword, *, count=40)` | `CreativeSearchResult` | One-shot keyword → creatives. `advertiser` is `None` if no match. |
| `get_ad_creative_brief(advertiser_id, creative_id)` | `AdCreativeBrief` | Permalink + best-effort `format`/`last_shown` (may be `None`). |
| `get_ad_creative_detail(advertiser_id, creative_id)` | `AdCreativeDetail` | Brief + extracted text/image/video URL from HTML. |

Full reference: **[docs](https://danielce.github.io/ads-transparency-client/)**.

## Configuration

```python
AdsTransparencyClient(
    region="PL",                  # ISO 3166-1 alpha-2, "anywhere" by default
    timeout=30.0,                 # seconds; accepts httpx.Timeout for fine-grained
    retries=3,                    # per-request retry budget
    retry_backoff_factor=0.5,
    proxy="http://user:pass@proxy:8080",
    http2=False,
    user_agent="my-app/1.0",      # overrides default Chrome UA
    headers={"accept-language": "pl-PL"},
    transport=my_httpx_transport, # DI for tests
)
```

## Development

```bash
git clone https://github.com/danielce/ads-transparency-client
cd ads-transparency-client
uv sync --all-extras --all-groups
uv run pre-commit install
```

Day-to-day:

```bash
uv run ruff check          # lint
uv run ruff format         # auto-format
uv run mypy                # strict type check
uv run pytest              # full suite with coverage
```

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the full workflow.

## Stability & versioning

v0.x is the initial public cycle. The public API may evolve between minor versions until v1.0. Once 1.0 ships, [Semantic Versioning](https://semver.org) applies strictly.

Version is derived from git tags via [`hatch-vcs`](https://github.com/ofek/hatch-vcs) — there is no manual `version` field in `pyproject.toml`.

## Project links

- **[Documentation](https://danielce.github.io/ads-transparency-client/)**
- **[Source code](https://github.com/danielce/ads-transparency-client)**
- **[Issue tracker](https://github.com/danielce/ads-transparency-client/issues)**
- **[Changelog](https://github.com/danielce/ads-transparency-client/blob/main/CHANGELOG.md)**
- **[PyPI](https://pypi.org/project/ads-transparency-client/)**

## License

[MIT](LICENSE) — © 2026 Daniel Cichowski.

This library is **not affiliated with or endorsed by Google**. The Ads Transparency Center is a public Google product; this package merely consumes its public web endpoint. Please use it responsibly and respect Google's terms of service.
