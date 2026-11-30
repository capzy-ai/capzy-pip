"""Get the answer to a TikTok captcha from its images (no browser automation).

Use this when you extract the challenge images yourself. To have the SDK
extract, drag or click, verify and retry for you, use the browser helper in
tiktok_browser.py instead.

TikTok (and CapCut, Lark, Douyin) serve four challenge types. Pick one with
captcha_type: "whirl" (rotate), "slide" (puzzle), "3d" (two matching objects)
or "icon" (click the icons the instruction names). The answers are
proportions, so they work at any rendered size.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python tiktok.py whirl outer.png inner.png
    python tiktok.py slide background.png piece.png
    python tiktok.py 3d challenge.png
    python tiktok.py icon challenge.png "Select the icons in this order"
"""

import base64
import sys

from capzy import CapzyClient


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


if len(sys.argv) < 3:
    sys.exit(__doc__)

kind, files = sys.argv[1], sys.argv[2:]
capzy = CapzyClient()  # reads CAPZY_API_KEY

if kind == "whirl":
    # outer = the ring, inner = the disc you rotate by dragging the slider.
    sol = capzy.solve(type="TikTokCaptchaTaskProxyLess", captcha_type="whirl",
                      outer_image=b64(files[0]), inner_image=b64(files[1]))
    # Drag the slider handle right by (track width - handle width) * angle / 360.
    print("angle:", sol["angle"], " slideProportion:", sol["slideProportion"])

elif kind == "slide":
    sol = capzy.solve(type="TikTokCaptchaTaskProxyLess", captcha_type="slide",
                      image=b64(files[0]), piece_image=b64(files[1]))
    # Move the piece right by slideXProportion * rendered background width.
    print("slideXProportion:", sol["slideXProportion"])

elif kind == "3d":
    sol = capzy.solve(type="TikTokCaptchaTaskProxyLess", captcha_type="3d",
                      image=b64(files[0]))
    # Click both points (proportion * rendered image size), then Confirm.
    print("point 1:", sol["pointOneProportionX"], sol["pointOneProportionY"])
    print("point 2:", sol["pointTwoProportionX"], sol["pointTwoProportionY"])

elif kind == "icon":
    question = files[1] if len(files) > 1 else ""
    sol = capzy.solve(type="TikTokCaptchaTaskProxyLess", captcha_type="icon",
                      image=b64(files[0]), question=question)
    # Click each point in order (proportion * rendered image size), then Confirm.
    for p in sol["proportionalPoints"]:
        print("click:", p["proportionX"], p["proportionY"])

else:
    sys.exit("captcha type must be whirl, slide, 3d or icon")

print("task id:", sol.task_id)
