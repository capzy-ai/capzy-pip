"""Solve Tencent Captcha (T-Captcha) and get the ticket and randstr.

Tencent Captcha is the widget used across QQ, WeChat and other Tencent-backed
sites; the page initializes it with a numeric app id (aid). Use
TencentTaskProxyLess by default; set CAPZY_PROXY to use your own proxy.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python tencent.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="TencentTask" if PROXY else "TencentTaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/login",
    app_id="190000000",  # the aid passed to new TencentCaptcha(...)
    # captchaScript="https://example.com/TCaptcha.js",  # only if the site loads its own SDK copy
)

# Send ticket and randstr to the site's verify request, as its own callback
# would.
print("ticket: ", solution["ticket"])
print("randstr:", solution["randstr"])
