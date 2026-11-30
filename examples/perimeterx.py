"""Solve PerimeterX (HUMAN Security) and get the _px clearance cookies.

PerimeterX blocks suspicious visitors with a "press and hold" challenge and
lets them through with a _px3 cookie. The cookies are bound to the IP that
earned them, so AntiPerimeterXTask always runs through your own proxy (a
sticky residential or mobile one works best) and you replay through it.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    export CAPZY_PROXY="http://user:pass@host:port"
    python perimeterx.py
"""

import os
import sys

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")
if not PROXY:
    sys.exit("Set CAPZY_PROXY=http://user:pass@host:port. "
             "PerimeterX cookies only work from the IP that earned them.")

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="AntiPerimeterXTask",
    proxy=PROXY,
    website_url="https://example.com/",
)

# Replay through the same proxy with the returned User-Agent and all the
# _px* cookies. `cookie` is ready to use as a Cookie header.
print("_px3:     ", solution["token"])
print("Cookie:   ", solution["cookie"])
print("userAgent:", solution["userAgent"])
