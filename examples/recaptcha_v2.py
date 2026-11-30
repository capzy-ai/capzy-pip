"""Solve reCAPTCHA v2 (checkbox or invisible) and get the response token.

reCAPTCHA v2 is Google's "I'm not a robot" checkbox; the invisible variant
runs without a checkbox. Use ReCaptchaV2TaskProxyLess by default; set
CAPZY_PROXY to solve through your own proxy instead. For Enterprise keys
(the page loads recaptcha/enterprise.js), use recaptcha_v2_enterprise.py.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python recaptcha_v2.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="ReCaptchaV2Task" if PROXY else "ReCaptchaV2TaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/login",
    website_key="6LcXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",  # data-sitekey on the widget
    is_invisible=False,  # True for invisible widgets (data-size="invisible")
)

# Put the token in the g-recaptcha-response form field (or pass it to the
# widget's callback), then submit the form.
print("g-recaptcha-response:", solution["gRecaptchaResponse"])
