# Getting started

This page takes you from a new account to a working solve, then explains what
the SDK does on your behalf.

## 1. Create an account

Sign up at [capzy.ai/auth/register](https://capzy.ai/auth/register). New
accounts receive $0.10 of free credit once the email address is verified,
which is enough to test an integration end to end.

## 2. Create an API key

In the [dashboard](https://capzy.ai/dashboard), open **API keys** and create a
key. Keys start with `capzy_`. Copy the key when it is shown and store it
somewhere safe.

## 3. Set the key in your environment

```bash
export CAPZY_API_KEY="capzy_..."          # macOS, Linux
```

```powershell
$env:CAPZY_API_KEY = "capzy_..."          # Windows PowerShell
```

`CapzyClient()` reads this variable when you do not pass a key. See
[Authentication and API keys](./authentication.md) for other options.

## 4. Solve a captcha

```python
from capzy import CapzyClient

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="AntiTurnstileTaskProxyLess",
    website_url="https://example.com/login",
    website_key="0x4AAAAAAA...",
)
print(solution["token"])
```

`type` is the task type and the other keyword arguments are its parameters.
[Task types](./task-types.md) lists every type, its parameters and the fields
of the solution it returns.

## What `solve()` does

1. Sends `createTask` with your key and the task parameters. The API answers
   with a task id.
2. Polls `getTaskResult` for that task. While the task is running, the API
   holds each poll open for a few seconds, so answers arrive as soon as they
   are ready. `poll_interval` (default 1 second) is the minimum spacing between
   polls.
3. Returns the solution when the task status is `ready`.

It raises an exception instead of returning when something goes wrong:

| Exception | Meaning | Charged |
|---|---|---|
| `ApiError` | `createTask` was rejected (invalid key, missing parameter, unsupported type, empty balance). | No |
| `TaskFailedError` | The task ran but could not be solved. | No |
| `TaskTimeoutError` | No answer within `max_wait` seconds (default 180). | No |
| `NetworkError` | The API could not be reached after automatic retries. | No |

Transient failures (capacity limits, network errors, HTTP 429 and 5xx) are
retried automatically with backoff. A `createTask` request that may already
have reached the server is never sent twice, so retries cannot create a
duplicate, billed task. Details: [Error handling](./error-handling.md).

## The `Solution` object

`solve()` returns a `Solution`, which is a regular `dict` with two extra
attributes:

```python
solution["token"]      # solution fields, as documented per task type
solution.task_id       # id of the task that produced it
solution.cost          # amount charged in USD, when the API reports it
```

## Tuning a solve

```python
solution = capzy.solve(
    type="AntiTurnstileTaskProxyLess",
    website_url="https://example.com/login",
    website_key="0x4AAAAAAA...",
    poll_interval=1.0,   # minimum seconds between polls
    max_wait=90,         # give up after 90 seconds
)
```

If the API reports a shorter timeout for the task type, `solve()` stops
waiting at that limit instead.

## Using your own proxy

Most task types come in two variants. The `ProxyLess` variant needs no proxy:
we handle the routing. The variant without the suffix runs through a proxy you
supply:

```python
solution = capzy.solve(
    type="AntiTurnstileTask",
    website_url="https://example.com/login",
    website_key="0x4AAAAAAA...",
    proxy="http://user:pass@203.0.113.10:8080",
)
```

Some captchas only accept answers from the IP that solved them, and those task
types require a proxy. See [Proxies](./proxies.md).

## Async code

`AsyncCapzyClient` has the same constructor arguments and methods as
`CapzyClient`, as coroutines. It needs no extra dependency.

```python
import asyncio

from capzy import AsyncCapzyClient


async def main():
    capzy = AsyncCapzyClient()  # reads CAPZY_API_KEY
    solution = await capzy.solve(
        type="ReCaptchaV2TaskProxyLess",
        website_url="https://example.com/login",
        website_key="6LcXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
    )
    print(solution["gRecaptchaResponse"])


asyncio.run(main())
```

Cancelling the coroutine stops polling.

## Reporting results

After you submit a solution to the target site, you can tell Capzy whether the
site accepted it. Reporting is optional and helps us route your traffic.

```python
capzy.report_correct(solution.task_id)     # the site accepted the solution
capzy.report_incorrect(solution.task_id)   # the site rejected it
```

## Lower-level methods

`solve()` is built from methods you can also call directly, for example to
submit many tasks first and collect the results later.

```python
import time

from capzy import CapzyClient

capzy = CapzyClient()

created = capzy.create_task(
    type="AntiTurnstileTaskProxyLess",
    website_url="https://example.com/login",
    website_key="0x4AAAAAAA...",
)
task_id = created["taskId"]

while True:
    result = capzy.get_task_result(task_id)
    if result["status"] == "ready":
        print(result["solution"])
        break
    if result["status"] == "failed":
        print("failed:", result.get("errorCode"), result.get("errorDescription"))
        break
    time.sleep(1)

print("balance:", capzy.get_balance())
```

| Method | API endpoint | Returns |
|---|---|---|
| `solve(type=..., **params)` | `createTask`, then `getTaskResult` until done | `Solution` |
| `create_task(type=..., **params)` | `createTask` | the raw response, including `taskId` |
| `get_task_result(task_id)` | `getTaskResult` | the raw response; `status` is `processing`, `ready` or `failed` |
| `get_balance()` | `getBalance` | balance in USD, as a `float` |
| `report_correct(task_id)` | `reportCorrectCaptcha` | `None` |
| `report_incorrect(task_id)` | `reportIncorrectCaptcha` | `None` |

`get_task_result()` returns a failed task as a normal response instead of
raising, so you can inspect `errorCode` yourself.

## Parameter names

Write parameters in snake_case (`website_url`, `page_action`) or in the API's
camelCase (`websiteURL`, `pageAction`); the SDK converts the snake_case names
it knows to camelCase before sending. Names it does not know are sent
unchanged, so a parameter without a snake_case form (for example `refImage`)
must be written in camelCase. [Task types](./task-types.md) uses a spelling
that works for every parameter.

`None` values are dropped, so you can pass optional parameters
unconditionally:

```python
import os

proxy = os.environ.get("CAPZY_PROXY")  # may be unset
solution = capzy.solve(
    type="AntiTurnstileTask" if proxy else "AntiTurnstileTaskProxyLess",
    proxy=proxy,
    website_url="https://example.com/login",
    website_key="0x4AAAAAAA...",
)
```

## Next steps

* [Task types](./task-types.md): parameters and solution fields for every type.
* [Browser solvers](./browser-solvers.md): TikTok, Shopee and Shein inside your own browser session.
* [Error handling](./error-handling.md): exceptions, retries and error codes.
* [Examples](../examples/): one runnable script per task type.
