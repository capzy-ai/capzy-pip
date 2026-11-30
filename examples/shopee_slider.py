"""Find where a Shopee slider puzzle piece belongs, from the captcha images.

Shopee's slider asks you to drag a puzzle piece into a gap in a background
photo. Send both images and Capzy returns the gap position; you then drag
the slider in your own browser session.

The easiest path is the browser helper, which extracts the images, drags
and retries for you (see shopee_browser.py):

    from capzy.solvers.shopee import solve_playwright_async

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python shopee_slider.py background.png piece.png
"""

import base64
import sys

from capzy import CapzyClient


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


if len(sys.argv) < 3:
    sys.exit("usage: python shopee_slider.py background.png piece.png")

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="ShopeeSliderTaskProxyLess",
    image=b64(sys.argv[1]),        # the background with the gap
    piece_image=b64(sys.argv[2]),  # the movable piece
)

# slideXProportion is the gap's centre as a fraction of the background width
# (slideOffset is the same point in image pixels). Multiply by the width the
# puzzle is rendered at, then drag until the piece's centre reaches that x.
# `candidates` lists other likely gaps, best first, to try if Shopee rejects
# the first drag.
print("slideXProportion:", solution["slideXProportion"])
print("slideOffset:     ", solution["slideOffset"], "of", solution["puzzleWidth"], "px")
print("candidates:      ", solution["candidates"])
