"""Browser-solver tests against local mock widgets (tests/fixtures/*.html).

The mocks reproduce the structure and behaviour that matter: the live DOM
selectors, a piece geared non-linearly to the handle, rejections that either
keep or replace the puzzle, and a Confirm button that enables after two
clicks. The Capzy API is replaced by ``solve_fn`` so these run offline.

Every scenario runs on Playwright (sync and async) and Selenium. Drivers that
are not installed are skipped.
"""

import asyncio
import pathlib

import pytest

from capzy.client import Solution
from capzy.solvers import shopee, tiktok

FIXTURES = pathlib.Path(__file__).parent / "fixtures"


def url(name, **query):
    q = "&".join(f"{k}={v}" for k, v in query.items())
    return (FIXTURES / name).as_uri() + (f"?{q}" if q else "")


class FakeApi:
    """Stands in for CapzyClient.solve and records every call."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls = []

    def __call__(self, *, type, **params):
        self.calls.append((type, params))
        ans = self.answers[min(len(self.calls), len(self.answers)) - 1]
        return Solution(ans, task_id=f"task-{len(self.calls)}")


# Drivers -------------------------------------------------------------------

class PlaywrightSync:
    def __init__(self):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        try:
            self.browser = self.pw.chromium.launch()
        except Exception:
            self.pw.stop()  # otherwise its event loop keeps running and breaks asyncio tests
            raise
        self.page = self.browser.new_page(viewport={"width": 900, "height": 700})

    def open(self, u):
        self.page.goto(u)

    def run(self, module, **kw):
        return module.solve(self.page, **kw)

    def mock(self):
        return self.page.evaluate("() => window.MOCK")

    def close(self):
        self.browser.close()
        self.pw.stop()


class PlaywrightAsync:
    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self.loop.run_until_complete(self._start())

    async def _start(self):
        from playwright.async_api import async_playwright
        self.pw = await async_playwright().start()
        self.browser = await self.pw.chromium.launch()
        self.page = await self.browser.new_page(viewport={"width": 900, "height": 700})

    def open(self, u):
        self.loop.run_until_complete(self.page.goto(u))

    def run(self, module, **kw):
        return self.loop.run_until_complete(module.solve(self.page, **kw))

    def mock(self):
        return self.loop.run_until_complete(self.page.evaluate("() => window.MOCK"))

    def close(self):
        self.loop.run_until_complete(self.browser.close())
        self.loop.run_until_complete(self.pw.stop())
        self.loop.close()


class Selenium:
    def __init__(self):
        from selenium import webdriver
        opts = webdriver.ChromeOptions()
        opts.add_argument("--headless=new")
        opts.add_argument("--window-size=900,800")
        self.driver = webdriver.Chrome(options=opts)

    def open(self, u):
        self.driver.get(u)

    def run(self, module, **kw):
        return module.solve(self.driver, **kw)

    def mock(self):
        return self.driver.execute_script("return window.MOCK;")

    def close(self):
        self.driver.quit()


@pytest.fixture(scope="module", params=["playwright_sync", "playwright_async", "selenium"])
def browser(request):
    cls = {"playwright_sync": PlaywrightSync, "playwright_async": PlaywrightAsync,
           "selenium": Selenium}[request.param]
    try:
        b = cls()
    except Exception as exc:  # driver not installed on this machine
        pytest.skip(f"{request.param} unavailable: {exc}")
    yield b
    b.close()


# TikTok --------------------------------------------------------------------

def test_tiktok_whirl_first_try(browser):
    browser.open(url("tiktok.html", type="whirl", angle=120))
    api = FakeApi({"angle": 120, "slideProportion": 0.3333})
    out = browser.run(tiktok, solve_fn=api)
    assert out.solved and out.captcha_type == "whirl" and len(out.attempts) == 1
    task, params = api.calls[0]
    assert task == "TikTokCaptchaTaskProxyLess" and params["captcha_type"] == "whirl"
    assert params["outer_image"] and params["inner_image"] and params["slider_width"] == 276
    assert out.attempts[0].task_id == "task-1"


def test_tiktok_whirl_retries_on_a_new_challenge(browser):
    browser.open(url("tiktok.html", type="whirl", angle=200, reject=1, onreject="new"))
    api = FakeApi({"angle": 200})
    seen = []
    out = browser.run(tiktok, solve_fn=api, on_attempt=seen.append)
    assert out.solved and [a.passed for a in out.attempts] == [False, True]
    assert len(api.calls) == 2 and len(seen) == 2
    assert out.attempts[0].error == "rejected by TikTok"


def test_tiktok_refreshes_when_the_rejected_challenge_stays(browser):
    browser.open(url("tiktok.html", type="whirl", angle=90, reject=1, onreject="same"))
    out = browser.run(tiktok, solve_fn=FakeApi({"angle": 90}))
    assert out.solved and len(out.attempts) == 2
    assert any(e.get("refresh") for e in browser.mock()["log"])


def test_tiktok_slide_lands_the_piece_with_a_closed_loop_drag(browser):
    browser.open(url("tiktok.html", type="slide", prop=0.42))
    api = FakeApi({"slideXProportion": 0.42})
    out = browser.run(tiktok, solve_fn=api)
    log = browser.mock()["log"]
    assert out.solved, log
    params = api.calls[0][1]
    assert params["captcha_type"] == "slide" and params["piece_image"] and params["puzzle_width"] == 340


def test_tiktok_3d_clicks_both_objects_then_confirms(browser):
    browser.open(url("tiktok.html", type="3d"))
    api = FakeApi({"pointOneProportionX": 0.25, "pointOneProportionY": 0.5,
                   "pointTwoProportionX": 0.75, "pointTwoProportionY": 0.5})
    out = browser.run(tiktok, solve_fn=api)
    assert out.solved and out.captcha_type == "3d", browser.mock()["log"]
    assert api.calls[0][1]["captcha_type"] == "3d"


def test_tiktok_stops_when_on_attempt_returns_false(browser):
    browser.open(url("tiktok.html", type="whirl", angle=120, reject=5))
    api = FakeApi({"angle": 120})
    out = browser.run(tiktok, solve_fn=api, on_attempt=lambda a: False)
    assert not out and out.status == "failed" and len(out.attempts) == 1 and len(api.calls) == 1


def test_tiktok_gives_up_after_max_attempts(browser):
    browser.open(url("tiktok.html", type="whirl", angle=120, reject=9))
    api = FakeApi({"angle": 120})
    out = browser.run(tiktok, solve_fn=api, max_attempts=2)
    assert out.status == "failed" and len(out.attempts) == 2 and out.error == "rejected by TikTok"


def test_no_captcha(browser):
    browser.open((FIXTURES / "empty.html").as_uri())
    out = browser.run(tiktok, solve_fn=FakeApi({}), wait_timeout=1)
    assert out.status == "no_captcha" and not out and out.attempts == []
    out = browser.run(shopee, solve_fn=FakeApi({}), wait_timeout=1)
    assert out.status == "no_captcha"


# Shopee --------------------------------------------------------------------

GAP, DECOY, NAT_W = 380.0, 170.0, 560.0


def shopee_answer(*xs):
    return {"slideXProportion": round(xs[0] / NAT_W, 4),
            "candidates": [{"x": x, "proportion": round(x / NAT_W, 4)} for x in xs]}


def test_shopee_first_puzzle(browser):
    browser.open(url("shopee.html", gap=GAP))
    api = FakeApi(shopee_answer(GAP, DECOY))
    out = browser.run(shopee, solve_fn=api)
    assert out.solved and len(out.attempts) == 1, browser.mock()["log"]
    task, params = api.calls[0]
    assert task == "ShopeeSliderTaskProxyLess"
    assert params["image"] and params["piece_image"] and not params["image"].startswith("data:")


def test_shopee_retries_on_the_next_puzzle_shopee_loads(browser):
    browser.open(url("shopee.html", gap=GAP, reject=1, onreject="new"))
    api = FakeApi(shopee_answer(GAP, DECOY))
    out = browser.run(shopee, solve_fn=api)
    assert out.solved, browser.mock()["log"]
    assert [a.passed for a in out.attempts] == [False, True] and len(api.calls) == 2
    assert out.attempts[0].error == "rejected by Shopee"


def test_shopee_refreshes_when_the_rejected_puzzle_stays(browser):
    browser.open(url("shopee.html", gap=GAP, reject=1, onreject="same"))
    api = FakeApi(shopee_answer(GAP, DECOY))
    out = browser.run(shopee, solve_fn=api)
    assert out.solved and len(api.calls) == 2, browser.mock()["log"]
    assert any(e.get("refresh") for e in browser.mock()["log"])


def test_shopee_never_solves_a_rejected_puzzle_twice(browser):
    # Refresh disabled and Shopee keeps the rejected puzzle: the helper must
    # wait for a new one instead of paying to solve the same image again.
    browser.open(url("shopee.html", gap=GAP, reject=1, onreject="same"))
    api = FakeApi(shopee_answer(GAP, DECOY))
    out = browser.run(shopee, solve_fn=api, refresh=False, max_attempts=2)
    assert not out and len(api.calls) == 1
    assert out.attempts[-1].error == "Shopee did not load a new puzzle"
