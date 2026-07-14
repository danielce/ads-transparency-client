# ads-transparency-client

Unofficial Python client for the **[Google Ads Transparency Center](https://adstransparency.google.com)** — sync + async, fully typed, no third-party scraper dependencies beyond `httpx` and `msgspec`.

## Why

Google's Ads Transparency Center exposes a public, unauthenticated RPC endpoint that returns JSON. There is no official SDK. This library wraps that endpoint behind a stable, typed Python API so you can:

- Look up advertisers by domain or keyword.
- Enumerate every creative an advertiser is currently running.
- Fetch per-creative metadata (format, last shown, link).
- Extract ad copy / image / video URL from a creative's HTML.
- Filter by 240+ ISO 3166-1 alpha-2 region codes.

## Install

```bash
pip install ads-transparency-client
```

Or with `uv`:

```bash
uv add ads-transparency-client
```

## 30-second tour

=== "Sync"

    ```python
    from ads_transparency_client import AdsTransparencyClient

    with AdsTransparencyClient(region="PL") as client:
        advertiser = client.get_advertiser_by_domain("example.com")
        if advertiser:
            for creative_id in client.iter_creative_ads(advertiser.id):
                detail = client.get_ad_creative_detail(advertiser.id, creative_id)
                print(detail.ad_title, detail.video_url)
    ```

=== "Async"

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

- **Typed everywhere.** Public methods return immutable `msgspec.Struct` models with proper types — no `dict[str, Any]` leaking through.
- **Sync + async parity.** Identical API on `AdsTransparencyClient` and `AsyncAdsTransparencyClient`. Pick whichever matches your runtime.
- **Resilient by default.** Built-in retry with exponential backoff for HTTP 429/5xx and network errors (via `httpx-retries`). Honours `Retry-After`.
- **Lazy cookie bootstrap.** Construction is side-effect-free. The session is initialized on the first real request, not in `__init__`.
- **Region-aware.** 240+ ISO 3166-1 alpha-2 regions, case-insensitive lookup, immutable `RegionRegistry`.
- **DI-friendly.** Inject `transport=httpx.MockTransport(...)` to test without a single network call.
- **No `requests` dep.** Built on `httpx` so HTTP/2, async, and modern timeouts work out of the box.

## Stability

v0.x is the initial public cycle: the public API may change between minor versions until v1.0. Once v1.0 lands, [semver](https://semver.org) applies strictly.

## Project links

- [Repository](https://github.com/danielce/ads-transparency-client)
- [Issue tracker](https://github.com/danielce/ads-transparency-client/issues)
- [Changelog](https://github.com/danielce/ads-transparency-client/blob/main/CHANGELOG.md)
- [PyPI](https://pypi.org/project/ads-transparency-client/)

## License

[MIT](https://github.com/danielce/ads-transparency-client/blob/main/LICENSE) — © 2026 Daniel Cichowski.

This library is not affiliated with or endorsed by Google. The Ads Transparency Center is a public Google product; this package merely consumes its public web endpoint.
