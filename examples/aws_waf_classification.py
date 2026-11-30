"""Pick the matching tiles in an AWS WAF image-grid CAPTCHA.

Use this when you already drive the AWS WAF CAPTCHA in your own browser and
only need the "choose all the chairs" step answered. For a full solve that
returns the aws-waf-token, use aws_waf.py instead.

Capture each tile as the browser renders it (for example a screenshot of the
tile). The raw image bytes AWS downloads are obfuscated and are rejected.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python aws_waf_classification.py
"""

import base64

from capzy import CapzyClient

TILES = [f"tile_{i}.png" for i in range(9)]  # top-left to bottom-right


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="AwsWafClassification",
    images=[b64(path) for path in TILES],
    question="aws:grid:chair",  # aws:grid:<object>, not the free-text prompt
)

# `objects` holds 0-based tile indices: click those tiles, then submit.
print("matching tiles:", solution["objects"])
print("label:         ", solution["label"])
