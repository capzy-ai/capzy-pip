"""Solve the Shopee slider inside your own Playwright session, with retries.

The browser helper reads the puzzle from the page, asks Capzy for the gap,
drags the handle until the piece sits on it, and checks Shopee's verdict.
If Shopee rejects the drag but keeps the same puzzle, the next ranked answer
is tried at no extra cost. If Shopee loads a new puzzle, that one is solved.

Shopee is region-locked: open each regional site from an IP in that country
(for example through your own proxy, as below) or the slider may not appear.

Run:
    pip install capzy playwright
    playwright install chromium
    export CAPZY_API_KEY="capzy_..."
    export SHOPEE_PROXY="http://user:pass@host:port"   # optional, country-matched
    python shopee_browser.py
"""

import asyncio
import os
from urllib.parse import urlsplit

from playwright.async_api import async_playwright

from capzy.solvers import shopee


def playwright_proxy(url):
    if not url:
        return None
    u = urlsplit(url)
    return {"server": f"{u.scheme}://{u.hostname}:{u.port}",
            "username": u.username or "", "password": u.password or ""}


async def main() -> None:
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=False, proxy=playwright_proxy(os.environ.get("SHOPEE_PROXY")))
        page = await browser.new_page()
        await page.goto("https://shopee.com.mx/buyer/login")

        # ... log in or browse as usual until Shopee shows the slider ...

        outcome = await shopee.solve(
            page,
            max_attempts=4,             # puzzles to solve before giving up
            candidates_per_puzzle=2,    # free retries on the same puzzle
            on_attempt=lambda a: print(
                f"puzzle {a.number}, answer {a.candidate}:",
                "accepted" if a.passed else a.error),
        )
        print("solved" if outcome else f"not solved ({outcome.status}: {outcome.error})")
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
