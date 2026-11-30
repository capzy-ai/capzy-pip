"""Internal: the small command protocol every browser solver is written in.

A site's solve logic is a generator that yields commands (run this JavaScript,
move the mouse, wait, ask Capzy for an answer...) and receives each command's
result back. Thin runners execute those commands against Playwright (async or
sync) or Selenium. Each site's logic therefore exists once, and every driver
behaves identically.

If a command raises (for example the page navigated away mid-evaluate, or the
task could not be solved), the runner throws that exception back into the
generator at the ``yield`` so the flow can decide what to do with it.
"""

from __future__ import annotations

import asyncio
import base64
import time
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable, Generator, Optional

from capzy.client import CapzyClient

# Commands ---------------------------------------------------------------


@dataclass(frozen=True)
class Eval:
    """Evaluate a JavaScript function expression ``(arg) => ...`` in the page."""
    script: str
    arg: Any = None


@dataclass(frozen=True)
class Move:
    """Move the mouse to viewport CSS coordinates."""
    x: float
    y: float


@dataclass(frozen=True)
class Down:
    """Press the left mouse button at the current position."""


@dataclass(frozen=True)
class Up:
    """Release the left mouse button."""


@dataclass(frozen=True)
class Path:
    """Move through ``(x, y, pause_seconds)`` points without reading anything
    back. Runners send it in one batch where the driver allows."""
    points: tuple


@dataclass(frozen=True)
class Sleep:
    seconds: float


@dataclass(frozen=True)
class FetchImage:
    """Return the base64 bytes (no ``data:`` prefix) of an image URL, or None."""
    src: str


@dataclass(frozen=True)
class Screenshot:
    """Return a base64 PNG of the first element matching ``selector``, or None."""
    selector: str


@dataclass(frozen=True)
class Solve:
    """Create a Capzy task and wait for it. Returns a ``Solution``."""
    type: str
    params: dict


@dataclass(frozen=True)
class Report:
    """Report a task's outcome to Capzy. Best effort, never raises."""
    task_id: str
    correct: bool


Flow = Generator[Any, Any, Any]

_FETCH_JS = """async (u) => { try {
  const r = await fetch(u, { credentials: 'include' });
  if (!r.ok) return null;
  const b = new Uint8Array(await r.arrayBuffer());
  let s = ''; for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode.apply(null, b.subarray(i, i + 8192));
  return btoa(s);
} catch (e) { return null; } }"""


def data_url_b64(src: str) -> Optional[str]:
    """The base64 payload of a ``data:`` URL, else None."""
    if isinstance(src, str) and src.startswith("data:") and "," in src:
        return src.split(",", 1)[1]
    return None


def _http_get_b64(src: str, user_agent: Optional[str]) -> Optional[str]:
    try:
        req = urllib.request.Request(src, headers={"User-Agent": user_agent or "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:  # noqa: S310 (image URL from the page)
            return base64.b64encode(resp.read()).decode()
    except Exception:
        return None


def resolve_solver(api_key: Optional[str], client: Optional[CapzyClient],
                   solve_fn: Optional[Callable[..., dict]]):
    """Return ``(solve, report)`` callables from the caller's arguments.

    Precedence: an explicit ``solve_fn`` (used in tests), then ``client``,
    then a new client from ``api_key`` or the CAPZY_API_KEY environment variable.
    """
    if solve_fn is not None:
        return solve_fn, (lambda task_id, correct: None)
    cl = client or CapzyClient(api_key)

    def report(task_id: str, correct: bool) -> None:
        try:
            (cl.report_correct if correct else cl.report_incorrect)(task_id)
        except Exception:
            pass

    return cl.solve, report


# Runners ----------------------------------------------------------------


def run_sync(flow: Flow, driver: "_SyncDriver", solve: Callable[..., dict],
             report: Callable[[str, bool], None]) -> Any:
    result: Any = None
    error: Optional[BaseException] = None
    while True:
        try:
            cmd = flow.throw(error) if error is not None else flow.send(result)
        except StopIteration as stop:
            return stop.value
        result, error = None, None
        try:
            if isinstance(cmd, Solve):
                result = solve(type=cmd.type, **cmd.params)
            elif isinstance(cmd, Report):
                report(cmd.task_id, cmd.correct)
            else:
                result = driver.execute(cmd)
        except Exception as exc:  # handed back to the flow
            error = exc


async def run_async(flow: Flow, driver: "_AsyncDriver", solve: Callable[..., dict],
                    report: Callable[[str, bool], None]) -> Any:
    result: Any = None
    error: Optional[BaseException] = None
    while True:
        try:
            cmd = flow.throw(error) if error is not None else flow.send(result)
        except StopIteration as stop:
            return stop.value
        result, error = None, None
        try:
            if isinstance(cmd, Solve):
                # The SDK client is synchronous; keep the event loop free while
                # it polls so the page keeps running.
                result = await asyncio.to_thread(solve, type=cmd.type, **cmd.params)
            elif isinstance(cmd, Report):
                await asyncio.to_thread(report, cmd.task_id, cmd.correct)
            else:
                result = await driver.execute(cmd)
        except Exception as exc:
            error = exc


# Drivers ----------------------------------------------------------------


class _AsyncDriver:
    """Playwright async API (``playwright.async_api.Page``)."""

    def __init__(self, page) -> None:
        self.page = page

    async def execute(self, cmd):
        page = self.page
        if isinstance(cmd, Eval):
            return await page.evaluate(cmd.script, cmd.arg)
        if isinstance(cmd, Move):
            return await page.mouse.move(cmd.x, cmd.y)
        if isinstance(cmd, Down):
            return await page.mouse.down()
        if isinstance(cmd, Up):
            return await page.mouse.up()
        if isinstance(cmd, Path):
            for x, y, pause in cmd.points:
                await page.mouse.move(x, y)
                if pause > 0:
                    await asyncio.sleep(pause)
            return None
        if isinstance(cmd, Sleep):
            return await asyncio.sleep(cmd.seconds)
        if isinstance(cmd, FetchImage):
            b64 = data_url_b64(cmd.src)
            if b64 or not cmd.src:
                return b64
            try:  # browser-context request: same cookies + proxy, no CORS
                resp = await page.context.request.get(cmd.src, timeout=15000)
                if resp.ok:
                    return base64.b64encode(await resp.body()).decode()
            except Exception:
                pass
            return await page.evaluate(_FETCH_JS, cmd.src)
        if isinstance(cmd, Screenshot):
            loc = page.locator(cmd.selector).first
            if await loc.count() == 0:
                return None
            return base64.b64encode(await loc.screenshot()).decode()
        raise TypeError(f"unknown command {cmd!r}")


class _SyncDriver:
    """Base for synchronous drivers."""

    def execute(self, cmd):  # pragma: no cover - overridden
        raise NotImplementedError


class _PlaywrightSyncDriver(_SyncDriver):
    """Playwright sync API (``playwright.sync_api.Page``)."""

    def __init__(self, page) -> None:
        self.page = page

    def execute(self, cmd):
        page = self.page
        if isinstance(cmd, Eval):
            return page.evaluate(cmd.script, cmd.arg)
        if isinstance(cmd, Move):
            return page.mouse.move(cmd.x, cmd.y)
        if isinstance(cmd, Down):
            return page.mouse.down()
        if isinstance(cmd, Up):
            return page.mouse.up()
        if isinstance(cmd, Path):
            for x, y, pause in cmd.points:
                page.mouse.move(x, y)
                if pause > 0:
                    time.sleep(pause)
            return None
        if isinstance(cmd, Sleep):
            return time.sleep(cmd.seconds)
        if isinstance(cmd, FetchImage):
            b64 = data_url_b64(cmd.src)
            if b64 or not cmd.src:
                return b64
            try:
                resp = page.context.request.get(cmd.src, timeout=15000)
                if resp.ok:
                    return base64.b64encode(resp.body()).decode()
            except Exception:
                pass
            return page.evaluate(_FETCH_JS, cmd.src)
        if isinstance(cmd, Screenshot):
            loc = page.locator(cmd.selector).first
            if loc.count() == 0:
                return None
            return base64.b64encode(loc.screenshot()).decode()
        raise TypeError(f"unknown command {cmd!r}")


class _SeleniumDriver(_SyncDriver):
    """Selenium 4 WebDriver."""

    def __init__(self, driver) -> None:
        self.driver = driver

    def _actions(self):
        from selenium.webdriver.common.actions.action_builder import ActionBuilder
        # duration=0: Selenium's default makes every pointer move take 250 ms.
        return ActionBuilder(self.driver, duration=0)

    def execute(self, cmd):
        d = self.driver
        if isinstance(cmd, Eval):
            return d.execute_script(f"return ({cmd.script})(arguments[0]);", cmd.arg)
        if isinstance(cmd, Move):
            ab = self._actions()
            ab.pointer_action.move_to_location(round(cmd.x), round(cmd.y))
            return ab.perform()
        if isinstance(cmd, Down):
            ab = self._actions()
            ab.pointer_action.pointer_down()
            return ab.perform()
        if isinstance(cmd, Up):
            ab = self._actions()
            ab.pointer_action.pointer_up()
            return ab.perform()
        if isinstance(cmd, Path):
            if not cmd.points:
                return None
            ab = self._actions()
            src = ab.pointer_action.source
            for x, y, pause in cmd.points:
                # Spread each segment over its pause so the browser sees a
                # continuous motion instead of a jump followed by a wait.
                src.create_pointer_move(duration=max(1, int(pause * 1000)),
                                        x=round(x), y=round(y), origin="viewport")
            return ab.perform()
        if isinstance(cmd, Sleep):
            return time.sleep(cmd.seconds)
        if isinstance(cmd, FetchImage):
            b64 = data_url_b64(cmd.src)
            if b64 or not cmd.src:
                return b64
            got = None
            try:
                got = d.execute_script(f"return ({_FETCH_JS})(arguments[0]);", cmd.src)
            except Exception:
                pass
            if got:
                return got
            ua = None
            try:
                ua = d.execute_script("return navigator.userAgent;")
            except Exception:
                pass
            return _http_get_b64(cmd.src, ua)
        if isinstance(cmd, Screenshot):
            from selenium.webdriver.common.by import By
            els = d.find_elements(By.CSS_SELECTOR, cmd.selector)
            return els[0].screenshot_as_base64 if els else None
        raise TypeError(f"unknown command {cmd!r}")


def is_async_page(page) -> bool:
    """True for a Playwright async Page (its methods return coroutines)."""
    return asyncio.iscoroutinefunction(getattr(page, "evaluate", None))
