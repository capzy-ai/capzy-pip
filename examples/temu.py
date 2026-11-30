"""Solve a Temu puzzle captcha from its images.

Temu shows one of three puzzles: slide a piece into a gap, swap two tiles,
or click the objects a prompt names. There is no token to hand back: capture
the puzzle image from the widget in your browser session, send it, and
replay the returned positions in that same session. This example solves the
slide puzzle; the other two use the same task type (see the end).

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python temu.py background.png [piece.png]
"""

import base64
import sys

from capzy import CapzyClient


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


if len(sys.argv) < 2:
    sys.exit("usage: python temu.py background.png [piece.png]")

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="TemuCaptchaTaskProxyLess",
    challenge_type="slide",
    image=b64(sys.argv[1]),  # the background with the gap
    piece_image=b64(sys.argv[2]) if len(sys.argv) > 2 else None,  # the piece, if separate
    puzzle_width=270,  # width the puzzle is rendered at on the page, in CSS px
)

# Drag the handle by slideProportion * (track width - handle width), or by
# slideDistance (CSS px) when you cannot measure the track.
print("slideProportion:", solution["slideProportion"])
print("slideDistance:  ", solution["slideDistance"])

# Other puzzles, same task type:
#   challenge_type="swap":  image, refImage (if shown), puzzle_width, puzzle_height
#       -> solution["coordinates"]: drag the first point onto the second
#   challenge_type="click": image, question (the prompt), puzzle_width, puzzle_height
#       -> solution["clickTargets"]: click each point in order
