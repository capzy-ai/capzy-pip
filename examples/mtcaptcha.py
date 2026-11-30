"""Solve MTCaptcha and get the verified token.

MTCaptcha is a text-image widget that writes a verified token into the form
once solved. Use MtCaptchaTaskProxyLess by default; set CAPZY_PROXY to solve
through your own proxy instead.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python mtcaptcha.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="MtCaptchaTask" if PROXY else "MtCaptchaTaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/login",
    website_key="MTPublic-XXXXXXXXX",  # the sitekey in the page's mtcaptchaConfig
)

# Put the token in the mtcaptcha-verifiedtoken form field, then submit.
print("mtcaptcha-verifiedtoken:", solution["token"])
