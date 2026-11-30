"""Find the angle that turns a tilted captcha image upright.

Send the rotated image; Capzy returns how many degrees to rotate it
clockwise to make it upright.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python rotate.py path/to/tilted.png
"""

import base64
import sys

from capzy import CapzyClient

if len(sys.argv) < 2:
    sys.exit("usage: python rotate.py path/to/tilted.png")

with open(sys.argv[1], "rb") as f:
    image_b64 = base64.b64encode(f.read()).decode()

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(type="RotateTask", body=image_b64)

# Rotate the image (or drag the widget's rotation slider) by this many
# degrees clockwise.
print("angle:", solution["angle"])
