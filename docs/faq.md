# FAQ

### Is there an async client?

Yes. `AsyncCapzyClient` has the same constructor arguments and methods as
`CapzyClient`, as coroutines, and needs no extra dependency:

```python
import asyncio

from capzy import AsyncCapzyClient


async def main():
    capzy = AsyncCapzyClient()  # reads CAPZY_API_KEY
    solution = await capzy.solve(
        type="AntiTurnstileTaskProxyLess",
        website_url="https://example.com/login",
        website_key="0x4AAAAAAA...",
    )
    print(solution["token"])


asyncio.run(main())
```

### Do I need a proxy?

Usually not. `ProxyLess` task types need no proxy: we handle the routing. A
few captchas only accept answers from the IP that solved them, and their task
types require your own proxy. [Proxies](./proxies.md) lists them.

### Does the SDK retry failed requests?

Yes, for transient problems: capacity limits, network errors and HTTP 429 and
5xx responses are retried up to `max_retries` times (default 3) with
exponential backoff. A `createTask` request that may already have reached the
server is never sent again, so a retry cannot create a second, billed task.
Pass `max_retries=0` to turn this off.

A task that fails (`TaskFailedError`) or times out (`TaskTimeoutError`) is not
retried automatically. See [Error handling](./error-handling.md) for when to
retry it yourself.

### How many tasks can I run at the same time?

All personal API keys share one account concurrency limit. New accounts start
at 5 simultaneous solver tasks and move to 20 after their first completed
deposit. Your current limit is shown on
[API keys](https://capzy.ai/dashboard/api-keys), where you can also request a
higher one. Details: [Authentication and API keys](./authentication.md#concurrency-limits).

### What if I picked the wrong task type?

When the API can tell which type you should have used, it rejects the task
and suggests one. The SDK exposes the suggestion as
`ApiError.recommended_task_type`:

```python
from capzy import ApiError, CapzyClient

capzy = CapzyClient()
try:
    solution = capzy.solve(
        type="ReCaptchaV2TaskProxyLess",
        website_url="https://example.com/login",
        website_key="6LcXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
    )
except ApiError as e:
    if e.recommended_task_type:
        print("Use this type instead:", e.recommended_task_type)
```

### Can I use one client in a long-running service?

Yes. Create one client and reuse it for the life of the process; it keeps a
connection pool to the API. In asyncio code, use `AsyncCapzyClient`.

### What happens if my script stops while a task is running?

The task keeps running on the server and is billed only if it is solved. If
you saved the task id (from `create_task()`, or `solution.task_id`), you can
fetch the result later with `capzy.get_task_result(task_id)`.

### Am I charged for failed tasks?

No. Failed and timed-out tasks are not charged, and requests that the API
rejects do not create a task. See [Pricing and billing](./pricing.md).

### Is there a free trial?

New accounts receive $0.10 of free credit once the email address is verified.
It works like any other balance.

### Is there a subscription to cancel?

Solves are paid per task from a prepaid balance. If you stop sending tasks,
nothing more is charged.

### Some solutions contain long, unreadable values. Should I decode them?

No. Tokens and cookies from bot-protection systems (Akamai, Kasada and
others) are opaque by design. Send them to the site exactly as returned.

### How do I solve TikTok, Shopee or Shein captchas?

Use the browser helpers in `capzy.solvers`. They find the captcha on the page,
solve it, perform the drag or clicks and retry on a fresh challenge. See
[Browser solvers](./browser-solvers.md).

### How is my task data handled?

See the [privacy policy](https://capzy.ai/privacy).

### Where do I get help?

* Email support@capzy.ai for account and billing questions.
* Open an issue at
  [github.com/capzy-ai/capzy-pip/issues](https://github.com/capzy-ai/capzy-pip/issues)
  for problems with this SDK.

---

Back to the [documentation index](./README.md).
