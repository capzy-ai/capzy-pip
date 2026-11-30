"""Solve a DataDome challenge and get the datadome cookie.

DataDome blocks suspicious visitors with a slider or device-check page and
lets them through with a `datadome` cookie. The cookie is bound to the IP and
User-Agent that solved it, so DataDomeSlider always runs through your own
proxy and you replay with that same proxy and User-Agent.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    export CAPZY_PROXY="http://user:pass@host:port"
    python datadome.py
"""

import os
import sys

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")
if not PROXY:
    sys.exit("Set CAPZY_PROXY=http://user:pass@host:port. "
             "The datadome cookie only works from the IP that solved it.")

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="DataDomeSlider",
    proxy=PROXY,
    website_url="https://example.com/protected-page",
    # user_agent="Mozilla/5.0 ...",  # optional: solve with the UA you will replay with
)

# Set the cookie datadome=<token> and send the returned User-Agent, through
# the same proxy. `cookie` is the same value as a full Set-Cookie string.
print("datadome:  ", solution["token"])
print("userAgent: ", solution.get("userAgent"))
print("Set-Cookie:", solution.get("cookie"))
