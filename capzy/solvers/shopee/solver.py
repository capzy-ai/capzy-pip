"""Solve the Shopee slider captcha in your own browser session.

Shopee shows a puzzle slider on login, checkout and when it suspects
scraping. The widget stamps two gap-like spots on the photo (the real gap and
a decoy), so one call here:

1. reads the puzzle and piece images straight from the page,
2. asks Capzy for the gap, which returns ranked candidates,
3. drags the handle while watching the piece, and releases when the piece
   sits on the gap (works on every Shopee region and screen size),
4. if Shopee rejects it and keeps the same puzzle, tries the next candidate
   at no extra cost, otherwise solves the new puzzle,
5. stops when Shopee accepts, or after ``max_attempts`` puzzles.

Usage (Playwright async, Playwright sync or Selenium)::

    from capzy.solvers import shopee

    outcome = await shopee.solve(page)        # Playwright async
    outcome = shopee.solve(page)              # Playwright sync, or a Selenium driver

Shopee is region-locked: browse each regional site (shopee.co.id, shopee.com.br,
shopee.tw, ...) from an IP in that country or the slider may never appear.
"""

from __future__ import annotations

from typing import Callable, Optional

from capzy.client import CapzyClient
from capzy.exceptions import ApiError, CapzyError
from capzy.solvers import _entry
from capzy.solvers._flow import Eval, Report, Sleep, Solve, data_url_b64
from capzy.solvers._motion import click, servo_drag
from capzy.solvers._outcome import Attempt, OnAttempt, SolveOutcome, notify

TASK_TYPE = "ShopeeSliderTaskProxyLess"

# Shared helpers: shadow-DOM aware lookup + the two widget generations
# ("image crawl" #sliderContainer and the modal puzzle aside[aria-modal]).
_LOCATE_JS = r"""
const hashOf = (s) => { let x = 2166136261; for (let i = 0; i < s.length; i += 7) { x ^= s.charCodeAt(i); x = Math.imul(x, 16777619); } return (x >>> 0).toString(36) + '.' + s.length; };
const deepQ = (sel) => {
  try {
    const hit = document.querySelector(sel);
    if (hit) return hit;
    const all = document.querySelectorAll('*');
    for (let i = 0; i < all.length; i++) {
      const sr = all[i].shadowRoot;
      if (sr) { const h = sr.querySelector(sel); if (h) return h; }
    }
  } catch (e) {}
  return null;
};
const locate = () => {
  const modal = deepQ('aside[aria-modal="true"]');
  if (deepQ('#NEW_CAPTCHA') || deepQ('#captchaMask') || deepQ('#sliderContainer')) {
    return { kind: 'image_crawl',
      puzzle: deepQ('.DfwepB') || deepQ('#puzzleContainer canvas[draggable="false"]')
        || deepQ('#puzzleContainer img[draggable="false"]'),
      piece: deepQ('#puzzleImgComponent') || deepQ('#puzzleContainer canvas[draggable="true"]')
        || deepQ('#puzzleContainer img[draggable="true"]'),
      slider: deepQ('#sliderContainer > div > div') || deepQ('#sliderContainer') };
  }
  if (modal) {
    const puzzle = modal.querySelector('canvas[draggable="false"], img[draggable="false"]');
    const piece = modal.querySelector('canvas[draggable="true"], img[draggable="true"]');
    if (puzzle && piece) {
      const slider = [...modal.querySelectorAll('div[style*="translateX"]')].find((d) => {
        const s = d.getAttribute('style') || '';
        return /translateX/.test(s) && !/translateY/.test(s) && d.offsetWidth > 0
          && d.offsetWidth <= 60 && d.offsetHeight <= 60;
      }) || null;
      return { kind: 'puzzle', puzzle, piece, slider };
    }
  }
  return null;
};
"""

_EXTRACT_JS = "() => {" + _LOCATE_JS + r"""
  const box = (el) => { const r = el.getBoundingClientRect();
    return { x: r.left, y: r.top, w: r.width, h: r.height, cx: r.left + r.width / 2, cy: r.top + r.height / 2 }; };
  const grab = (el) => {
    if (!el) return '';
    try {
      if (el.tagName === 'CANVAS') return el.toDataURL('image/png');
      if (el.tagName === 'IMG' && el.src) {
        if (el.src.indexOf('data:') === 0) return el.src;
        if (el.complete && el.naturalWidth > 0) {
          const c = document.createElement('canvas');
          c.width = el.naturalWidth; c.height = el.naturalHeight;
          c.getContext('2d').drawImage(el, 0, 0);
          return c.toDataURL('image/png');
        }
        return el.src;
      }
    } catch (e) { return ''; }
    return '';
  };
  const w = locate();
  if (!w) return { found: false };
  if (!w.puzzle || !w.piece) return { found: true, ok: false, reason: 'images not rendered yet' };
  if (!w.slider) return { found: true, ok: false, reason: 'slider handle not found' };
  const image = grab(w.puzzle), pieceImage = grab(w.piece);
  if (!image || !pieceImage) return { found: true, ok: false, reason: 'could not read the images' };
  const pz = box(w.puzzle), pc = box(w.piece), sl = box(w.slider);
  const natW = w.puzzle.width || w.puzzle.naturalWidth || pz.w;
  let trackW = 0, node = w.slider.parentElement;
  for (let i = 0; node && i < 5; i++, node = node.parentElement) {
    const tw = node.getBoundingClientRect().width;
    if (tw >= pz.w * 0.5) { trackW = tw; break; }
  }
  trackW = trackW || pz.w;
  return { found: true, ok: true, kind: w.kind, image, pieceImage, slider: sl,
           dragWidth: Math.max(0, trackW - sl.w), natW,
           pieceStartX: (pc.cx - pz.x) * natW / (pz.w || 1),
           sig: hashOf(image) };
}"""

# The piece's centre in puzzle-image pixels, read live while dragging.
_PIECE_POS_JS = "() => {" + _LOCATE_JS + r"""
  const w = locate();
  if (!w || !w.puzzle || !w.piece) return null;
  const b = w.puzzle.getBoundingClientRect(), p = w.piece.getBoundingClientRect();
  const natW = w.puzzle.width || w.puzzle.naturalWidth || b.width;
  return { x: (p.left + p.width / 2 - b.left) * natW / (b.width || 1) };
}"""

# Light check used while waiting for Shopee's verdict.
_STATE_JS = "() => {" + _LOCATE_JS + r"""
  const w = locate();
  if (!w || !w.puzzle) return { present: false };
  let sig = '';
  try {
    const src = w.puzzle.tagName === 'CANVAS' ? w.puzzle.toDataURL('image/png') : (w.puzzle.src || '');
    sig = hashOf(src);
  } catch (e) {}
  return { present: true, sig };
}"""

# The localized "see a new challenge" button.
_REFRESH_JS = "() => {" + r"""
  const re = /new challenge|refresh|reload|nuevo desaf|novo desafio|actualizar|换一|重新|새로|ใหม่|thử lại|muat ulang/i;
  const roots = [document];
  for (const el of document.querySelectorAll('*')) if (el.shadowRoot) roots.push(el.shadowRoot);
  for (const root of roots) {
    for (const b of root.querySelectorAll('button[aria-label], [role="button"][aria-label]')) {
      if (re.test(b.getAttribute('aria-label') || '')) {
        const r = b.getBoundingClientRect();
        if (r.width > 0) return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
      }
    }
  }
  return null;
}"""


def candidate_targets(solution: dict, nat_w: float, limit: int) -> list[float]:
    """Gap centres to try, best first, in puzzle-image pixels."""
    props: list[float] = []
    for c in solution.get("candidates") or []:
        p = c.get("proportion")
        if p is not None and all(abs(float(p) - q) * nat_w > 6 for q in props):
            props.append(float(p))
    first = solution.get("slideXProportion")
    if first is not None and all(abs(float(first) - q) * nat_w > 6 for q in props):
        props.insert(0, float(first))
    return [p * nat_w for p in props[:max(1, limit)]]


def _wait_for_widget(timeout: float):
    waited, last = 0.0, None
    while True:
        try:
            info = yield Eval(_EXTRACT_JS)
        except Exception:
            info = None
        if info and info.get("found") and info.get("ok"):
            return info, None
        if info and info.get("found"):
            last = info.get("reason")
        if waited >= timeout:
            return None, last
        yield Sleep(0.5)
        waited += 0.5


def _verdict(sig: str, timeout: float = 4.0):
    """'passed' (widget gone), 'changed' (new puzzle) or 'same' (puzzle kept)."""
    yield Sleep(1.4)
    waited, errors = 0.0, 0
    while waited < timeout:
        try:
            st = yield Eval(_STATE_JS)
            errors = 0
        except Exception:  # navigating: Shopee let us through
            errors += 1
            if errors >= 2:
                return "passed"
            st = {"present": True, "sig": sig}
        if not st.get("present"):
            return "passed"
        if st.get("sig") and st["sig"] != sig:
            return "changed"
        yield Sleep(0.4)
        waited += 0.4
    return "same"


def _refresh(sig: str):
    try:
        btn = yield Eval(_REFRESH_JS)
    except Exception:
        btn = None
    if not btn:
        return
    yield from click(btn["x"], btn["y"])
    for _ in range(10):
        yield Sleep(0.4)
        try:
            st = yield Eval(_STATE_JS)
        except Exception:
            return
        if not st.get("present") or (st.get("sig") and st["sig"] != sig):
            return


def flow(*, max_attempts: int = 4, candidates_per_puzzle: int = 2, wait_timeout: float = 15.0,
         refresh: bool = True, task_type: str = TASK_TYPE, on_attempt: OnAttempt = None):
    """The Shopee solve loop as a command generator. See :func:`solve`."""
    outcome = SolveOutcome(status="failed", captcha_type="slider")
    for n in range(1, max_attempts + 1):
        info, reason = yield from _wait_for_widget(wait_timeout if n == 1 else 6.0)
        if not info:
            if reason is None:  # no widget on the page at all
                if n == 1:
                    outcome.status = "no_captcha"
                else:
                    outcome.status = "solved"
                    outcome.attempts[-1].passed = True
                    outcome.attempts[-1].error = None
                return outcome
            attempt = Attempt(number=n, captcha_type="slider", error=f"widget not ready: {reason}")
            outcome.attempts.append(attempt)
            if not notify(on_attempt, attempt):
                return outcome
            continue

        attempt = Attempt(number=n, captcha_type="slider")
        try:
            sol = yield Solve(task_type, {"image": data_url_b64(info["image"]) or info["image"],
                                          "piece_image": data_url_b64(info["pieceImage"]) or info["pieceImage"]})
        except ApiError as exc:
            if exc.error_code in _entry.FATAL_ERROR_CODES:
                raise
            attempt.error = str(exc)
        except CapzyError as exc:
            attempt.error = str(exc)
        if attempt.error:
            outcome.attempts.append(attempt)
            if not notify(on_attempt, attempt):
                return outcome
            if n < max_attempts and refresh:
                yield from _refresh(info["sig"])
            continue

        task_id = getattr(sol, "task_id", None)
        targets = candidate_targets(sol, float(info["natW"]), candidates_per_puzzle)
        verdict, passed = "same", False
        for ci, target in enumerate(targets):
            if ci:  # a retry on the same puzzle reuses the answer: no new task
                yield Sleep(0.6)
                fresh, _ = yield from _wait_for_widget(3.0)
                if not fresh or fresh["sig"] != info["sig"]:
                    verdict = "changed" if fresh else verdict
                    break
                info = fresh
            attempt = Attempt(number=n, captcha_type="slider", task_id=task_id,
                              solution=dict(sol), candidate=ci)
            try:
                start = yield Eval(_PIECE_POS_JS)
            except Exception:
                start = None
            start_x = float((start or {}).get("x") or info["pieceStartX"])
            s = info["slider"]
            yield from servo_drag(s["cx"], s["cy"], read_js=_PIECE_POS_JS, read_arg=None,
                                  start=start_x, target=target,
                                  max_offset=max(20.0, float(info["dragWidth"])))
            verdict = yield from _verdict(info["sig"])
            attempt.passed = passed = verdict == "passed"
            if not passed:
                attempt.error = "rejected by Shopee"
            outcome.attempts.append(attempt)
            if not notify(on_attempt, attempt) and not passed:
                if task_id:
                    yield Report(task_id, False)
                return outcome
            if passed or verdict == "changed":
                break

        if task_id:
            yield Report(task_id, passed)
        if passed:
            outcome.status = "solved"
            return outcome
        if n < max_attempts and refresh and verdict == "same":
            yield from _refresh(info["sig"])
    return outcome


# Public entry points -------------------------------------------------------

_DOC_ARGS = """
    Args:
        api_key: your Capzy key. Defaults to the CAPZY_API_KEY environment variable.
        client: an existing ``CapzyClient`` / ``AsyncCapzyClient`` to reuse.
        max_attempts: how many puzzles to solve before giving up (default 4).
            Each one is a billed solve.
        candidates_per_puzzle: how many of Capzy's ranked gap positions to
            try on one puzzle while Shopee keeps showing it (default 2). Extra
            candidates reuse the same answer and cost nothing.
        wait_timeout: seconds to wait for the slider to appear (default 15).
        refresh: ask Shopee for a new puzzle after a rejected one stays on
            screen (default True).
        on_attempt: called with each :class:`~capzy.solvers.Attempt`. Return
            False from it to stop retrying.
        report: tell Capzy whether each answer was accepted (default True).
        task_type: Capzy task type (default ``ShopeeSliderTaskProxyLess``).
        solve_fn: replace the API call, for tests.

    Returns:
        A :class:`~capzy.solvers.SolveOutcome`, truthy when solved.

    Raises:
        ApiError: for problems retrying cannot fix (invalid key, empty balance).
"""


def _flow_kwargs(max_attempts, retries, candidates_per_puzzle, wait_timeout, refresh,
                 task_type, on_attempt):
    return dict(max_attempts=_entry.attempts_arg(max_attempts, retries),
                candidates_per_puzzle=candidates_per_puzzle, wait_timeout=wait_timeout,
                refresh=refresh, task_type=task_type, on_attempt=on_attempt)


async def solve_playwright_async(
    page, *, api_key: Optional[str] = None, client: Optional[CapzyClient] = None,
    max_attempts: int = 4, candidates_per_puzzle: int = 2, wait_timeout: float = 15.0,
    refresh: bool = True, on_attempt: OnAttempt = None, report: bool = True,
    task_type: str = TASK_TYPE, solve_fn: Optional[Callable[..., dict]] = None,
    retries: Optional[int] = None,
) -> SolveOutcome:
    """Solve the Shopee slider on a Playwright async ``page``.""" + _DOC_ARGS
    f = flow(**_flow_kwargs(max_attempts, retries, candidates_per_puzzle, wait_timeout,
                            refresh, task_type, on_attempt))
    return await _entry.run_playwright_async(page, f, api_key=api_key, client=client,
                                             solve_fn=solve_fn, report=report)


def solve_playwright(
    page, *, api_key: Optional[str] = None, client: Optional[CapzyClient] = None,
    max_attempts: int = 4, candidates_per_puzzle: int = 2, wait_timeout: float = 15.0,
    refresh: bool = True, on_attempt: OnAttempt = None, report: bool = True,
    task_type: str = TASK_TYPE, solve_fn: Optional[Callable[..., dict]] = None,
    retries: Optional[int] = None,
) -> SolveOutcome:
    """Solve the Shopee slider on a Playwright sync ``page``.""" + _DOC_ARGS
    f = flow(**_flow_kwargs(max_attempts, retries, candidates_per_puzzle, wait_timeout,
                            refresh, task_type, on_attempt))
    return _entry.run_playwright(page, f, api_key=api_key, client=client,
                                 solve_fn=solve_fn, report=report)


def solve_selenium(
    driver, *, api_key: Optional[str] = None, client: Optional[CapzyClient] = None,
    max_attempts: int = 4, candidates_per_puzzle: int = 2, wait_timeout: float = 15.0,
    refresh: bool = True, on_attempt: OnAttempt = None, report: bool = True,
    task_type: str = TASK_TYPE, solve_fn: Optional[Callable[..., dict]] = None,
    retries: Optional[int] = None,
) -> SolveOutcome:
    """Solve the Shopee slider in a Selenium ``driver``.""" + _DOC_ARGS
    f = flow(**_flow_kwargs(max_attempts, retries, candidates_per_puzzle, wait_timeout,
                            refresh, task_type, on_attempt))
    return _entry.run_selenium(driver, f, api_key=api_key, client=client,
                               solve_fn=solve_fn, report=report)


def solve(page_or_driver, **kwargs):
    """Solve the Shopee slider on a Playwright page (sync or async) or a
    Selenium driver. With a Playwright async page, ``await`` the result.

    Takes the same keyword arguments as :func:`solve_playwright_async`.
    """
    kind = _entry.driver_kind(page_or_driver)
    if kind == "selenium":
        return solve_selenium(page_or_driver, **kwargs)
    if kind == "playwright_async":
        return solve_playwright_async(page_or_driver, **kwargs)
    return solve_playwright(page_or_driver, **kwargs)

