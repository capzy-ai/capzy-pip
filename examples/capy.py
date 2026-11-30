"""Solve a Capy puzzle captcha and get the three form values.

Capy shows a jigsaw-style puzzle and, once solved, fills three hidden form
fields. Use CapyTaskProxyLess by default; set CAPZY_PROXY to solve through
your own proxy instead.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python capy.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="CapyTask" if PROXY else "CapyTaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/login",
    website_key="PUZZLE_XXXXXXXXXXXXXXXXXXXXXXXXXXXX",  # the k= value in the Capy script URL
    # Only for sites that host their own Capy server: the host from the page's
    # <script src=".../puzzle/get_js/?k=..."> tag, for example
    # apiServer="https://puzzleauth.captchasolutionweb.com",
)

# Copy each value into the hidden field of the same name, then submit.
print("capy_captchakey:  ", solution["captchakey"])
print("capy_challengekey:", solution["challengekey"])
print("capy_answer:      ", solution["answer"])
