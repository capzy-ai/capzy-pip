"""Solve an Imperva (Incapsula) challenge and get the reese84 cookie.

Imperva protects sites with the reese84 JavaScript challenge (older sites use
the ___utmvc cookie instead). Capzy runs the challenge and returns the
cookies to set. The result is not tied to the solving IP, so the proxyless
type works; set CAPZY_PROXY to run the challenge through your own proxy.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python imperva.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="AntiImpervaTask" if PROXY else "AntiImpervaTaskProxyLess",
    proxy=PROXY,
    website_url="https://www.example.com/",
    version="reese84",
    # Optional: the reese84 script URL from the page. It changes on every load,
    # so capture it right before solving, or omit it and Capzy finds it.
    # script_url="https://www.example.com/some-random-path?s=abcd1234",
    # user_agent="Mozilla/5.0 ...",  # optional: solve with the UA you will replay with
)

# Set every returned cookie (reese84 included) and send the same User-Agent.
cookies = {c["name"]: c["value"] for c in solution["cookies"]}
print("reese84:  ", solution["reese84"][:60], "...")
print("cookies:  ", sorted(cookies))
print("userAgent:", solution["userAgent"])

# Older ___utmvc challenge: send version="utmvc", script_url=<the
# _Incapsula_Resource URL> and cookies=[{"name": "incap_ses_...", "value": "..."}]
# with every incap_ses_* cookie, then set ___utmvc=solution["utmvc"].
