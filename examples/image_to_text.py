"""Read the text in a classic distorted-text image captcha.

Send the captcha image and get its text back. ImageToText is solved inline,
so solve() returns almost immediately.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python image_to_text.py path/to/captcha.png
"""

import base64
import sys

from capzy import CapzyClient

if len(sys.argv) < 2:
    sys.exit("usage: python image_to_text.py path/to/captcha.png")

with open(sys.argv[1], "rb") as f:
    image_b64 = base64.b64encode(f.read()).decode()

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="ImageToTextTask",
    body=image_b64,
    case="mixed",  # mixed (default), letters, numbers or alphanumeric
)

# Type this into the captcha's text field.
print("text:", solution["text"])
