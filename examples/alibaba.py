"""Solve an Alibaba Cloud CAPTCHA and get the verification token.

Alibaba Cloud CAPTCHA is the puzzle widget used across Alibaba properties
and by sites hosted on Alibaba Cloud. Use AntiAlibabaCaptchaTaskProxyLess by
default; set CAPZY_PROXY to solve through your own proxy instead.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python alibaba.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="AntiAlibabaCaptchaTask" if PROXY else "AntiAlibabaCaptchaTaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/login",
    website_key="YOUR_APPKEY",  # the appkey the page passes to the captcha widget
)

# Submit the token with the form or request the widget protects.
print("token:", solution["token"])
