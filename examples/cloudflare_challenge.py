"""Solve a Cloudflare challenge page and get the cf_clearance cookie.

This is the full-page "Just a moment..." interstitial, not the Turnstile
widget (see cloudflare_turnstile.py). cf_clearance is bound to the IP and
User-Agent that solved it, so AntiCloudflareTask always runs through your own
proxy and you replay with that same proxy and User-Agent.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    export CAPZY_PROXY="http://user:pass@host:port"
    python cloudflare_challenge.py
"""

import os
import sys

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")
if not PROXY:
    sys.exit("Set CAPZY_PROXY=http://user:pass@host:port. "
             "cf_clearance only works from the IP that solved it.")

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="AntiCloudflareTask",
    proxy=PROXY,
    website_url="https://example.com/",
    # user_agent="Mozilla/5.0 ...",  # optional: solve with the UA you will replay with
)

# Send these cookies (a name -> value map that includes cf_clearance) with
# the returned User-Agent, through the same proxy.
print("cf_clearance:", solution["token"])
print("cookies:     ", solution["cookies"])
print("userAgent:   ", solution["userAgent"])
