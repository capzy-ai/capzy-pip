# Error handling

Every exception the SDK raises derives from `capzy.CapzyError`, so one
`except CapzyError` catches all of them.

| Exception | Raised when | Charged? |
|---|---|---|
| `ApiError` | The API rejected the request: invalid key, missing parameter, wrong task type, empty balance. | No |
| `TaskFailedError` | The task ran but could not be solved. | No |
| `TaskTimeoutError` | No answer arrived within `max_wait` (default 180 s). | No |
| `NetworkError` | The API could not be reached, or answered with something other than a Capzy response, after automatic retries. | No |

You are only charged for tasks that return a solution.

```python
from capzy import (
    ApiError, CapzyClient, NetworkError, TaskFailedError, TaskTimeoutError,
)

capzy = CapzyClient()
try:
    solution = capzy.solve(
        type="AntiTurnstileTaskProxyLess",
        website_url="https://example.com/login",
        website_key="0x4AAAAAAA...",
    )
except ApiError as e:
    print("Rejected:", e.error_code, e.error_description)
    if e.recommended_task_type:
        print("Try task type:", e.recommended_task_type)
except TaskFailedError as e:
    print("Could not solve:", e.task_id, e.error_code)
except TaskTimeoutError as e:
    print(f"No answer after {e.waited:.0f}s:", e.task_id)
except NetworkError as e:
    print("Network problem:", e, e.status_code)
```

## What the SDK retries for you

`CapzyClient(max_retries=3)` retries transient failures with exponential
backoff (1 s, 2 s, 4 s, then 8 s, plus a little jitter):

* capacity limits: `ERROR_NO_SLOT_AVAILABLE`, `ERROR_CONCURRENT_LIMIT`,
  `ERROR_MAX_TASKS_REACHED`, `ERROR_CATEGORY_CONCURRENCY_CAP`,
  `ERROR_RATE_LIMITED`;
* network errors and HTTP 429 / 5xx on `getTaskResult`, `getBalance` and the
  report calls, which are safe to repeat;
* on `createTask`, only failures that happened before the request reached the
  server (DNS failure, connection refused, connect timeout) and HTTP 429 / 503.

A `createTask` that may already have reached the server is never sent twice,
so automatic retries cannot create a duplicate, billed task. Set
`max_retries=0` to turn retries off.

`ApiError.retryable` tells you whether an error belongs to the capacity group
above, which is useful if you run your own retry loop on top.

## When to retry yourself

| Situation | What to do |
|---|---|
| `TaskFailedError` | Usually retry once or twice. For image tasks, retry with a fresh challenge. |
| `TaskTimeoutError` | Retry. If it repeats, check the target page and parameters. |
| `ApiError` with `retryable == True` | Wait a few seconds and retry; you are at your concurrency limit. |
| `ApiError` otherwise | Fix the request. Retrying the same request returns the same error. |
| `NetworkError` | Check connectivity, then retry. |

The browser solvers in `capzy.solvers` already do this for TikTok, Shopee and
Shein: unsolvable challenges, timeouts and network errors count as a failed
attempt and the next attempt uses a fresh challenge. Only errors a retry cannot
fix (invalid key, empty balance, unavailable task type) are raised. See
[browser-solvers.md](./browser-solvers.md).

## Common error codes

| Code | Meaning | Fix |
|---|---|---|
| `ERROR_KEY_DOES_NOT_EXIST` | The API key is wrong or was deleted. | Copy the key again from the dashboard. |
| `ERROR_ZERO_BALANCE` | The account has no funds. | Top up at https://capzy.ai/dashboard. |
| `ERROR_TASK_NOT_SUPPORTED` | Unknown or disabled task type. | Check the `type` against [task-types.md](./task-types.md). |
| `ERROR_TASK_DISABLED_FOR_ACCOUNT` | This task type is turned off for your account. | Contact support@capzy.ai. |
| `ERROR_INVALID_PARAMS`, `ERROR_INVALID_TASK_DATA` | A required parameter is missing or malformed. | Check the parameters in [task-types.md](./task-types.md). |
| `ERROR_WEBSITE_URL_REQUIRED` | `website_url` is missing. | Pass the page URL where the captcha appears. |
| `ERROR_PROXY_REQUIRED` | This captcha's answer only works from the IP that solved it. | Use the non-`ProxyLess` type with `proxy="http://user:pass@host:port"`. See [proxies.md](./proxies.md). |
| `ERROR_BAD_SITEKEY` | The site key does not match the page. | Re-read the site key from the page. |
| `ERROR_CAPTCHA_UNSOLVABLE` | The challenge could not be solved (raised as `TaskFailedError`). | Retry, with a fresh challenge for image tasks. |
| `ERROR_CONCURRENT_LIMIT`, `ERROR_MAX_TASKS_REACHED`, `ERROR_NO_SLOT_AVAILABLE` | Too many tasks in flight. | Retried automatically; lower your concurrency or request a higher limit. |
| `ERROR_RATE_LIMITED` | Too many requests per second. | Retried automatically; poll less often. |
| `ERROR_IP_NOT_ALLOWED`, `ERROR_IP_BLOCKED` | The key is restricted to other IPs, or this IP is blocked. | Check the key's IP allow-list in the dashboard. |
| `ERROR_ACCOUNT_SUSPENDED` | The account is suspended. | Contact support@capzy.ai. |

`ApiError.raw` holds the full JSON response if you need anything else from it.
