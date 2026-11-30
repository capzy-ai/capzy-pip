"""Solve Friendly Captcha and get the solution token.

Friendly Captcha is a proof-of-work widget with no puzzle to click. Use
FriendlyCaptchaTaskProxyLess by default; set CAPZY_PROXY to solve through
your own proxy instead.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python friendly_captcha.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="FriendlyCaptchaTask" if PROXY else "FriendlyCaptchaTaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/signup",
    website_key="FCMXXXXXXXXXXXXX",  # data-sitekey on the .frc-captcha element
    version="1",                     # "2" for widgets loaded from frcapi.com
)

# Put the token in the frc-captcha-solution form field (v2 widgets use
# frc-captcha-response), then submit the form.
print("token:", solution["token"])
