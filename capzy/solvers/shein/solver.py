"""Solve the Shein risk captcha in your own browser session.

Shein's challenge page (``/risk/challenge``) is two steps: an "I am human"
checkbox, then an icon challenge ("click the following icons from left to
right"). One call handles both: it ticks the checkbox, captures the scene and
the reference bar, asks Capzy for the ordered click points, clicks them,
presses Confirm, and retries on a new challenge if Shein rejects the answer.
Regions that serve a slide puzzle instead are handled too.

Usage (Playwright async, Playwright sync or Selenium)::

    from capzy.solvers import shein

    outcome = await shein.solve(page)         # Playwright async
    outcome = shein.solve(page)               # Playwright sync, or a Selenium driver
"""

from __future__ import annotations

import random
from typing import Callable, Optional

from capzy.client import CapzyClient
from capzy.exceptions import ApiError, CapzyError
from capzy.solvers import _entry
from capzy.solvers._flow import Eval, Report, Screenshot, Sleep, Solve, data_url_b64
from capzy.solvers._motion import click, servo_drag
from capzy.solvers._outcome import Attempt, OnAttempt, SolveOutcome, notify
from capzy.solvers.shopee.solver import _EXTRACT_JS as _SLIDE_EXTRACT_JS
from capzy.solvers.shopee.solver import _PIECE_POS_JS, _STATE_JS

TASK_TYPE = "SheinCaptchaTask"

_WIDGET = ".captcha_click_wrapper"
_SCENE = ".pic_wrapper"
_BAR = ".pic_elg_wrapper"

_CHECKBOX_JS = r"""() => {
  const re = /^\s*(i am human|i'm human|verify you are human)\s*$/i;
  for (const el of document.querySelectorAll('label, span, div, button, p')) {
    if (el.children.length > 2) continue;
    if (!re.test(el.textContent || '')) continue;
    const r = el.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) return { x: r.x + Math.min(r.width / 2, 24), y: r.y + r.height / 2 };
  }
  return null;
}"""

_STATE_ICON_JS = r"""(sel) => {
  const w = document.querySelector(sel.widget);
  const visible = !!(w && w.getBoundingClientRect().width > 0);
  const box = (s) => { const el = document.querySelector(s); if (!el) return null;
    const r = el.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; };
  const confirm = document.querySelector('.captcha_click_confirm');
  const c = confirm ? confirm.getBoundingClientRect() : null;
  const img = document.querySelector(sel.scene + ' img');
  return { onChallenge: /risk\/challenge/.test(location.pathname), widget: visible,
           scene: box(sel.scene), confirm: c && c.width ? { x: c.x + c.width / 2, y: c.y + c.height / 2 } : null,
           sig: img ? (img.currentSrc || img.src || '').slice(-64) : '' };
}"""

_SEL = {"widget": _WIDGET, "scene": _SCENE}


def _state():
    try:
        return (yield Eval(_STATE_ICON_JS, _SEL)) or {}
    except Exception:
        return {"navigating": True}


def _slide_attempt(n: int, task_type: str, info: dict):
    attempt = Attempt(number=n, captcha_type="slide")
    sol = yield Solve(task_type, {"captcha_type": "slide",
                                  "image": data_url_b64(info["image"]) or info["image"],
                                  "piece_image": data_url_b64(info["pieceImage"]) or info["pieceImage"]})
    attempt.task_id = getattr(sol, "task_id", None)
    attempt.solution = dict(sol)
    prop = sol.get("slideXProportion", sol.get("slideProportion"))
    start = float(info["pieceStartX"])
    target = start + float(prop or 0) * float(info["natW"])
    s = info["slider"]
    yield from servo_drag(s["cx"], s["cy"], read_js=_PIECE_POS_JS, read_arg=None, start=start,
                          target=target, max_offset=max(20.0, float(info["dragWidth"])))
    yield Sleep(1.6)
    try:
        st = yield Eval(_STATE_JS)
    except Exception:
        st = {"present": False}
    attempt.passed = not st.get("present")
    return attempt


def _icon_attempt(n: int, task_type: str, wait_timeout: float):
    attempt = Attempt(number=n, captcha_type="icon")
    try:
        box = yield Eval(_CHECKBOX_JS)
    except Exception:
        box = None
    if box:
        yield from click(box["x"], box["y"])
        yield Sleep(2.0)

    st, waited = {}, 0.0
    while waited < wait_timeout:
        st = yield from _state()
        if st.get("widget") or st.get("navigating"):
            break
        if not st.get("onChallenge"):
            attempt.passed = True  # the checkbox alone was enough
            return attempt
        yield Sleep(0.5)
        waited += 0.5
    if not st.get("widget"):
        attempt.error = "icon challenge did not appear"
        return attempt

    yield Sleep(0.7)  # let the images finish painting
    scene = yield Screenshot(_SCENE)
    bar = yield Screenshot(_BAR)
    if not scene or not st.get("scene"):
        attempt.error = "could not capture the challenge"
        return attempt
    params = {"captcha_type": "select", "image": scene}
    if bar:
        params["bar"] = bar
    sol = yield Solve(task_type, params)
    attempt.task_id = getattr(sol, "task_id", None)
    attempt.solution = dict(sol)
    b = st["scene"]
    pts = [(b["x"] + float(p["proportionX"]) * b["w"], b["y"] + float(p["proportionY"]) * b["h"])
           for p in sol.get("proportionalPoints") or []]
    if not pts:
        attempt.error = "the answer had no click points"
        return attempt
    for x, y in pts:
        yield from click(x, y)
        yield Sleep(random.uniform(0.35, 0.7))
    if st.get("confirm"):
        yield from click(st["confirm"]["x"], st["confirm"]["y"])
    yield Sleep(2.2)
    after = yield from _state()
    attempt.passed = bool(after.get("navigating") or not after.get("onChallenge")
                          or not after.get("widget"))
    return attempt


def flow(*, max_attempts: int = 3, wait_timeout: float = 15.0, task_type: str = TASK_TYPE,
         on_attempt: OnAttempt = None):
    """The Shein solve loop as a command generator. See :func:`solve`."""
    outcome = SolveOutcome(status="failed")
    for n in range(1, max_attempts + 1):
        try:
            slide = yield Eval(_SLIDE_EXTRACT_JS)
        except Exception:
            slide = None
        st = yield from _state()
        if n == 1 and not (slide and slide.get("found")) and not st.get("onChallenge") \
                and not st.get("widget"):
            outcome.status = "no_captcha"
            return outcome
        try:
            if slide and slide.get("ok"):
                outcome.captcha_type = "slide"
                attempt = yield from _slide_attempt(n, task_type, slide)
            else:
                outcome.captcha_type = "icon"
                attempt = yield from _icon_attempt(n, task_type, wait_timeout)
        except ApiError as exc:
            if exc.error_code in _entry.FATAL_ERROR_CODES:
                raise
            attempt = Attempt(number=n, captcha_type=outcome.captcha_type, error=str(exc))
        except CapzyError as exc:
            attempt = Attempt(number=n, captcha_type=outcome.captcha_type, error=str(exc))
        if not attempt.passed and not attempt.error:
            attempt.error = "rejected by Shein"
        if attempt.task_id:
            yield Report(attempt.task_id, attempt.passed)
        outcome.attempts.append(attempt)
        keep_going = notify(on_attempt, attempt)
        if attempt.passed:
            outcome.status = "solved"
            return outcome
        if not keep_going:
            return outcome
        yield Sleep(1.0)
    return outcome


# Public entry points -------------------------------------------------------

_DOC_ARGS = """
    Args:
        api_key: your Capzy key. Defaults to the CAPZY_API_KEY environment variable.
        client: an existing ``CapzyClient`` / ``AsyncCapzyClient`` to reuse.
        max_attempts: how many challenges to try before giving up (default 3).
        wait_timeout: seconds to wait for the icon challenge to appear (default 15).
        on_attempt: called with each :class:`~capzy.solvers.Attempt`. Return
            False from it to stop retrying.
        report: tell Capzy whether each answer was accepted (default True).
        task_type: Capzy task type (default ``SheinCaptchaTask``).
        solve_fn: replace the API call, for tests.

    Returns:
        A :class:`~capzy.solvers.SolveOutcome`, truthy when solved.
"""


async def solve_playwright_async(
    page, *, api_key: Optional[str] = None, client: Optional[CapzyClient] = None,
    max_attempts: int = 3, wait_timeout: float = 15.0, on_attempt: OnAttempt = None,
    report: bool = True, task_type: str = TASK_TYPE,
    solve_fn: Optional[Callable[..., dict]] = None, retries: Optional[int] = None,
) -> SolveOutcome:
    """Solve the Shein captcha on a Playwright async ``page``.""" + _DOC_ARGS
    f = flow(max_attempts=_entry.attempts_arg(max_attempts, retries), wait_timeout=wait_timeout,
             task_type=task_type, on_attempt=on_attempt)
    return await _entry.run_playwright_async(page, f, api_key=api_key, client=client,
                                             solve_fn=solve_fn, report=report)


def solve_playwright(
    page, *, api_key: Optional[str] = None, client: Optional[CapzyClient] = None,
    max_attempts: int = 3, wait_timeout: float = 15.0, on_attempt: OnAttempt = None,
    report: bool = True, task_type: str = TASK_TYPE,
    solve_fn: Optional[Callable[..., dict]] = None, retries: Optional[int] = None,
) -> SolveOutcome:
    """Solve the Shein captcha on a Playwright sync ``page``.""" + _DOC_ARGS
    f = flow(max_attempts=_entry.attempts_arg(max_attempts, retries), wait_timeout=wait_timeout,
             task_type=task_type, on_attempt=on_attempt)
    return _entry.run_playwright(page, f, api_key=api_key, client=client,
                                 solve_fn=solve_fn, report=report)


def solve_selenium(
    driver, *, api_key: Optional[str] = None, client: Optional[CapzyClient] = None,
    max_attempts: int = 3, wait_timeout: float = 15.0, on_attempt: OnAttempt = None,
    report: bool = True, task_type: str = TASK_TYPE,
    solve_fn: Optional[Callable[..., dict]] = None, retries: Optional[int] = None,
) -> SolveOutcome:
    """Solve the Shein captcha in a Selenium ``driver``.""" + _DOC_ARGS
    f = flow(max_attempts=_entry.attempts_arg(max_attempts, retries), wait_timeout=wait_timeout,
             task_type=task_type, on_attempt=on_attempt)
    return _entry.run_selenium(driver, f, api_key=api_key, client=client,
                               solve_fn=solve_fn, report=report)


def solve(page_or_driver, **kwargs):
    """Solve the Shein captcha on a Playwright page (sync or async) or a
    Selenium driver. With a Playwright async page, ``await`` the result."""
    kind = _entry.driver_kind(page_or_driver)
    if kind == "selenium":
        return solve_selenium(page_or_driver, **kwargs)
    if kind == "playwright_async":
        return solve_playwright_async(page_or_driver, **kwargs)
    return solve_playwright(page_or_driver, **kwargs)
