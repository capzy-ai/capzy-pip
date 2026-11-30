"""Solve the Shein risk challenge inside your own Selenium session.

Shein's /risk/challenge page shows an "I am human" checkbox and then an icon
challenge ("click the icons from left to right"). The helper ticks the
checkbox, sends the scene and the reference bar to Capzy, clicks the answer in
order, presses Confirm and retries on a new challenge if needed.

Run:
    pip install capzy selenium
    export CAPZY_API_KEY="capzy_..."
    python shein_browser.py

With Playwright, pass the page instead of the driver (``await`` it for the
async API).
"""

from selenium import webdriver

from capzy.solvers import shein

driver = webdriver.Chrome()
try:
    driver.get("https://us.shein.com/")

    # ... browse or log in as usual until Shein redirects to /risk/challenge ...

    outcome = shein.solve(driver, max_attempts=3)
    if outcome:
        print(f"solved in {len(outcome.attempts)} attempt(s)")
    else:
        print(f"not solved ({outcome.status}): {outcome.error}")
finally:
    driver.quit()
