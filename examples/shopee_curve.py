"""Solve a Shopee curve slider (the piece follows an arc) from its images.

On the curve variant the piece moves along a path as you drag the slider.
Send the background and piece images, plus optionally a trajectory: piece
positions you sampled while moving the slider. With a trajectory Capzy
returns how far to drag the slider; without one it returns the gap position.

The easiest path is the browser helper, which extracts the images, drags
and retries for you (see shopee_browser.py):

    from capzy.solvers.shopee import solve_playwright_async

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python shopee_curve.py background.png piece.png
"""

import base64
import sys

from capzy import CapzyClient

# Optional: one entry per slider position you sampled. sliderPos is the
# slider's offset from its start; pieceX / pieceY are the piece's top-left
# inside the background image at that moment, in image pixels.
TRAJECTORY = [
    # {"sliderPos": 0, "pieceX": 4, "pieceY": 58},
    # {"sliderPos": 10, "pieceX": 13, "pieceY": 55},
]


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


if len(sys.argv) < 3:
    sys.exit("usage: python shopee_curve.py background.png piece.png")

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="ShopeeCurveTaskProxyLess",
    challenge_type="curve",
    image=b64(sys.argv[1]),        # the background with the gap
    piece_image=b64(sys.argv[2]),  # the movable piece
    trajectory=TRAJECTORY or None,
)

if "pixelsFromSliderOrigin" in solution:
    # Drag the slider this far from its start (same units as sliderPos).
    print("drag slider by:", solution["pixelsFromSliderOrigin"])
else:
    # No trajectory: the gap's centre as a fraction of the background width.
    print("slideXProportion:", solution["slideXProportion"])
    print("candidates:      ", solution["candidates"])
