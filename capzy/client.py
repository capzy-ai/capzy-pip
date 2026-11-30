"""HTTP clients for the Capzy API.

``CapzyClient`` is synchronous and built on ``requests``. ``AsyncCapzyClient``
exposes the same methods as coroutines for asyncio code; it runs each HTTP call
in a worker thread, so it needs no extra dependency.
"""

from __future__ import annotations

import asyncio
import os
import random
import time
from typing import Any, Mapping
from urllib.parse import unquote, urljoin, urlsplit

import requests

from capzy._version import __version__
from capzy.exceptions import (
    ApiError,
    CapzyError,
    NetworkError,
    TaskFailedError,
    TaskTimeoutError,
)

DEFAULT_BASE_URL = "https://api.capzy.ai"
API_KEY_ENV = "CAPZY_API_KEY"
DEFAULT_TIMEOUT = 30.0       # per-request HTTP timeout, seconds
DEFAULT_POLL_INTERVAL = 1.0  # minimum spacing between getTaskResult polls
DEFAULT_MAX_WAIT = 180.0     # cap on total polling time per solve()
DEFAULT_MAX_RETRIES = 3      # automatic retries for transient failures


# snake_case -> camelCase wire names. Keys that are not listed pass through
# untouched, so camelCase works everywhere too.
_KEY_RENAME = {
    "website_url": "websiteURL",
    "website_key": "websiteKey",
    "website_public_key": "websitePublicKey",
    "is_invisible": "isInvisible",
    "is_enterprise": "isEnterprise",
    "page_action": "pageAction",
    "api_domain": "apiDomain",
    "enterprise_payload": "enterprisePayload",
    "data_s": "data-s",
    "user_agent": "userAgent",
    "proxy_address": "proxyAddress",
    "proxy_port": "proxyPort",
    "proxy_login": "proxyLogin",
    "proxy_password": "proxyPassword",
    "proxy_type": "proxyType",
    "captcha_id": "captchaId",
    "captcha_url": "captchaUrl",
    "geetest_api_server_subdomain": "geetestApiServerSubdomain",
    "geetest_get_lib": "geetestGetLib",
    "funcaptcha_api_js_subdomain": "funcaptchaApiJSSubdomain",
    "case_sensitive": "case",
    "min_length": "minLength",
    "max_length": "maxLength",
    "app_id": "appId",
    "validate_id": "validateId",
    "aws_key": "awsKey",
    "aws_iv": "awsIv",
    "aws_context": "awsContext",
    "aws_challenge_js": "awsChallengeJS",
    "aws_captcha_js": "awsCaptchaJS",
    "aws_api_js": "awsApiJs",
    "package_name": "packageName",
    "device_id": "deviceId",
    "device_name": "deviceName",
    "challenge_url": "challengeURL",
    "biz_id": "bizId",
    "api_server": "apiServer",
    "captcha_script": "captchaScript",
    "risk_type": "riskType",
    "pow_url": "powUrl",
    # PerimeterX block replay
    "block_data": "blockData",
    "block_mode": "blockMode",
    "block_url": "blockUrl",
    # Imperva Incapsula (reese84 / utmvc)
    "script_url": "scriptURL",
    "reese_script_url": "scriptURL",
    "is_utmvc": "isUtmvc",
    # Image puzzles (TikTok, Shopee, Shein, Temu)
    "captcha_type": "captchaType",
    "challenge_type": "challengeType",
    "inner_image": "innerImage",
    "outer_image": "outerImage",
    "piece_image": "pieceImage",
    "bg_image": "bgImage",
    "inner_image_url": "innerImageUrl",
    "outer_image_url": "outerImageUrl",
    "piece_image_url": "pieceImageUrl",
    "image_url": "imageUrl",
    "slider_width": "sliderWidth",
    "track_width": "trackWidth",
    "puzzle_width": "puzzleWidth",
    "puzzle_height": "puzzleHeight",
}


def _expand_proxy(proxy: str) -> dict[str, Any]:
    """Turn ``scheme://user:pass@host:port`` (or ``host:port:user:pass``) into
    the proxyType / proxyAddress / proxyPort / proxyLogin / proxyPassword fields
    the API expects."""
    raw = proxy.strip()
    if "://" not in raw and raw.count(":") == 3 and "@" not in raw:
        host, port, login, password = raw.split(":")
        raw = f"http://{login}:{password}@{host}:{port}"
    parts = urlsplit(raw if "://" in raw else f"http://{raw}")
    try:
        port = parts.port
    except ValueError:
        port = None
    if not parts.hostname or not port:
        raise ValueError(
            "proxy must look like 'http://user:pass@host:port' or 'host:port:user:pass'"
        )
    out: dict[str, Any] = {
        "proxyType": (parts.scheme or "http").lower(),
        "proxyAddress": parts.hostname,
        "proxyPort": port,
    }
    if parts.username:
        out["proxyLogin"] = unquote(parts.username)
    if parts.password:
        out["proxyPassword"] = unquote(parts.password)
    return out


def _task_body(type: str, params: Mapping[str, Any]) -> dict[str, Any]:
    """Build the createTask ``task`` object: rename snake_case keys, drop None
    values, and expand a ``proxy=`` URL into the individual proxy fields."""
    body: dict[str, Any] = {"type": type}
    for key, value in params.items():
        if value is None:
            continue
        if key == "proxy" and isinstance(value, str):
            body.update(_expand_proxy(value))
            continue
        body[_KEY_RENAME.get(key, key)] = value
    return body


class Solution(dict):
    """The ``solution`` object of a finished task.

    It is a plain ``dict`` (so ``solution["token"]`` works as before) that also
    remembers which task produced it, for ``report_correct`` /
    ``report_incorrect``.

    Attributes:
        task_id: id of the task that produced this solution (None for answers
            returned synchronously by createTask).
        cost: amount charged in USD, when the API reports it.
    """

    def __init__(self, data: Mapping[str, Any] | None = None, *,
                 task_id: str | None = None, cost: float | None = None) -> None:
        super().__init__(data or {})
        self.task_id = task_id
        self.cost = cost

    def __repr__(self) -> str:
        return f"Solution({dict.__repr__(self)}, task_id={self.task_id!r})"


def _never_sent(exc: requests.RequestException) -> bool:
    """True when a request failed before it could reach the server, so sending
    it again cannot create a duplicate task."""
    if isinstance(exc, requests.ConnectTimeout):
        return True
    if isinstance(exc, requests.ConnectionError) and not isinstance(exc, requests.ReadTimeout):
        text = str(exc)
        return any(s in text for s in ("NewConnectionError", "NameResolutionError",
                                       "Failed to establish", "getaddrinfo failed"))
    return False


class CapzyClient:
    """Synchronous client for the Capzy API.

    Args:
        api_key: your API key from https://capzy.ai/dashboard. Defaults to the
            ``CAPZY_API_KEY`` environment variable.
        base_url: API root. Defaults to ``https://api.capzy.ai``.
        timeout: per-request HTTP timeout in seconds.
        max_retries: how many times a request that failed for a transient
            reason (network error, capacity limit, HTTP 429/5xx) is retried with
            exponential backoff. A createTask that may already have reached the
            server is never re-sent, so retries cannot double-charge you.
        session: a custom ``requests.Session`` (proxies, custom TLS, adapters).
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        session: requests.Session | None = None,
    ) -> None:
        api_key = api_key or os.environ.get(API_KEY_ENV)
        if not api_key:
            raise ValueError(
                f"No API key. Pass CapzyClient('capzy_...') or set the {API_KEY_ENV} "
                "environment variable. Get a key at https://capzy.ai/dashboard"
            )
        self.api_key = api_key
        self.base_url = base_url.rstrip("/") + "/"
        self.timeout = timeout
        self.max_retries = max(0, int(max_retries))
        self._session = session or requests.Session()
        self._session.headers.setdefault("User-Agent", f"capzy-python/{__version__}")
        self._session.headers.setdefault("Accept", "application/json")

    # Public API

    def solve(
        self,
        *,
        type: str,
        poll_interval: float = DEFAULT_POLL_INTERVAL,
        max_wait: float = DEFAULT_MAX_WAIT,
        **params: Any,
    ) -> Solution:
        """Create a task and wait for its solution.

        Task parameters are keyword arguments, in snake_case or the API's
        camelCase. Pass ``proxy="http://user:pass@host:port"`` to route the
        solve through your own proxy.

        Returns:
            The task's ``solution`` as a :class:`Solution` (a dict).

        Raises:
            ApiError: createTask was rejected (bad key, wrong task type,
                missing parameter, empty balance).
            TaskFailedError: the task ran but could not be solved (not charged).
            TaskTimeoutError: no answer within ``max_wait`` (not charged).
            NetworkError: the API could not be reached after retries.
        """
        created = self.create_task(type=type, **params)

        # Some image tasks (ImageToText, Math) answer synchronously.
        if created.get("solution"):
            return Solution(created["solution"], task_id=created.get("taskId"),
                            cost=created.get("cost"))

        task_id = created.get("taskId")
        if not task_id:
            raise CapzyError("createTask did not return a taskId")

        server_timeout = created.get("timeout")
        if isinstance(server_timeout, (int, float)) and server_timeout > 0:
            max_wait = min(max_wait, float(server_timeout) + 5.0)

        deadline = time.monotonic() + max_wait
        while True:
            started = time.monotonic()
            result = self.get_task_result(task_id)
            status = result.get("status")
            if status == "ready":
                return Solution(result.get("solution") or {}, task_id=task_id,
                                cost=result.get("cost"))
            if status == "failed":
                raise TaskFailedError(task_id, result.get("errorCode"),
                                      result.get("errorDescription"))
            if time.monotonic() >= deadline:
                raise TaskTimeoutError(task_id, max_wait)
            # The API holds each poll open for a few seconds until the task
            # finishes, so only pad short responses up to poll_interval.
            time.sleep(max(0.0, poll_interval - (time.monotonic() - started)))

    def create_task(self, *, type: str, **params: Any) -> dict[str, Any]:
        """Submit a task. Returns the raw createTask response
        (``{"taskId": ...}``, or ``{"solution": ...}`` for synchronous types)."""
        return self._post(
            "createTask",
            {"clientKey": self.api_key, "task": _task_body(type, params)},
            idempotent=False,
        )

    def get_task_result(self, task_id: str) -> dict[str, Any]:
        """One getTaskResult call. ``status`` is ``processing``, ``ready`` or
        ``failed``; a failed task is returned, not raised."""
        return self._post(
            "getTaskResult",
            {"clientKey": self.api_key, "taskId": task_id},
            idempotent=True,
            allow_failed_task=True,
        )

    def get_balance(self) -> float:
        """Current account balance in USD."""
        body = self._post("getBalance", {"clientKey": self.api_key}, idempotent=True)
        return float(body.get("balance", 0.0))

    def report_correct(self, task_id: str) -> None:
        """Tell Capzy the target site ACCEPTED this solution. Optional, but it
        improves routing for your traffic."""
        self._post("reportCorrectCaptcha",
                   {"clientKey": self.api_key, "taskId": task_id}, idempotent=True)

    def report_incorrect(self, task_id: str) -> None:
        """Tell Capzy the target site REJECTED this solution."""
        self._post("reportIncorrectCaptcha",
                   {"clientKey": self.api_key, "taskId": task_id}, idempotent=True)

    # Internals

    def _post(self, path: str, body: Mapping[str, Any], *, idempotent: bool,
              allow_failed_task: bool = False) -> dict[str, Any]:
        attempt = 0
        while True:
            try:
                return self._post_once(path, body, allow_failed_task)
            except ApiError as exc:
                retry = exc.retryable
                error: CapzyError = exc
            except NetworkError as exc:
                retry = idempotent or getattr(exc, "_never_sent", False) \
                    or exc.status_code in (429, 503)
                error = exc
            if not retry or attempt >= self.max_retries:
                raise error
            attempt += 1
            time.sleep(min(8.0, 0.5 * 2 ** attempt) + random.uniform(0.0, 0.25))

    def _post_once(self, path: str, body: Mapping[str, Any],
                   allow_failed_task: bool) -> dict[str, Any]:
        url = urljoin(self.base_url, path)
        clean = {k: v for k, v in body.items() if v is not None}
        try:
            resp = self._session.post(url, json=clean, timeout=self.timeout)
        except requests.RequestException as exc:
            err = NetworkError(f"network error talking to {url}: {exc}")
            err._never_sent = _never_sent(exc)  # type: ignore[attr-defined]
            raise err from exc

        try:
            data = resp.json()
        except ValueError:
            raise NetworkError(
                f"expected JSON from {url} (HTTP {resp.status_code}): {resp.text[:200]}",
                status_code=resp.status_code,
            ) from None
        if not isinstance(data, dict):
            raise NetworkError(f"unexpected response from {url}: {data!r}"[:300],
                               status_code=resp.status_code)

        error_id = data.get("errorId", 0) or 0
        if error_id and not (allow_failed_task and data.get("status") == "failed"):
            raise ApiError(
                error_id=int(error_id),
                error_code=data.get("errorCode"),
                error_description=data.get("errorDescription"),
                recommended_task_type=data.get("recommendedTaskType"),
                raw=data,
            )
        if resp.status_code >= 400:
            raise NetworkError(f"HTTP {resp.status_code} from {url}: {resp.text[:200]}",
                               status_code=resp.status_code)
        return data


class AsyncCapzyClient:
    """asyncio version of :class:`CapzyClient` with the same arguments and
    methods, all awaitable::

        capzy = AsyncCapzyClient()
        solution = await capzy.solve(type="AntiTurnstileTaskProxyLess", ...)
    """

    def __init__(self, api_key: str | None = None, base_url: str = DEFAULT_BASE_URL,
                 timeout: float = DEFAULT_TIMEOUT, max_retries: int = DEFAULT_MAX_RETRIES,
                 session: requests.Session | None = None) -> None:
        self.sync = CapzyClient(api_key, base_url=base_url, timeout=timeout,
                                max_retries=max_retries, session=session)

    async def solve(self, *, type: str, poll_interval: float = DEFAULT_POLL_INTERVAL,
                    max_wait: float = DEFAULT_MAX_WAIT, **params: Any) -> Solution:
        """See :meth:`CapzyClient.solve`. Cancelling the coroutine stops polling."""
        created = await self.create_task(type=type, **params)
        if created.get("solution"):
            return Solution(created["solution"], task_id=created.get("taskId"),
                            cost=created.get("cost"))
        task_id = created.get("taskId")
        if not task_id:
            raise CapzyError("createTask did not return a taskId")
        server_timeout = created.get("timeout")
        if isinstance(server_timeout, (int, float)) and server_timeout > 0:
            max_wait = min(max_wait, float(server_timeout) + 5.0)
        deadline = time.monotonic() + max_wait
        while True:
            started = time.monotonic()
            result = await self.get_task_result(task_id)
            status = result.get("status")
            if status == "ready":
                return Solution(result.get("solution") or {}, task_id=task_id,
                                cost=result.get("cost"))
            if status == "failed":
                raise TaskFailedError(task_id, result.get("errorCode"),
                                      result.get("errorDescription"))
            if time.monotonic() >= deadline:
                raise TaskTimeoutError(task_id, max_wait)
            await asyncio.sleep(max(0.0, poll_interval - (time.monotonic() - started)))

    async def create_task(self, *, type: str, **params: Any) -> dict[str, Any]:
        return await asyncio.to_thread(self.sync.create_task, type=type, **params)

    async def get_task_result(self, task_id: str) -> dict[str, Any]:
        return await asyncio.to_thread(self.sync.get_task_result, task_id)

    async def get_balance(self) -> float:
        return await asyncio.to_thread(self.sync.get_balance)

    async def report_correct(self, task_id: str) -> None:
        await asyncio.to_thread(self.sync.report_correct, task_id)

    async def report_incorrect(self, task_id: str) -> None:
        await asyncio.to_thread(self.sync.report_incorrect, task_id)
