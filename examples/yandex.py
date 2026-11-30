"""Solve Yandex SmartCaptcha and get the smart-token.

Yandex SmartCaptcha is a checkbox widget that may escalate to an image task.
The token is single-use and short-lived, so submit it soon after solving.
Use YandexSmartCaptchaTaskProxyLess by default; set CAPZY_PROXY to solve
through your own proxy instead.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python yandex.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="YandexSmartCaptchaTask" if PROXY else "YandexSmartCaptchaTaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/login",
    website_key="ysc1_XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",  # data-sitekey on the widget
)

# Put the token in the smart-token form field, then submit the form.
print("smart-token:", solution["token"])
