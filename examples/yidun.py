"""Solve a NetEase Yidun captcha and get the validate token.

NetEase Yidun (also called NECaptcha) serves sliders and click puzzles; one
task type handles whichever variant the page shows. The token is bound to
the User-Agent, so submit it with the returned User-Agent. Use
YidunTaskProxyLess by default; set CAPZY_PROXY to use your own proxy.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python yidun.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="YidunTask" if PROXY else "YidunTaskProxyLess",
    proxy=PROXY,
    website_url="https://dun.163.com/trial/jigsaw",
    website_key="5a0e2d04ffa44caba3f740e6a8b0fa84",  # the captchaId passed to initNECaptcha
    # user_agent="Mozilla/5.0 ...",  # optional: solve with the UA you will submit with
)

# Submit the token as NECaptchaValidate, with the returned User-Agent.
print("NECaptchaValidate:", solution["token"])
print("userAgent:        ", solution["userAgent"])
