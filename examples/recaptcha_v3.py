"""Solve reCAPTCHA v3 and get a response token.

reCAPTCHA v3 runs invisibly and scores each request; the site's backend reads
that score when it verifies the token. Send the same action name the page
uses in grecaptcha.execute(sitekey, {action: "..."}). Use
ReCaptchaV3TaskProxyLess by default; set CAPZY_PROXY to use your own proxy.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python recaptcha_v3.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="ReCaptchaV3Task" if PROXY else "ReCaptchaV3TaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/checkout",
    website_key="6LcXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",  # the render= key in api.js
    page_action="checkout",
)

# Send the token where the page's own script would (usually the
# g-recaptcha-response field or a token field in the request body).
print("token:", solution["gRecaptchaResponse"])
