"""Solve CaptchaFox and get the response token.

CaptchaFox is a slider and checkbox widget. Its tokens are bound to the IP
that solved them, so CaptchaFoxTask always runs through your own proxy and
you submit the token from that same IP.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    export CAPZY_PROXY="http://user:pass@host:port"
    python captchafox.py
"""

import os
import sys

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")
if not PROXY:
    sys.exit("Set CAPZY_PROXY=http://user:pass@host:port. "
             "CaptchaFox tokens only verify from the IP that solved them.")

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="CaptchaFoxTask",
    proxy=PROXY,
    website_url="https://example.com/login",
    website_key="sk_XXXXXXXXXXXXXXXXXXXXXXXX",  # data-sitekey on the widget
)

# Put the token in the cf-captcha-response form field (or pass it to the
# widget's callback) and submit through the same proxy.
print("cf-captcha-response:", solution["token"])
