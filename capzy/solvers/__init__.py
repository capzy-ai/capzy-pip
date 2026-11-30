"""Browser solvers: solve a site's captcha inside your own browser session.

Each site module finds the captcha on the page, sends the challenge to Capzy,
performs the drag or clicks with human-like motion, checks the result and
retries on a fresh challenge when the site rejects an answer::

    from capzy.solvers import tiktok, shopee, shein

    outcome = await tiktok.solve(page)     # Playwright async page
    outcome = shopee.solve(driver)         # Selenium driver or Playwright sync page

Every ``solve`` returns a :class:`SolveOutcome` (truthy when solved) whose
``attempts`` list records each try. Playwright and Selenium are imported by
you, not by the SDK, so the core ``capzy`` package keeps a single dependency.
"""

from capzy.solvers._outcome import Attempt, SolveOutcome

__all__ = ["Attempt", "SolveOutcome", "tiktok", "shopee", "shein"]
