"""Solve FunCaptcha (Arkose Labs) and get the session token.

Most Arkose deployments need two values from the target page besides the
public key: the subdomain that serves api.js (from the script URL
https://<subdomain>.arkoselabs.com/v2/<public-key>/api.js) and, when the
site uses one, the `data` blob it passes to Arkose. Use
FunCaptchaTaskProxyLess by default; set CAPZY_PROXY to use your own proxy.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python funcaptcha.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="FunCaptchaTask" if PROXY else "FunCaptchaTaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/signup",
    website_public_key="XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX",
    funcaptcha_api_js_subdomain="example-api.arkoselabs.com",
    # The blob the page passes to Arkose (data: {blob: ...}). It is single-use,
    # so capture a fresh one for every solve. Omit it if the site sends none.
    data="BLOB_FROM_THE_TARGET_PAGE",
)

# Submit the token the way the page's Arkose callback would (often the
# fc-token form field).
print("token:", solution["token"])
