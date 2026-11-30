"""Solve reCAPTCHA v2 Enterprise and get the response token.

Use this when the page loads the widget from recaptcha/enterprise.js; for
the standard widget, use recaptcha_v2.py. Use
ReCaptchaV2EnterpriseTaskProxyLess by default; set CAPZY_PROXY to solve
through your own proxy instead.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python recaptcha_v2_enterprise.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="ReCaptchaV2EnterpriseTask" if PROXY else "ReCaptchaV2EnterpriseTaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/login",
    website_key="6LcXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",  # data-sitekey on the widget
    # is_invisible=True,  # for invisible widgets
)

# Put the token in the g-recaptcha-response form field (or pass it to the
# widget's callback), then submit the form.
print("g-recaptcha-response:", solution["gRecaptchaResponse"])
