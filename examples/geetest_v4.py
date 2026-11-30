"""Solve a GeeTest v4 captcha and get the five validation values.

GeeTest v4 pages call initGeetest4({captchaId: ...}); that captchaId is all
Capzy needs besides the page URL. Use GeeTestV4TaskProxyLess by default; set
CAPZY_PROXY to solve through your own proxy. For the older gt + challenge
widget, use geetest_v3.py.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python geetest_v4.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="GeeTestV4Task" if PROXY else "GeeTestV4TaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/login",
    captcha_id="b6e7caefb2533fd5b1fb05c1a3aebd6e",
    # riskType="...",  # only if the page passes a signed risk_type to initGeetest4
)

# Send all five values to the site's verify endpoint, under these names.
for field in ("captcha_id", "lot_number", "pass_token", "gen_time", "captcha_output"):
    print(f"{field}: {solution[field]}")
