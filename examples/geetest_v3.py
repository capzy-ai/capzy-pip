"""Solve a GeeTest v3 captcha and get the three validation values.

GeeTest v3 pages load the widget with a static `gt` key and a one-time
`challenge` that the site's backend issues on every page load, so fetch a
fresh challenge right before each solve. Use GeeTestV3TaskProxyLess by
default; set CAPZY_PROXY to solve through your own proxy. For the newer
captchaId-based widget, use geetest_v4.py.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python geetest_v3.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="GeeTestV3Task" if PROXY else "GeeTestV3TaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/login",
    gt="022397c99c9f646f6477822485f30404",         # static per site
    challenge="b6e7caefb2533fd5b1fb05c1a3aebd6e",  # fresh from the site, single-use
)

# Submit these as geetest_challenge, geetest_validate and geetest_seccode.
print("geetest_challenge:", solution["challenge"])
print("geetest_validate: ", solution["validate"])
print("geetest_seccode:  ", solution["seccode"])
