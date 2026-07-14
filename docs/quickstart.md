# Quickstart

## Install

```bash
pip install ads-transparency-client
```

Optional extras:

```bash
pip install "ads-transparency-client[http2]"   # HTTP/2 support
```

## First request

```python
from ads_transparency_client import AdsTransparencyClient

with AdsTransparencyClient() as client:
    suggestions = client.get_all_search_suggestions("acme")
    for s in suggestions:
        print(s.advertiser.name, s.advertiser.id, s.ad_count)
```

## Find an advertiser by domain

```python
with AdsTransparencyClient() as client:
    advertiser = client.get_advertiser_by_domain("example.com")
    if advertiser is None:
        print("No advertiser for that domain.")
    else:
        print(advertiser.id, advertiser.name)
```

## List an advertiser's creatives

```python
with AdsTransparencyClient() as client:
    page = client.get_creative_ads_by_advertiser("ERcKlor4uZA0TQ", count=50)
    print(len(page.creative_ids), page.next_page_token)
```

Use [`iter_creative_ads`][ads_transparency_client.AdsTransparencyClient.iter_creative_ads] to walk every creative automatically (handles pagination for you):

```python
with AdsTransparencyClient() as client:
    for creative_id in client.iter_creative_ads("ERcKlor4uZA0TQ"):
        ...
```

## Inspect a single creative

```python
with AdsTransparencyClient() as client:
    detail = client.get_ad_creative_detail("ERcKlor4uZA0TQ", "<creative_id>")
    print(detail.brief.format)   # AdFormat.TEXT / IMAGE / VIDEO
    print(detail.ad_title)
    print(detail.ad_body)
    print(detail.image_url or detail.video_url)
```

## Region filtering

Pass a region code (case-insensitive, ISO 3166-1 alpha-2) to scope every search:

```python
with AdsTransparencyClient(region="PL") as client:
    ...
```

Use `"anywhere"` (the default) to disable region filtering entirely. Unknown region codes raise [`RegionNotSupportedError`][ads_transparency_client.RegionNotSupportedError].

## Async usage

```python
import asyncio
from ads_transparency_client import AsyncAdsTransparencyClient

async def main() -> None:
    async with AsyncAdsTransparencyClient(region="DE") as client:
        suggestions = await client.get_all_search_suggestions("acme")
        for s in suggestions:
            print(s.advertiser.name)

asyncio.run(main())
```

The async client mirrors the sync client method-for-method; every method becomes a coroutine, `iter_creative_ads` returns an `AsyncIterator[str]`.
