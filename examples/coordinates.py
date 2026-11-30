"""Find where to click in a "click the cat" style image captcha.

Send the challenge image and its instruction; Capzy returns the points to
click, in the image's own pixel coordinates.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python coordinates.py path/to/image.png "Click the cat"
"""

import base64
import sys

from capzy import CapzyClient

if len(sys.argv) < 3:
    sys.exit('usage: python coordinates.py path/to/image.png "Click the cat"')

with open(sys.argv[1], "rb") as f:
    image_b64 = base64.b64encode(f.read()).decode()

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="CoordinatesTask",
    body=image_b64,
    comment=sys.argv[2],  # the instruction shown with the image
)

# Scale each point by (rendered width / image width) before clicking it on
# the page.
for point in solution["coordinates"]:
    print(point["x"], point["y"])
