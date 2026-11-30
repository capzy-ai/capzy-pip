# Authentication and API keys

Every request to the Capzy API carries an API key. The SDK sends it for you as
the `clientKey` field of each request body.

## Create a key

1. Sign up at [capzy.ai/auth/register](https://capzy.ai/auth/register) or sign
   in to the [dashboard](https://capzy.ai/dashboard).
2. Open [API keys](https://capzy.ai/dashboard/api-keys) and create a key. A
   descriptive name (for example `scraper-prod`) helps when you have several.
3. Copy the key when it is shown. Keys start with `capzy_`.

New accounts receive $0.10 of free credit once the email address is verified.
See [Pricing and billing](./pricing.md).

## Give the key to the SDK

The recommended way is the `CAPZY_API_KEY` environment variable, which keeps
the key out of your source code:

```bash
export CAPZY_API_KEY="capzy_..."
```

```python
from capzy import CapzyClient

capzy = CapzyClient()  # reads CAPZY_API_KEY
```

You can also pass the key explicitly, for example when it comes from a secrets
manager:

```python
capzy = CapzyClient(api_key="capzy_...")
```

An explicit `api_key` takes precedence over the environment variable. If
neither is set, `CapzyClient()` raises `ValueError`. `AsyncCapzyClient` and the
browser solvers in `capzy.solvers` read the key the same way.

## Keep keys secret

* Do not commit keys to source control or ship them in client-side code.
* Use a separate key per service or environment, so one can be revoked
  without affecting the others.
* A key can be limited to a list of IP addresses in the dashboard. Requests
  from other addresses are rejected with `ERROR_IP_NOT_ALLOWED`.

## Multiple keys

An account can hold several active keys. How many keys can be active, and how
many can be created per week, depends on your account tier. All keys of an
account draw from the same balance.

## Concurrency limits

All personal API keys share one account concurrency limit: the number of
tasks that can be in progress at the same time.

* New accounts start on the **Free** tier with **5** simultaneous solver tasks.
* The first completed deposit moves an account to the **Regular** tier with
  **20**.
* Existing accounts keep their configured limits, and custom limits can be
  assigned. Tier names may change.

Your current tier and limits are shown on
[API keys](https://capzy.ai/dashboard/api-keys). To request a higher limit,
choose **Request higher concurrency**, enter the amount you need and describe
your workload. The request is free and reviewed by support; your current limit
applies until it is approved. See
[Account tiers and limits](https://docs.capzy.ai/solver/limits).

When you reach the limit, `createTask` returns `ERROR_CONCURRENT_LIMIT` or
`ERROR_MAX_TASKS_REACHED`. The SDK retries these automatically with backoff
(see [Error handling](./error-handling.md)).

## Rotate a key

1. Create a new key.
2. Deploy the new key to your services.
3. Revoke the old key in the dashboard. Requests made with a revoked key are
   rejected with `ERROR_KEY_DOES_NOT_EXIST`.

Revoking a key does not affect your balance, which belongs to the account and
not to a key.

---

Next: [Pricing and billing](./pricing.md)
