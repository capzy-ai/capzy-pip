"""Solve Kasada and get the x-kpsdk-* headers for the protected request.

Kasada guards logins and APIs by requiring x-kpsdk-* headers that its script
computes in the browser. They are bound to the IP that produced them, so
KasadaCaptchaTask always runs through your own proxy and you send the
protected request through that same proxy.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    export CAPZY_PROXY="http://user:pass@host:port"
    python kasada.py
"""

import os
import sys

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")
if not PROXY:
    sys.exit("Set CAPZY_PROXY=http://user:pass@host:port. "
             "Kasada headers only work from the IP that produced them.")

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="KasadaCaptchaTask",
    proxy=PROXY,
    website_url="https://example.com/login",  # an HTML page on the protected site
)

# Send every non-empty x-kpsdk-* header, the returned User-Agent and the
# KP_UIDz cookies on the protected request, through the same proxy.
headers = {k: v for k, v in solution.items() if k.startswith("x-kpsdk-") and v}
headers["User-Agent"] = solution["userAgent"]
print("headers:", headers)
print("cookies:", solution["cookies"])
