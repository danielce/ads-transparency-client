# Proxies & HTTP/2

## Proxy

Pass a proxy URL (HTTP or HTTPS, with optional credentials) at construction:

```python
AdsTransparencyClient(proxy="http://user:pass@proxy.example.com:8080")
```

For per-scheme proxies, fall back to standard environment variables (`HTTPS_PROXY`, `HTTP_PROXY`) — `httpx` honours them automatically.

!!! warning "Credentials in code"

    Hard-coded credentials in source code are easy to leak. Prefer environment variables or a secret manager whenever possible.

## Timeouts

The default timeout is 30 seconds for reads, 10 seconds for connects. Override per-client:

```python
AdsTransparencyClient(timeout=10.0)               # all four timeouts = 10s
AdsTransparencyClient(timeout=httpx.Timeout(connect=5, read=60))  # fine-grained
```

## HTTP/2

HTTP/2 can improve throughput when you're issuing many requests in a tight loop. Install the optional extra:

```bash
pip install "ads-transparency-client[http2]"
```

Then enable it on the client:

```python
AdsTransparencyClient(http2=True)
```

## Custom headers / user agent

Override specific headers (e.g. to set a custom User-Agent):

```python
AdsTransparencyClient(
    user_agent="my-app/1.0 (+contact@example.com)",
    headers={"accept-language": "pl-PL,pl;q=0.9"},
)
```

Headers you pass are merged on top of the defaults — you don't have to re-specify the whole header set.

## Custom transport (advanced)

Inject an `httpx.BaseTransport` (sync) or `httpx.AsyncBaseTransport` (async) to bypass the default `httpx.HTTPTransport`. This is how the test suite mocks the network — see [`tests/integration/`](https://github.com/danielce/ads-transparency-client/blob/main/tests/integration/) for examples.

```python
from ads_transparency_client import AdsTransparencyClient, HttpTransport
import httpx

my_transport = httpx.MockTransport(handler)
inner = HttpTransport(transport=my_transport)
with AdsTransparencyClient(transport=inner) as client:
    ...
```
