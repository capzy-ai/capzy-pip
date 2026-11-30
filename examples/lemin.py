"""Solve a Lemin cropped-piece captcha and get the answer pair.

Lemin asks the visitor to drag a cropped piece into place, then fills two
hidden form fields. Use LeminTaskProxyLess by default; set CAPZY_PROXY to
solve through your own proxy instead.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python lemin.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="LeminTask" if PROXY else "LeminTaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/login",
    website_key="CROPPED_XXXXXXX_XXXXXXXXXXXXXXXX",  # the captcha id in the Lemin script URL
)

# Put these in the lemin_answer and lemin_challenge_id form fields.
print("lemin_answer:      ", solution["answer"])
print("lemin_challenge_id:", solution["challenge_id"])
