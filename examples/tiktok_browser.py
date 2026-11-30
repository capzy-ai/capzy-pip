"""Solve the TikTok captcha inside your own Playwright session, with retries.

The browser helper finds the captcha (rotate, slide, 3D or icon), sends the
challenge images to Capzy, performs the drag or clicks with human-like motion,
checks whether TikTok accepted it and retries on a fresh challenge if not.

Run:
    pip install capzy playwright
    playwright install chromium
    export CAPZY_API_KEY="capzy_..."
    python tiktok_browser.py

Selenium and Playwright's sync API work the same way: pass the driver or page
to ``tiktok.solve(...)`` without ``await``.
"""

import asyncio

from playwright.async_api import async_playwright

from capzy.solvers import tiktok


def log_attempt(attempt):
    # Called after every try. Return False here to stop retrying early.
    status = "accepted" if attempt.passed else f"failed ({attempt.error})"
    print(f"attempt {attempt.number}: {attempt.captcha_type} {status}")


async def main() -> None:
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=False)
        page = await browser.new_page()
        await page.goto("https://www.tiktok.com/login/phone-or-email/email")

        # Drive your flow as usual. When TikTok shows its captcha, hand the
        # page to the helper; it waits up to wait_timeout seconds for one.
        outcome = await tiktok.solve(page, max_attempts=3, on_attempt=log_attempt)

        if outcome:
            print(f"solved {outcome.captcha_type} in {len(outcome.attempts)} attempt(s)")
        elif outcome.status == "no_captcha":
            print("no captcha appeared")
        else:
            print("not solved:", outcome.error)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
