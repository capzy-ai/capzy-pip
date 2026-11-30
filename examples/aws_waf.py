"""Solve an AWS WAF challenge or CAPTCHA and get the aws-waf-token.

AWS WAF protects sites with a silent JavaScript challenge or a visible image
CAPTCHA; both end with an `aws-waf-token` cookie, and Capzy handles either
from just the page URL. The token is not tied to the solving IP, so the
proxyless type works for most sites; set CAPZY_PROXY to use your own proxy.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python aws_waf.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="AntiAwsWafTask" if PROXY else "AntiAwsWafTaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/",
    # Optional, for single-page apps where the challenge is not in the first
    # HTML response: the challenge.js URL and the page's gokuProps values.
    # aws_challenge_js="https://xxxx.edge.sdk.awswaf.com/xxxx/yyyy/challenge.js",
    # aws_key="...", aws_iv="...", aws_context="...",
)

# Send the token as the aws-waf-token cookie, with the returned User-Agent.
print("aws-waf-token:", solution["token"])
print("userAgent:    ", solution["userAgent"])
