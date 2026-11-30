"""Solve reCAPTCHA v3 Enterprise and get a response token.

Use this when the page loads recaptcha/enterprise.js and calls
grecaptcha.enterprise.execute(sitekey, {action: "..."}); for the standard
widget, use recaptcha_v3.py. Use ReCaptchaV3EnterpriseTaskProxyLess by
default; set CAPZY_PROXY to solve through your own proxy instead.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python recaptcha_v3_enterprise.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="ReCaptchaV3EnterpriseTask" if PROXY else "ReCaptchaV3EnterpriseTaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/checkout",
    website_key="6LcXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",  # the render= key in enterprise.js
    page_action="checkout",
    # enterprise_payload={"s": "..."},  # only if the page passes one to execute()
    # api_domain="www.recaptcha.net",   # if the page loads from recaptcha.net
)

# Send the token where the page's own script would (usually a token field in
# the request body).
print("token:", solution["gRecaptchaResponse"])
