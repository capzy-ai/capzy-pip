"""Solve a "what is 7 + 3?" style math captcha image.

Send the captcha image; Capzy reads the expression and returns the result.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python math_captcha.py path/to/captcha.png
"""

import base64
import sys

from capzy import CapzyClient

if len(sys.argv) < 2:
    sys.exit("usage: python math_captcha.py path/to/captcha.png")

with open(sys.argv[1], "rb") as f:
    image_b64 = base64.b64encode(f.read()).decode()

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(type="MathCaptchaTask", body=image_b64)

# Type `text` (the result) into the captcha's answer field.
print("expression:", solution.get("expression"))
print("answer:    ", solution["text"])
