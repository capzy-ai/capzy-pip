"""Solve Cloudflare Turnstile and get the response token.

Turnstile is Cloudflare's embeddable captcha widget. Use
AntiTurnstileTaskProxyLess by default; set CAPZY_PROXY to solve through your
own proxy when the site checks that the token comes from your IP.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python cloudflare_turnstile.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="AntiTurnstileTask" if PROXY else "AntiTurnstileTaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/login",
    website_key="0x4AAAAAAA...",  # data-sitekey on the widget
    # action="login",             # optional: the widget's data-action
    # cdata="...",                # optional: the widget's data-cdata
)

# Put the token in the cf-turnstile-response form field (or pass it to the
# widget's data-callback), then submit the form.
print("cf-turnstile-response:", solution["token"])
