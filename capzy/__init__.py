"""Capzy: the official Python SDK for the Capzy captcha-solving API.

    from capzy import CapzyClient

    capzy = CapzyClient()          # reads CAPZY_API_KEY, or pass the key
    solution = capzy.solve(
        type="AntiTurnstileTaskProxyLess",
        website_url="https://example.com/login",
        website_key="0x4AAAAAAA...",
    )
    print(solution["token"])

Browser helpers for TikTok, Shopee and Shein live in :mod:`capzy.solvers`.
Get an API key at https://capzy.ai/dashboard.
"""

from capzy._version import __version__
from capzy.client import AsyncCapzyClient, CapzyClient, Solution
from capzy.exceptions import (
    ApiError,
    CapzyError,
    NetworkError,
    TaskFailedError,
    TaskTimeoutError,
)

__all__ = [
    "__version__",
    "CapzyClient",
    "AsyncCapzyClient",
    "Solution",
    "CapzyError",
    "ApiError",
    "NetworkError",
    "TaskFailedError",
    "TaskTimeoutError",
]
