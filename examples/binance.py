"""Solve a Binance bCAPTCHA2 slider and get the verification token.

Binance shows bCAPTCHA2 when an action (login, withdrawal) needs a human
check. Trigger the challenge in your own session first, then send its
validateId; Capzy solves the slider and returns the token to submit.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python binance.py
"""

from capzy import CapzyClient

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="BinanceCaptchaTask",
    website_url="https://www.binance.com/en/login",
    validate_id="YOUR_VALIDATE_ID",  # securityCheckResponseValidateId from your session
    bizId="login",                   # the captcha scene (bizId); defaults to "login"
)

# Send the token, together with the same validateId, on the request that
# triggered the captcha.
print("token:     ", solution["token"])
print("validateId:", solution["validateId"])
