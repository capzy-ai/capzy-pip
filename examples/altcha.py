"""Solve an ALTCHA proof-of-work challenge.

ALTCHA asks the browser to find a number whose hash matches a challenge the
server issues. Send the URL the widget fetches its challenge from (the
widget's `challengeurl` attribute), or the challenge object itself, and
Capzy returns the payload the widget would have submitted. Set CAPZY_PROXY
when the challenge endpoint only answers requests from certain IPs.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python altcha.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="AltchaTask" if PROXY else "AltchaTaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/contact",
    challengeURL="https://example.com/api/altcha/challenge",
    # Or send the challenge object you already fetched instead of challengeURL:
    # challenge={"algorithm": "SHA-256", "challenge": "...", "salt": "...",
    #            "maxnumber": 100000, "signature": "..."},
)

# `token` is the base64 payload: submit it as the `altcha` form field.
print("altcha:", solution["token"])
