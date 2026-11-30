"""Internal: run a site flow on whichever browser driver the caller passed."""

from __future__ import annotations

from typing import Any, Callable, Optional

from capzy.client import CapzyClient
from capzy.solvers._flow import (
    _AsyncDriver,
    _PlaywrightSyncDriver,
    _SeleniumDriver,
    is_async_page,
    resolve_solver,
    run_async,
    run_sync,
)

# Errors a retry cannot fix. The browser solvers raise these instead of
# spending more attempts (and money) on them.
FATAL_ERROR_CODES = frozenset({
    "ERROR_KEY_DOES_NOT_EXIST",
    "ERROR_KEY_DENIED_ACCESS",
    "ERROR_ZERO_BALANCE",
    "ERROR_ACCOUNT_SUSPENDED",
    "ERROR_IP_NOT_ALLOWED",
    "ERROR_IP_BLOCKED",
    "ERROR_TASK_NOT_SUPPORTED",
    "ERROR_TASK_DISABLED_FOR_ACCOUNT",
    "ERROR_CATEGORY_SPEND_CAP",
    "ERROR_PROXY_REQUIRED",
})


def _solver(api_key: Optional[str], client: Any, solve_fn: Optional[Callable[..., dict]],
            report: bool):
    if client is not None and not isinstance(client, CapzyClient) and hasattr(client, "sync"):
        client = client.sync  # AsyncCapzyClient
    solve, rep = resolve_solver(api_key, client, solve_fn)
    return solve, (rep if report else (lambda task_id, correct: None))


async def run_playwright_async(page, flow, *, api_key=None, client=None, solve_fn=None,
                               report=True):
    solve, rep = _solver(api_key, client, solve_fn, report)
    return await run_async(flow, _AsyncDriver(page), solve, rep)


def run_playwright(page, flow, *, api_key=None, client=None, solve_fn=None, report=True):
    solve, rep = _solver(api_key, client, solve_fn, report)
    return run_sync(flow, _PlaywrightSyncDriver(page), solve, rep)


def run_selenium(driver, flow, *, api_key=None, client=None, solve_fn=None, report=True):
    solve, rep = _solver(api_key, client, solve_fn, report)
    return run_sync(flow, _SeleniumDriver(driver), solve, rep)


def driver_kind(target) -> str:
    """'selenium', 'playwright_async' or 'playwright' for the object passed in."""
    if hasattr(target, "execute_script") and hasattr(target, "find_elements"):
        return "selenium"
    if is_async_page(target):
        return "playwright_async"
    if hasattr(target, "evaluate") and hasattr(target, "mouse"):
        return "playwright"
    raise TypeError(
        "expected a Playwright Page (sync or async) or a Selenium WebDriver, "
        f"got {type(target).__name__}"
    )


def attempts_arg(max_attempts: int, retries: Optional[int]) -> int:
    """``retries`` is the pre-0.1 name for ``max_attempts``."""
    return max(1, int(retries if retries is not None else max_attempts))
