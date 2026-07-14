# Async usage

The async client is a 1:1 mirror of the sync client. Pick the one that matches your runtime; do not mix.

## Basic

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
                print(detail.ad_title)

asyncio.run(main())
```

## Concurrent fan-out

Because every I/O method is a coroutine, you can issue many lookups concurrently with `asyncio.gather`. The default retry/backoff layer keeps you safe under transient 429s.

```python
import asyncio
from ads_transparency_client import AsyncAdsTransparencyClient

async def fetch_one(client: AsyncAdsTransparencyClient, cid: str) -> str:
    detail = await client.get_ad_creative_detail(advertiser_id, cid)
    return detail.ad_title

async def main() -> None:
    async with AsyncAdsTransparencyClient() as client:
        advertiser = await client.get_advertiser_by_domain("example.com")
        if not advertiser:
            return
        page = await client.get_creative_ads_by_advertiser(advertiser.id, count=50)
        titles = await asyncio.gather(
            *(fetch_one(client, cid) for cid in page.creative_ids)
        )
        print(titles)

asyncio.run(main())
```

!!! tip "Don't fan out too wide"

    Issuing 1000 concurrent requests to Google will get your IP rate-limited (or banned). Use a semaphore or batch with [`asyncio.Semaphore(8)`](https://docs.python.org/3/library/asyncio-sync.html#asyncio.Semaphore) to keep things civil.

## Event loop integration

The client works with any `asyncio`-compatible runtime — `asyncio.run`, Jupyter (with `nest_asyncio`), FastAPI, Starlette, `trio` (via `asyncio.run` shim). For native `trio` support, wrap with [`anyio`](https://anyio.readthedocs.io/).
