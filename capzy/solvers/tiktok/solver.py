"""Solve the TikTok / ByteDance captcha in your own browser session.

One call finds the captcha on the page, sends the challenge images to Capzy,
performs the drag or clicks with human-like motion, checks whether TikTok
accepted it, and retries on a fresh challenge when it did not. All four
current challenge types are detected automatically:

* ``whirl``  (rotate): drag the slider until the inner disc lines up.
* ``slide``  (puzzle): drag the piece into the gap.
* ``3d``     (shapes): click the two identical objects, then Confirm.
* ``icon``   (select): click the icons the instruction asks for, then Confirm.

The same captcha protects CapCut, Lark and Douyin, so this works there too.

Usage (Playwright async, Playwright sync or Selenium)::

    from capzy.solvers import tiktok

    outcome = await tiktok.solve(page)        # Playwright async
    outcome = tiktok.solve(page)              # Playwright sync, or a Selenium driver
    if outcome:
        print("solved in", len(outcome.attempts), "attempt(s)")
"""

from __future__ import annotations

import random
from typing import Any, Callable, Optional

from capzy.client import CapzyClient
from capzy.exceptions import ApiError, CapzyError
from capzy.solvers import _entry
from capzy.solvers._flow import Eval, FetchImage, Report, Sleep, Solve
from capzy.solvers._motion import click, open_loop_drag, servo_drag
from capzy.solvers._outcome import Attempt, OnAttempt, SolveOutcome, notify

TASK_TYPE = "TikTokCaptchaTaskProxyLess"

_TYPE_ALIASES = {
    "whirl": "whirl", "rotate": "whirl",
    "slide": "slide", "puzzle": "slide",
    "3d": "3d", "shapes": "3d",
    "icon": "icon", "select": "icon",
}

# Finds the captcha root. Current TikTok renders
# <div id="captcha-verify-container-main-page" aria-modal="true" role="main">
# with utility classes only, so ids and stable button ids come first and the
# older class names are kept as fallbacks.
_ROOT_JS = r"""
const hashOf = (s) => { let x = 2166136261; for (let i = 0; i < s.length; i += 7) { x ^= s.charCodeAt(i); x = Math.imul(x, 16777619); } return (x >>> 0).toString(36) + '.' + s.length; };
const q = (s, r) => { try { return (r || document).querySelector(s); } catch (e) { return null; } };
const findRoot = () => {
  let root = q('[id^="captcha-verify-container"]') || q('#captcha_container')
    || q('.captcha-verify-container') || q('[class*="captcha_verify_container"]')
    || q('[class*="captcha-verify-container"]');
  if (!root) {
    const a = q('#captcha_slide_button, #captcha_refresh_button, .secsdk-captcha-drag-icon, #captcha-verify-image');
    if (a) root = a.closest('[aria-modal="true"], [role="dialog"], [role="main"]') || a.parentElement;
  }
  if (!root) return null;
  const r = root.getBoundingClientRect();
  return (r.width > 2 && r.height > 2) ? root : null;
};
const imagesOf = (root) => [...root.querySelectorAll('img')]
  .map(el => ({ el, src: el.currentSrc || el.src || '', b: el.getBoundingClientRect() }))
  .filter(o => o.src && o.b.width > 20 && o.b.height > 20)
  .sort((a, b) => (b.b.width * b.b.height) - (a.b.width * a.b.height));
"""

_DETECT_JS = "() => {" + _ROOT_JS + r"""
  const root = findRoot();
  if (!root) return { found: false };
  const box = (el) => { const r = el.getBoundingClientRect();
    return { x: r.x, y: r.y, w: r.width, h: r.height, cx: r.x + r.width / 2, cy: r.y + r.height / 2 }; };
  const text = (root.innerText || '').trim();
  const instruction = (text.split('\n').find(l => l.trim().length > 3) || '').trim();
  const imgs = imagesOf(root);
  const sig = imgs.map(o => hashOf(o.src)).join('|');
  const done = /verification (complete|successful|passed)|verified successfully/i.test(text);
  let handleEl = q('#captcha_slide_button', root) || q('.secsdk-captcha-drag-icon', root)
    || q('div[draggable="true"]', root);
  if (handleEl && handleEl.getBoundingClientRect().width < 2) handleEl = null;
  const base = { found: true, sig, done, instruction, images: imgs.length };

  if (handleEl && imgs.length) {
    const handle = box(handleEl);
    let track = null, t = handleEl.parentElement;
    for (let i = 0; i < 6 && t; i++) {
      const r = t.getBoundingClientRect();
      if (r.width > handle.w * 1.4) { track = { x: r.x, y: r.y, w: r.width, h: r.height }; break; }
      t = t.parentElement;
    }
    track = track || { x: handle.x, y: handle.y, w: handle.w, h: handle.h };
    const big = imgs[0], small = imgs[imgs.length - 1];
    const wide = big.b.width / Math.max(1, big.b.height) > 1.3;
    if (wide || imgs.length === 1) {
      return Object.assign(base, { type: 'slide', handle, track,
        bgSrc: big.src, bgBox: box(big.el),
        pieceSrc: imgs.length > 1 ? small.src : '', pieceBox: imgs.length > 1 ? box(small.el) : null });
    }
    return Object.assign(base, { type: 'whirl', handle, track,
      outerSrc: big.src, innerSrc: small.src });
  }

  if (imgs.length) {
    const im = imgs[0];
    const shapes = /same shape|same object|identical|two objects|相同/i.test(text);
    return Object.assign(base, { type: shapes ? '3d' : 'icon', imgSrc: im.src, imgBox: box(im.el) });
  }
  return { found: false };
}"""

# Rendered centre-x of the slide piece, read during the drag.
_PIECE_X_JS = "() => {" + _ROOT_JS + r"""
  const root = findRoot();
  if (!root) return null;
  const imgs = imagesOf(root);
  if (imgs.length < 2) return null;
  const b = imgs[imgs.length - 1].b;
  return { x: b.x + b.width / 2 };
}"""

# The Confirm / Submit button of the click challenges.
_CONFIRM_JS = "() => {" + _ROOT_JS + r"""
  const root = findRoot();
  if (!root) return null;
  for (const b of root.querySelectorAll('button, [role="button"]')) {
    const label = (b.textContent || '').trim();
    const cls = (b.className && b.className.baseVal === undefined) ? String(b.className) : '';
    if (/^(confirm|submit|verify|ok|确认|提交)$/i.test(label) || /submit/i.test(cls)) {
      const r = b.getBoundingClientRect();
      if (r.width < 4) continue;
      return { x: r.x + r.width / 2, y: r.y + r.height / 2,
               disabled: b.disabled || b.getAttribute('aria-disabled') === 'true' };
    }
  }
  return null;
}"""

_REFRESH_JS = "() => {" + _ROOT_JS + r"""
  const root = findRoot() || document;
  const el = q('#captcha_refresh_button', root) || q('[id*="captcha"][id*="refresh"]', root)
    || q('[aria-label*="efresh"]', root);
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return r.width > 0 ? { x: r.x + r.width / 2, y: r.y + r.height / 2 } : null;
}"""


class _Skip(CapzyError):
    """An attempt could not be performed (for example the images could not be read)."""


# Geometry: device-independent answers -> pixels on this page.

def whirl_distance(solution: dict, travel: float) -> float:
    """Handle drag for the rotate challenge: ``travel * angle / 360``."""
    if solution.get("angle") is not None and travel > 0:
        d = travel * float(solution["angle"]) / 360.0
    elif solution.get("slideProportion") is not None and travel > 0:
        d = travel * float(solution["slideProportion"])
    else:
        d = float(solution.get("distance") or 0.0)
    return max(0.0, min(travel if travel > 0 else d, d))


def slide_travel(solution: dict, bg_width: float) -> float:
    """How far the piece must move, in rendered px: ``slideXProportion * width``."""
    prop = solution.get("slideXProportion", solution.get("slideProportion"))
    if prop is not None and bg_width:
        return float(prop) * float(bg_width)
    return float(solution.get("distance") or 0.0)


def click_points(solution: dict, box: dict) -> list[tuple[float, float]]:
    """Ordered on-page click points from a 3d or icon solution."""
    x, y, w, h = box["x"], box["y"], box["w"], box["h"]
    pts: list[tuple[float, float]] = []
    for p in solution.get("proportionalPoints") or []:
        pts.append((x + float(p["proportionX"]) * w, y + float(p["proportionY"]) * h))
    if not pts:
        for a, b in (("pointOneProportionX", "pointOneProportionY"),
                     ("pointTwoProportionX", "pointTwoProportionY")):
            if solution.get(a) is not None and solution.get(b) is not None:
                pts.append((x + float(solution[a]) * w, y + float(solution[b]) * h))
    return pts


# Flow ---------------------------------------------------------------------

def _wait_for_captcha(timeout: float):
    waited = 0.0
    while True:
        try:
            info = yield Eval(_DETECT_JS)
        except Exception:
            info = None
        if info and info.get("found"):
            return info
        if waited >= timeout:
            return None
        yield Sleep(0.5)
        waited += 0.5


def _verdict(sig: str, timeout: float = 5.0):
    """'passed' (captcha gone), 'changed' (a new challenge loaded) or 'same'."""
    waited, errors = 0.0, 0
    yield Sleep(1.2)
    while waited < timeout:
        try:
            info = yield Eval(_DETECT_JS)
            errors = 0
        except Exception:  # the page is navigating: TikTok moved on
            errors += 1
            if errors >= 2:
                return "passed"
            info = {"found": True, "sig": sig}
        if not info.get("found") or info.get("done"):
            return "passed"
        if info.get("sig") != sig and info.get("images"):
            return "changed"
        yield Sleep(0.4)
        waited += 0.4
    return "same"


def _refresh(sig: str):
    """Click the refresh button and wait for a different challenge."""
    try:
        btn = yield Eval(_REFRESH_JS)
    except Exception:
        btn = None
    if not btn:
        return
    yield from click(btn["x"], btn["y"])
    for _ in range(12):
        yield Sleep(0.4)
        try:
            info = yield Eval(_DETECT_JS)
        except Exception:
            return
        if not info.get("found") or (info.get("sig") != sig and info.get("images")):
            return


def _act(kind: str, info: dict, task_type: str, attempt: Attempt):
    """Solve the challenge described by ``info`` and perform the answer."""
    def record(sol):
        attempt.task_id = getattr(sol, "task_id", None)
        attempt.solution = dict(sol)

    if kind == "whirl":
        outer = yield FetchImage(info["outerSrc"])
        inner = yield FetchImage(info["innerSrc"])
        if not (outer and inner):
            raise _Skip("could not read the rotate images")
        travel = float(info["track"]["w"]) - float(info["handle"]["w"])
        sol = yield Solve(task_type, {"captcha_type": "whirl", "outer_image": outer,
                                      "inner_image": inner, "slider_width": round(travel)})
        record(sol)
        h = info["handle"]
        yield from open_loop_drag(h["cx"], h["cy"], whirl_distance(sol, travel))

    elif kind == "slide":
        bg = yield FetchImage(info["bgSrc"])
        piece = (yield FetchImage(info["pieceSrc"])) if info.get("pieceSrc") else None
        if not bg:
            raise _Skip("could not read the puzzle image")
        bg_w = float(info["bgBox"]["w"])
        params = {"captcha_type": "slide", "image": bg, "puzzle_width": round(bg_w)}
        if piece:
            params["piece_image"] = piece
        sol = yield Solve(task_type, params)
        record(sol)
        travel = slide_travel(sol, bg_w)
        h, track = info["handle"], info["track"]
        max_offset = max(10.0, float(track["w"]) - float(h["w"]))
        if info.get("pieceBox"):
            start = float(info["pieceBox"]["cx"])
            yield from servo_drag(h["cx"], h["cy"], read_js=_PIECE_X_JS, read_arg=None,
                                  start=start, target=start + travel, max_offset=max_offset)
        else:
            yield from open_loop_drag(h["cx"], h["cy"], min(travel, max_offset))

    elif kind in ("3d", "icon"):
        img = yield FetchImage(info["imgSrc"])
        if not img:
            raise _Skip("could not read the challenge image")
        params: dict[str, Any] = {"captcha_type": kind, "image": img}
        if kind == "icon" and info.get("instruction"):
            params["question"] = info["instruction"]
        sol = yield Solve(task_type, params)
        record(sol)
        pts = click_points(sol, info["imgBox"])
        if not pts:
            raise _Skip("the answer had no click points")
        for x, y in pts:
            yield from click(x, y)
            yield Sleep(random.uniform(0.3, 0.7))
        for _ in range(12):  # Confirm enables once the selections register
            try:
                btn = yield Eval(_CONFIRM_JS)
            except Exception:
                btn = None
            if btn and not btn.get("disabled"):
                yield from click(btn["x"], btn["y"])
                break
            yield Sleep(0.4)
    else:
        raise _Skip(f"unsupported captcha type {kind!r}")


def flow(*, captcha_type: Optional[str] = None, max_attempts: int = 3,
         wait_timeout: float = 15.0, refresh: bool = True, task_type: str = TASK_TYPE,
         on_attempt: OnAttempt = None):
    """The TikTok solve loop as a command generator. See :func:`solve`."""
    forced = _TYPE_ALIASES.get((captcha_type or "").lower()) if captcha_type else None
    if captcha_type and not forced:
        raise ValueError(f"captcha_type must be one of {sorted(set(_TYPE_ALIASES))}")
    outcome = SolveOutcome(status="failed")
    for n in range(1, max_attempts + 1):
        info = yield from _wait_for_captcha(wait_timeout if n == 1 else 6.0)
        if not info:
            # Nothing on screen: either there never was a captcha, or the
            # previous answer was accepted after our verdict window closed.
            if n == 1:
                outcome.status = "no_captcha"
            else:
                outcome.status = "solved"
                outcome.attempts[-1].passed = True
                outcome.attempts[-1].error = None
            return outcome

        kind = forced or info["type"]
        outcome.captcha_type = kind
        attempt = Attempt(number=n, captcha_type=kind)
        verdict = None
        try:
            yield from _act(kind, info, task_type, attempt)
        except ApiError as exc:
            if exc.error_code in _entry.FATAL_ERROR_CODES:
                raise
            attempt.error = str(exc)
        except CapzyError as exc:  # unsolvable, timeout, network, unreadable images
            attempt.error = str(exc)
        else:
            verdict = yield from _verdict(info["sig"])
            attempt.passed = verdict == "passed"
            if not attempt.passed:
                attempt.error = "rejected by TikTok"
            if attempt.task_id:
                yield Report(attempt.task_id, attempt.passed)

        outcome.attempts.append(attempt)
        keep_going = notify(on_attempt, attempt)
        if attempt.passed:
            outcome.status = "solved"
            return outcome
        if not keep_going:
            return outcome
        if n < max_attempts and refresh and verdict != "changed":
            yield from _refresh(info["sig"])
    return outcome


# Public entry points -------------------------------------------------------

_DOC_ARGS = """
    Args:
        api_key: your Capzy key. Defaults to the CAPZY_API_KEY environment variable.
        client: an existing ``CapzyClient`` / ``AsyncCapzyClient`` to reuse.
        captcha_type: force ``"whirl"``, ``"slide"``, ``"3d"`` or ``"icon"``
            instead of detecting it.
        max_attempts: how many challenges to try before giving up (default 3).
            Each attempt solves the challenge currently on screen; after a
            rejection the next attempt uses a fresh challenge.
        wait_timeout: seconds to wait for the captcha to appear (default 15).
        refresh: click TikTok's refresh button between attempts when the
            rejected challenge stays on screen (default True).
        on_attempt: called with each :class:`~capzy.solvers.Attempt`. Return
            False from it to stop retrying.
        report: tell Capzy whether each answer was accepted (default True).
            Reports are free and improve accuracy for your traffic.
        task_type: Capzy task type (default ``TikTokCaptchaTaskProxyLess``).
        solve_fn: replace the API call, for tests.

    Returns:
        A :class:`~capzy.solvers.SolveOutcome`, truthy when solved.

    Raises:
        ApiError: for problems retrying cannot fix (invalid key, empty
            balance). Unsolvable challenges are retried instead of raised.
"""


def _flow_kwargs(captcha_type, max_attempts, retries, wait_timeout, refresh,
                 task_type, on_attempt):
    return dict(captcha_type=captcha_type,
                max_attempts=_entry.attempts_arg(max_attempts, retries),
                wait_timeout=wait_timeout, refresh=refresh, task_type=task_type,
                on_attempt=on_attempt)


async def solve_playwright_async(
    page, *, api_key: Optional[str] = None, client: Optional[CapzyClient] = None,
    captcha_type: Optional[str] = None, max_attempts: int = 3, wait_timeout: float = 15.0,
    refresh: bool = True, on_attempt: OnAttempt = None, report: bool = True,
    task_type: str = TASK_TYPE, solve_fn: Optional[Callable[..., dict]] = None,
    retries: Optional[int] = None,
) -> SolveOutcome:
    """Solve the TikTok captcha on a Playwright async ``page``.""" + _DOC_ARGS
    f = flow(**_flow_kwargs(captcha_type, max_attempts, retries, wait_timeout, refresh,
                            task_type, on_attempt))
    return await _entry.run_playwright_async(page, f, api_key=api_key, client=client,
                                             solve_fn=solve_fn, report=report)


def solve_playwright(
    page, *, api_key: Optional[str] = None, client: Optional[CapzyClient] = None,
    captcha_type: Optional[str] = None, max_attempts: int = 3, wait_timeout: float = 15.0,
    refresh: bool = True, on_attempt: OnAttempt = None, report: bool = True,
    task_type: str = TASK_TYPE, solve_fn: Optional[Callable[..., dict]] = None,
    retries: Optional[int] = None,
) -> SolveOutcome:
    """Solve the TikTok captcha on a Playwright sync ``page``.""" + _DOC_ARGS
    f = flow(**_flow_kwargs(captcha_type, max_attempts, retries, wait_timeout, refresh,
                            task_type, on_attempt))
    return _entry.run_playwright(page, f, api_key=api_key, client=client,
                                 solve_fn=solve_fn, report=report)


def solve_selenium(
    driver, *, api_key: Optional[str] = None, client: Optional[CapzyClient] = None,
    captcha_type: Optional[str] = None, max_attempts: int = 3, wait_timeout: float = 15.0,
    refresh: bool = True, on_attempt: OnAttempt = None, report: bool = True,
    task_type: str = TASK_TYPE, solve_fn: Optional[Callable[..., dict]] = None,
    retries: Optional[int] = None,
) -> SolveOutcome:
    """Solve the TikTok captcha in a Selenium ``driver``.""" + _DOC_ARGS
    f = flow(**_flow_kwargs(captcha_type, max_attempts, retries, wait_timeout, refresh,
                            task_type, on_attempt))
    return _entry.run_selenium(driver, f, api_key=api_key, client=client,
                               solve_fn=solve_fn, report=report)


def solve(page_or_driver, **kwargs):
    """Solve the TikTok captcha on a Playwright page (sync or async) or a
    Selenium driver. With a Playwright async page, ``await`` the result.

    Takes the same keyword arguments as :func:`solve_playwright_async`.
    """
    kind = _entry.driver_kind(page_or_driver)
    if kind == "selenium":
        return solve_selenium(page_or_driver, **kwargs)
    if kind == "playwright_async":
        return solve_playwright_async(page_or_driver, **kwargs)
    return solve_playwright(page_or_driver, **kwargs)
