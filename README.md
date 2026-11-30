<div align="center">

<img src="https://capzy.ai/capzy-icon.png" alt="Capzy" width="80" />

# Capzy Python SDK

The official Python client for the [Capzy](https://capzy.ai) captcha-solving API.

[![PyPI](https://img.shields.io/pypi/v/capzy.svg?color=%23ff5d2a)](https://pypi.org/project/capzy/)
[![Python](https://img.shields.io/pypi/pyversions/capzy.svg?color=%23ff5d2a)](https://pypi.org/project/capzy/)
[![License: MIT](https://img.shields.io/badge/license-MIT-%23ff5d2a.svg)](LICENSE)
[![Docs](https://img.shields.io/badge/docs-capzy.ai-%23ff5d2a)](https://capzy.ai/docs)

[Website](https://capzy.ai) · [Documentation](https://capzy.ai/docs) · [Dashboard](https://capzy.ai/dashboard) · [Pricing](https://capzy.ai/solvers)

</div>

Capzy solves reCAPTCHA, Cloudflare Turnstile, GeeTest, FunCaptcha, AWS WAF,
DataDome, PerimeterX, Akamai, Kasada and many other challenges through one
HTTP API. This package wraps that API: you describe the captcha, the SDK
creates the task, waits for the answer and returns it. For TikTok, Shopee and
Shein it can also solve the captcha inside your own browser session, retries
included.

## Installation

```bash
pip install capzy
```

Requires Python 3.9 or later. The only dependency is `requests`.

Replaying cookies from Akamai, Cloudflare, F5, PerimeterX or Imperva solves
needs a client with a real browser TLS fingerprint. The `tls` extra installs
[`httpcloak`](https://pypi.org/project/httpcloak/) for that:

```bash
pip install "capzy[tls]"
```

## Quick start

Create an API key at [capzy.ai/dashboard](https://capzy.ai/dashboard) and
export it:

```bash
export CAPZY_API_KEY="capzy_..."
```

```python
from capzy import CapzyClient

capzy = CapzyClient()  # reads CAPZY_API_KEY; or CapzyClient("capzy_...")

solution = capzy.solve(
    type="AntiTurnstileTaskProxyLess",
    website_url="https://example.com/login",
    website_key="0x4AAAAAAA...",
)
print(solution["token"])
```

`solve()` creates the task, polls until it is ready and returns the solution
as a dict. The dict also carries the task id (`solution.task_id`).

Parameters can be written in snake_case (`website_url`) or in the API's
camelCase (`websiteURL`); the SDK sends the wire format either way.

## Using your own proxy

Task types ending in `ProxyLess` run on Capzy's network. For captchas whose
answer only works from the IP that solved it, use the type without the suffix
and pass your proxy as a URL:

```python
solution = capzy.solve(
    type="AntiTurnstileTask",
    website_url="https://example.com/login",
    website_key="0x4AAAAAAA...",
    proxy="http://user:pass@203.0.113.10:8080",   # http, https, socks4, socks5
)
```

`host:port:user:pass` is accepted too, as are the individual `proxy_type`,
`proxy_address`, `proxy_port`, `proxy_login` and `proxy_password` fields.
[docs/proxies.md](docs/proxies.md) lists which task types require a proxy.

## Browser solvers: TikTok, Shopee and Shein

These captchas are answered by dragging or clicking inside the page, from the
session that loaded them. `capzy.solvers` does the whole job: it finds the
captcha, sends the images to Capzy, performs the drag or clicks with
human-like motion, checks whether the site accepted it, and retries on a fresh
challenge when it did not.

```python
from capzy.solvers import tiktok, shopee, shein

outcome = await tiktok.solve(page)        # Playwright, async API
outcome = shopee.solve(page_or_driver)    # Playwright sync API, or Selenium

if outcome:
    print(f"solved in {len(outcome.attempts)} attempt(s)")
else:
    print(outcome.status, outcome.error)
```

Retries are on by default and fully controllable:

```python
def on_attempt(attempt):
    print(attempt.number, attempt.captcha_type, attempt.passed, attempt.error)
    # return False to stop retrying

outcome = await shopee.solve(page, max_attempts=5, on_attempt=on_attempt)
```

| Site | Challenges |
|---|---|
| TikTok, CapCut, Lark, Douyin | rotate, slide puzzle, two matching objects (3D), icon select |
| Shopee (all regions) | puzzle slider, both widget generations; a rejected drag tries the next ranked answer at no extra cost |
| Shein | "I am human" checkbox, icon challenge, slide puzzle |

Install Playwright or Selenium yourself; the SDK does not depend on either.
Full guide: [docs/browser-solvers.md](docs/browser-solvers.md).

## Async

`AsyncCapzyClient` has the same methods as coroutines and needs no extra
dependency:

```python
from capzy import AsyncCapzyClient

capzy = AsyncCapzyClient()
solution = await capzy.solve(
    type="ReCaptchaV2TaskProxyLess",
    website_url="https://example.com/login",
    website_key="6Lc_aCMTAAAAAB...",
)
print(solution["gRecaptchaResponse"])
```

## Error handling

```python
from capzy import ApiError, CapzyClient, TaskFailedError, TaskTimeoutError

capzy = CapzyClient()
try:
    solution = capzy.solve(type="AntiTurnstileTaskProxyLess",
                           website_url="https://example.com/login",
                           website_key="0x4AAAAAAA...")
except ApiError as e:            # request rejected: key, parameters, balance
    print(e.error_code, e.error_description)
except TaskFailedError as e:     # could not be solved
    print(e.task_id, e.error_code)
except TaskTimeoutError as e:    # no answer within max_wait
    print(e.task_id)
```

Failed and timed-out tasks are not charged. Transient problems (capacity
limits, network errors, HTTP 429 and 5xx) are retried automatically with
backoff, and a task is never submitted twice by a retry. Details and the full
list of error codes: [docs/error-handling.md](docs/error-handling.md).

## Configuration

```python
capzy = CapzyClient(
    api_key="capzy_...",               # default: CAPZY_API_KEY
    base_url="https://api.capzy.ai",
    timeout=30.0,                      # seconds per HTTP request
    max_retries=3,                     # automatic retries for transient errors
    session=None,                      # your own requests.Session
)

capzy.solve(type="...", poll_interval=1.0, max_wait=180.0, ...)
```

## API reference

| Method | API endpoint | Returns |
|---|---|---|
| `solve(type=..., **params)` | `createTask`, then `getTaskResult` until ready | `Solution` (a dict with `.task_id`) |
| `create_task(type=..., **params)` | `createTask` | raw response, including `taskId` |
| `get_task_result(task_id)` | `getTaskResult` | raw response with `status` |
| `get_balance()` | `getBalance` | balance in USD |
| `report_correct(task_id)` | `reportCorrectCaptcha` | `None` |
| `report_incorrect(task_id)` | `reportIncorrectCaptcha` | `None` |

`AsyncCapzyClient` exposes the same methods as coroutines.

## Supported captchas

Pass one of these as `type`. Most types have a `ProxyLess` variant (Capzy
handles the routing) and a proxy variant (your proxy). Parameters and returned
fields for each are in [docs/task-types.md](docs/task-types.md), and every one
has a runnable script in [examples/](examples).

| Category | Task types |
|---|---|
| Cloudflare | `AntiTurnstileTask`, `AntiCloudflareTask` |
| reCAPTCHA | `ReCaptchaV2Task`, `ReCaptchaV2EnterpriseTask`, `ReCaptchaV3Task`, `ReCaptchaV3EnterpriseTask` |
| Widgets | `FunCaptchaTask`, `GeeTestV3Task`, `GeeTestV4Task`, `CaptchaFoxTask`, `MtCaptchaTask`, `FriendlyCaptchaTask`, `AltchaTask`, `LeminTask`, `CapyTask`, `YidunTask`, `YandexSmartCaptchaTask`, `TencentTask`, `BinanceCaptchaTask`, `AntiAlibabaCaptchaTask` |
| Image puzzles | `TikTokCaptchaTask`, `ShopeeSliderTask`, `ShopeeCurveTask`, `SheinCaptchaTask`, `TemuCaptchaTask` |
| Bot protection | `AntiAwsWafTask`, `AwsWafClassification`, `DataDomeSlider`, `AntiPerimeterXTask`, `AntiImpervaTask`, `AntiAkamaiWebTask`, `AntiAkamaiBMPTask`, `KasadaCaptchaTask` |
| Images | `ImageToTextTask`, `MathCaptchaTask`, `CoordinatesTask`, `RotateTask` |

Current prices are listed at [capzy.ai/solvers](https://capzy.ai/solvers).

## Documentation

* [Installation](docs/installation.md)
* [Getting started](docs/getting-started.md)
* [Authentication and API keys](docs/authentication.md)
* [Task types](docs/task-types.md)
* [Browser solvers](docs/browser-solvers.md)
* [Proxies](docs/proxies.md)
* [Error handling](docs/error-handling.md)
* [Pricing and billing](docs/pricing.md)
* [FAQ](docs/faq.md)
* [Changelog](CHANGELOG.md)

## Support

* Email: support@capzy.ai
* Issues: [github.com/capzy-ai/capzy-pip/issues](https://github.com/capzy-ai/capzy-pip/issues)

## License

MIT. See [LICENSE](LICENSE).
