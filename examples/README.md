# Examples

Standalone, copy-paste-ready scripts, one per supported captcha type.

Every script follows the same shape:

```python
import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="AntiTurnstileTask" if PROXY else "AntiTurnstileTaskProxyLess",
    proxy=PROXY,
    website_url="https://example.com/login",
    website_key="0x4AAAAAAA...",
)
print(solution["token"])
```

Each script runs one solve. When a task type has a proxy variant, setting
`CAPZY_PROXY` switches to it. A few types return answers that only work from
the IP that solved them (Cloudflare challenge, CaptchaFox, DataDome,
PerimeterX, Kasada, Akamai web); those scripts require `CAPZY_PROXY` and
exit with a message when it is missing.

## Run one

```bash
pip install capzy
export CAPZY_API_KEY="capzy_..."
export CAPZY_PROXY="http://user:pass@host:port"   # optional for most scripts
python cloudflare_turnstile.py
```

Don't have a key yet? Get one at **https://capzy.ai/auth/register**.
Every new account starts with **$0.10 in free credits**, enough for
50 to 100 test solves before you pay a cent.

## Index

| File | What it shows |
|---|---|
| [cloudflare_turnstile.py](./cloudflare_turnstile.py) | Cloudflare Turnstile |
| [cloudflare_challenge.py](./cloudflare_challenge.py) | Cloudflare challenge page, cf_clearance (proxy required) |
| [captchafox.py](./captchafox.py) | CaptchaFox (proxy required) |
| [recaptcha_v2.py](./recaptcha_v2.py) | reCAPTCHA v2 (checkbox + invisible) |
| [recaptcha_v2_enterprise.py](./recaptcha_v2_enterprise.py) | reCAPTCHA v2 Enterprise |
| [recaptcha_v3.py](./recaptcha_v3.py) | reCAPTCHA v3 |
| [recaptcha_v3_enterprise.py](./recaptcha_v3_enterprise.py) | reCAPTCHA v3 Enterprise |
| [funcaptcha.py](./funcaptcha.py) | FunCaptcha (Arkose) |
| [geetest_v4.py](./geetest_v4.py) | GeeTest v4 |
| [geetest_v3.py](./geetest_v3.py) | GeeTest v3 |
| [image_to_text.py](./image_to_text.py) | Generic OCR captchas |
| [math_captcha.py](./math_captcha.py) | Math image captchas |
| [coordinates.py](./coordinates.py) | "Click the cat" coordinate captchas |
| [rotate.py](./rotate.py) | Rotate-to-upright captchas |
| [datadome.py](./datadome.py) | DataDome slider and device check (proxy required) |
| [aws_waf.py](./aws_waf.py) | AWS WAF challenge and CAPTCHA (aws-waf-token) |
| [aws_waf_classification.py](./aws_waf_classification.py) | AWS WAF image-grid tiles only |
| [binance.py](./binance.py) | Binance bCAPTCHA2 |
| [perimeterx.py](./perimeterx.py) | PerimeterX / HUMAN (proxy required) |
| [alibaba.py](./alibaba.py) | Alibaba Cloud CAPTCHA |
| [temu.py](./temu.py) | Temu (slide, swap, click) |
| [tiktok_browser.py](./tiktok_browser.py) | TikTok in your own browser: detect, solve, drag or click, verify, retry |
| [tiktok.py](./tiktok.py) | TikTok answer from the challenge images (rotate, slide, 3d, icon) |
| [friendly_captcha.py](./friendly_captcha.py) | Friendly Captcha |
| [mtcaptcha.py](./mtcaptcha.py) | MTCaptcha |
| [altcha.py](./altcha.py) | ALTCHA |
| [lemin.py](./lemin.py) | Lemin Cropped |
| [shopee_browser.py](./shopee_browser.py) | Shopee slider in your own browser, with retries |
| [shopee_slider.py](./shopee_slider.py) | Shopee slider, from the captcha images |
| [shopee_curve.py](./shopee_curve.py) | Shopee curve slider, from the captcha images |
| [tencent.py](./tencent.py) | Tencent |
| [yandex.py](./yandex.py) | Yandex SmartCaptcha |
| [kasada.py](./kasada.py) | Kasada (proxy required) |
| [imperva.py](./imperva.py) | Imperva Incapsula (reese84, utmvc) |
| [akamai_web.py](./akamai_web.py) | Akamai Bot Manager for websites (proxy required) |
| [akamai_bmp.py](./akamai_bmp.py) | Akamai Bot Manager mobile sensors |
| [capy.py](./capy.py) | Capy Puzzle |
| [yidun.py](./yidun.py) | NetEase Yidun |
| [shein_browser.py](./shein_browser.py) | Shein risk challenge in your own browser (Selenium) |
| [balance_check.py](./balance_check.py) | Print account balance |
