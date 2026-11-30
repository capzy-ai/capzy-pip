# Proxies

Most task types come in two variants:

* **`...ProxyLess`**: no proxy needed. We handle the routing.
* **The same name without `ProxyLess`**: the solve runs through a proxy you
  supply.

You need your own proxy when the captcha's answer only works from the IP
address that solved it. For those task types the API requires a proxy, and you
must send your follow-up requests to the site through that same proxy.

## Passing a proxy

Pass the proxy as a URL with `proxy=`:

```python
from capzy import CapzyClient

capzy = CapzyClient()
solution = capzy.solve(
    type="AntiCloudflareTask",
    website_url="https://example.com/",
    proxy="http://user:pass@203.0.113.10:8080",
)
```

The SDK expands the URL into the fields the API expects:

| URL part | API field |
|---|---|
| scheme (`http`, `https`, `socks4`, `socks5`) | `proxyType` |
| host | `proxyAddress` |
| port | `proxyPort` |
| username | `proxyLogin` |
| password | `proxyPassword` |

Other accepted forms:

```python
proxy="203.0.113.10:8080:user:pass"      # host:port:user:pass, treated as http
proxy="http://203.0.113.10:8080"          # no authentication
```

If the username or password contains characters such as `@`, `:` or `/`,
percent-encode them in the URL (`@` becomes `%40`). The SDK decodes them
before sending. A string without a host and port raises `ValueError`.

The individual fields still work and are equivalent:

```python
solution = capzy.solve(
    type="AntiCloudflareTask",
    website_url="https://example.com/",
    proxy_type="http",
    proxy_address="203.0.113.10",
    proxy_port=8080,
    proxy_login="user",
    proxy_password="pass",
)
```

## Task types that require a proxy

`createTask` rejects the following `ProxyLess` types with
`ERROR_PROXY_REQUIRED`. Use the proxy variant instead.

| Rejected type | Use instead |
|---|---|
| `AntiCloudflareTaskProxyLess` | `AntiCloudflareTask` |
| `CaptchaFoxTaskProxyLess` | `CaptchaFoxTask` |
| `AntiPerimeterXTaskProxyLess` | `AntiPerimeterXTask` |
| `PerimeterXInvisibleTaskProxyLess` | `PerimeterXInvisibleTask` |
| `AntiPerimeterXBlockTaskProxyLess` | `AntiPerimeterXBlockTask` |
| `KasadaCaptchaTaskProxyLess` | `KasadaCaptchaTask` |
| `AntiF5TaskProxyLess` | `AntiF5Task` |
| `AntiF5ShapeTaskProxyLess` | `AntiF5ShapeTask` |
| `AntiAkamaiWebTaskProxyLess` | `AntiAkamaiWebTask` |

The following types are rejected with `ERROR_PROXY_REQUIRED` when the request
has no proxy:

* every type in the "Use instead" column above;
* `DataDomeSlider` (also accepted as `DataDomeSliderTask`);
* `TemuCaptchaTask`, the proxy variant of Temu. To solve Temu without a proxy,
  use `TemuCaptchaTaskProxyLess`.

`DataDomeInterstitial` (also accepted as `DataDomeInterstitialTask`) has no
`ProxyLess` variant either. `createTask` does not check it for a proxy, but
its cookie is bound to the solving IP and the solve needs your proxy, so
always send one.

For every other task type a proxy is optional. Types whose results are not
tied to the solving IP, such as AWS WAF, Imperva, Akamai BMP (mobile) and the
image tasks, work with the `ProxyLess` variant.

## Replaying an IP-bound result

Task types that return cookies or headers (Cloudflare Challenge, DataDome,
PerimeterX, Kasada, Akamai web, F5) bind them to the proxy's exit IP, and
usually to the User-Agent as well. To use them:

1. Send your follow-up requests through the **same proxy** you passed to the
   task. A different exit IP invalidates the result.
2. Send the **User-Agent** returned in the solution (`solution["userAgent"]`),
   or pass your own with `user_agent=` when you create the task and keep using
   it.
3. Replay **every cookie** in the solution, not only the main one.

Many of these sites also check the TLS fingerprint of your HTTP client.
`pip install "capzy[tls]"` installs `httpcloak`, a client with a real browser
TLS fingerprint. [examples/akamai_web.py](../examples/akamai_web.py) shows a
complete replay.

## Choosing a proxy

* Use a proxy that keeps the **same exit IP** for the whole session (a static
  proxy, or a sticky session on a rotating proxy) for at least as long as you
  plan to use the result. If the exit IP changes between the solve and your
  request, the result is rejected.
* If the site keeps rejecting results or challenging you, it may distrust
  that exit IP. Retry with a different one.
* `ERROR_PROXY_CONNECT_REFUSED` and similar proxy error codes mean the solve
  could not connect through your proxy. Check the address, port and
  credentials.

## Routing the SDK's own traffic through a proxy

The `proxy` task parameter only affects the solve. To send the SDK's own
requests to `api.capzy.ai` through a proxy (for example a corporate egress),
pass a configured `requests.Session`:

```python
import requests

from capzy import CapzyClient

session = requests.Session()
session.proxies = {
    "http": "http://user:pass@proxy.internal:3128",
    "https": "http://user:pass@proxy.internal:3128",
}

capzy = CapzyClient(session=session)
```

---

Next: [Error handling](./error-handling.md)
