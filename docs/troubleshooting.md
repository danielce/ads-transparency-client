# Troubleshooting

## `RegionNotSupportedError`

You passed a region code the client doesn't recognise. Check `REGISTRY.codes()` for the full list, or stick to ISO 3166-1 alpha-2 codes (e.g. `"PL"`, `"US"`, `"DE"`). Region codes are case-insensitive.

If you didn't pass a region at all and still see this error, you're passing `"anywhere"` to `REGISTRY.get()` directly — only the client constructor treats `"anywhere"` as a sentinel.

## `RateLimitError`

Google responded with HTTP 429 even after the configured retry budget was exhausted. Options:

- Increase retries: `AdsTransparencyClient(retries=5)`.
- Back off more aggressively: `AdsTransparencyClient(retry_backoff_factor=1.0)`.
- Slow down your loop. Add a `time.sleep(0.5)` between calls, or use a semaphore if you're going async.
- Use a proxy / rotate IPs (only as a last resort — Google may ban repeat offenders).

The exception carries a `retry_after` attribute (in seconds) when Google includes a `Retry-After` header.

## `AuthenticationError`

HTTP 401/403. The Ads Transparency Center endpoint is unauthenticated, so this almost always means Google has flagged your traffic as automated. Try:

- A more recent `user_agent=` value (the default tracks stable Chrome).
- Slowing down.
- Routing through a residential proxy.

## `CreativeNotFoundError`

Raised by `get_ad_creative_brief` when the creative permalink returns an empty response — usually because the creative has been removed or never existed.

## `RequestError`

Generic transport failure (HTTP 5xx, network glitch that exceeds retries, malformed response). The `status_code` attribute tells you the underlying HTTP status if there was one.

## Hangs / never returns

You forgot to set a timeout, or the timeout is too generous. The defaults (30s read, 10s connect) should be fine for most use cases; override with `AdsTransparencyClient(timeout=10.0)` for tighter bounds.

## The client crashes inside `__init__` in tests

You probably constructed `AdsTransparencyClient(...)` without injecting a transport and tried to call a method. The lazy cookie bootstrap will then try to hit the real `adstransparency.google.com`. Inject `transport=HttpTransport(transport=httpx.MockTransport(handler))` in tests. See [`tests/integration/`](https://github.com/danielce/ads-transparency-client/blob/main/tests/integration/) for the pattern.

## `msgspec.ValidationError` / `ParseError`

The API payload shape changed. Open an issue with the offending payload so we can update the parsers.
