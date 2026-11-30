# Pricing and billing

Current prices for every task type are listed at
[capzy.ai/solvers](https://capzy.ai/solvers). Prices are not repeated here
because they change over time; the solvers page is always current.

## How billing works

* **Pay per solved task.** Each task type has a price per solve, in USD,
  deducted from your prepaid account balance.
* **Failed and timed-out tasks are not charged.** If a task ends with
  `TaskFailedError` or does not finish in time, any amount reserved for it is
  refunded automatically and the refund appears in your transaction history.
* **Rejected requests are not charged.** A `createTask` request that the API
  rejects (`ApiError`, for example a missing parameter) does not create a
  billable task.
* **Retries do not double-charge.** The SDK never re-sends a `createTask` that
  may already have reached the server.

The amount charged for a solve is available on the result when the API reports
it:

```python
from capzy import CapzyClient

capzy = CapzyClient()
solution = capzy.solve(
    type="AntiTurnstileTaskProxyLess",
    website_url="https://example.com/login",
    website_key="0x4AAAAAAA...",
)
print(solution.cost)   # USD, or None if the API did not report it
```

## Free starting credit

New accounts receive $0.10 of free credit once the email address is verified.
It is added to your balance like any other credit and is enough to test an
integration end to end.

## Balance

Check your balance from code:

```python
from capzy import CapzyClient

capzy = CapzyClient()
print(f"${capzy.get_balance():.4f}")
```

Add funds from the [dashboard](https://capzy.ai/dashboard). When the balance
is too low for a task, `createTask` is rejected with an `ApiError` (for
example `ERROR_ZERO_BALANCE`) and no task is created.

One balance is shared by all API keys of an account.

## Volume

For high or sustained volumes, contact support@capzy.ai.

---

Next: [Task types](./task-types.md)
