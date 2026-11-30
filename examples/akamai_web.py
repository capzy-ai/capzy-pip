"""Solve Akamai Bot Manager on a website and get replayable cookies.

Akamai's web protection validates browsers through the _abck cookie and its
companions (bm_sz and others). The cookies are bound to the IP that earned
them, so AntiAkamaiWebTask always runs through your own proxy and you replay
through that same proxy. For native mobile apps, use akamai_bmp.py instead.

Run:
    pip install "capzy[tls]"   # adds httpcloak for the replay below
    export CAPZY_API_KEY="capzy_..."
    export CAPZY_PROXY="http://user:pass@host:port"
    python akamai_web.py
"""

import os
import sys

import httpcloak

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")
if not PROXY:
    sys.exit("Set CAPZY_PROXY=http://user:pass@host:port. "
             "Akamai cookies only work from the IP that solved them.")

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="AntiAkamaiWebTask",
    proxy=PROXY,
    website_url="https://example.com/protected-page",
)

# Cookies arrive as a name -> value map or as a list of {name, value, ...}.
raw = solution["cookies"]
cookies = raw if isinstance(raw, dict) else {c["name"]: c["value"] for c in raw}
print("cookies:  ", sorted(cookies))
print("userAgent:", solution["userAgent"])

# Replay through the SAME proxy with the returned User-Agent and a real
# Chrome TLS fingerprint. A default requests/httpx handshake is rejected
# before the cookies are even checked.
session = httpcloak.Session(preset="chrome-latest-windows", proxy=PROXY)
resp = session.get(
    "https://example.com/protected-page",
    headers={"User-Agent": solution["userAgent"]},
    cookies=cookies,
)
print("status:", resp.status_code)
