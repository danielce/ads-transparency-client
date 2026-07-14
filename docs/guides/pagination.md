# Pagination

The Ads Transparency API caps every `SearchCreatives` call at 100 results per page. The client exposes two ways to walk more.

## High-level: `iter_creative_ads`

```python
with AdsTransparencyClient() as client:
    for creative_id in client.iter_creative_ads(advertiser.id):
        ...  # do something per creative
```

This yields every creative ID across all pages, lazily. Use it when you just want "all of them".

## Low-level: `get_creative_ads_by_advertiser`

If you need explicit control over how many results you fetch and want to inspect the next-page token, use this method:

```python
page = client.get_creative_ads_by_advertiser(advertiser.id, count=250)
print(len(page.creative_ids))     # up to 250
print(page.next_page_token)        # token to continue, or None if exhausted
```

Internally the client iterates pages of up to 100 IDs until it has collected `count` results, then stops. Pass `count=10000` (the hard cap) when you want "everything, give or take".

## Stopping early

The iterator is a true generator — `break` out of the loop to stop fetching:

```python
for creative_id in client.iter_creative_ads(advertiser.id):
    if some_condition(creative_id):
        break  # no further pages are fetched
```

## Backpressure and rate limits

If Google responds with HTTP 429, the transport layer automatically retries with exponential backoff (and honours the `Retry-After` header) up to `retries=3` times by default. Tune via:

```python
AdsTransparencyClient(retries=5, retry_backoff_factor=0.8)
```

After retries are exhausted, a [`RateLimitError`][ads_transparency_client.RateLimitError] is raised.
