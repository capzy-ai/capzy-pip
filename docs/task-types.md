# Task types

This page lists the task types the SDK supports, the parameters each one
takes and the fields of the solution it returns. Pass the type as `type=` and
the parameters as keyword arguments:

```python
from capzy import CapzyClient

capzy = CapzyClient()  # reads CAPZY_API_KEY
solution = capzy.solve(
    type="AntiTurnstileTaskProxyLess",
    website_url="https://example.com/login",
    website_key="0x4AAAAAAA...",
)
print(solution["token"])
```

Every section links to a runnable script in [examples/](../examples/).

## Conventions

* **Parameter names.** Names are shown in a spelling the SDK accepts.
  snake_case names are converted to the API's camelCase. Names shown in
  camelCase (for example `refImage`) have no snake_case form and must be
  written exactly as shown.
* **Variants.** Where two types are listed, the first is the `ProxyLess`
  variant (no proxy needed, we handle the routing) and the second runs through
  your proxy: add `proxy="http://user:pass@host:port"`. Types marked
  **proxy required** only work with your proxy. See [Proxies](./proxies.md).
* **Images** are sent as base64-encoded strings.
* **Solutions** are dicts. The fields listed are the ones you use; some types
  add diagnostic fields that you can ignore.
* **Snippets** on this page use the `capzy` client created above and, for
  image tasks, this helper:

  ```python
  import base64

  def b64(path):
      with open(path, "rb") as f:
          return base64.b64encode(f.read()).decode()
  ```

## Contents

| Group | Task types |
|---|---|
| Token captchas | [Cloudflare Turnstile](#cloudflare-turnstile), [reCAPTCHA v2](#recaptcha-v2), [reCAPTCHA v2 Enterprise](#recaptcha-v2-enterprise), [reCAPTCHA v3](#recaptcha-v3), [reCAPTCHA v3 Enterprise](#recaptcha-v3-enterprise), [FunCaptcha](#funcaptcha), [GeeTest v4](#geetest-v4), [GeeTest v3](#geetest-v3), [CaptchaFox](#captchafox), [MTCaptcha](#mtcaptcha), [Friendly Captcha](#friendly-captcha), [ALTCHA](#altcha), [Lemin](#lemin), [Capy](#capy), [NetEase Yidun](#netease-yidun), [Yandex SmartCaptcha](#yandex-smartcaptcha), [Tencent Captcha](#tencent-captcha), [Binance bCAPTCHA2](#binance-bcaptcha2), [Alibaba Cloud CAPTCHA](#alibaba-cloud-captcha) |
| Bot protection | [Cloudflare Challenge](#cloudflare-challenge), [AWS WAF](#aws-waf), [AWS WAF image classification](#aws-waf-image-classification), [DataDome slider](#datadome-slider), [DataDome interstitial](#datadome-interstitial), [PerimeterX](#perimeterx), [PerimeterX block replay](#perimeterx-block-replay), [PerimeterX invisible](#perimeterx-invisible), [Imperva](#imperva), [Akamai Bot Manager web](#akamai-bot-manager-web), [Akamai BMP mobile](#akamai-bmp-mobile), [Kasada](#kasada) |
| Image puzzles | [Temu](#temu), [Shopee](#shopee), [TikTok](#tiktok), [Shein](#shein) |
| Image recognition | [Image to text](#image-to-text), [Math captcha](#math-captcha), [Coordinates](#coordinates), [Rotate](#rotate) |

---

## Cloudflare Turnstile

Types: `AntiTurnstileTaskProxyLess`, `AntiTurnstileTask`

```python
solution = capzy.solve(
    type="AntiTurnstileTaskProxyLess",
    website_url="https://example.com/login",
    website_key="0x4AAAAAAA...",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | Page that shows the widget. |
| `website_key` | yes | The widget's `data-sitekey`. |
| `action` | no | The widget's `data-action`, if it has one. |
| `cdata` | no | The widget's `data-cdata`, if it has one. |

Returns `token`. Submit it in the `cf-turnstile-response` form field or pass it
to the widget's callback.

Example: [cloudflare_turnstile.py](../examples/cloudflare_turnstile.py)

## reCAPTCHA v2

Types: `ReCaptchaV2TaskProxyLess`, `ReCaptchaV2Task`

```python
solution = capzy.solve(
    type="ReCaptchaV2TaskProxyLess",
    website_url="https://example.com/login",
    website_key="6LcXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
    is_invisible=False,
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | Page that shows the widget. |
| `website_key` | yes | The widget's `data-sitekey`. |
| `is_invisible` | no | `True` for invisible widgets (`data-size="invisible"`). |
| `data_s` | no | The `data-s` value, only on pages that set one. |
| `user_agent` | no | User-Agent to solve with. |

Returns `gRecaptchaResponse`. Submit it in the `g-recaptcha-response` form
field or pass it to the widget's callback.

Example: [recaptcha_v2.py](../examples/recaptcha_v2.py)

## reCAPTCHA v2 Enterprise

Types: `ReCaptchaV2EnterpriseTaskProxyLess`, `ReCaptchaV2EnterpriseTask`

Use these when the page loads the widget from `recaptcha/enterprise.js`. The
parameters are the same as for [reCAPTCHA v2](#recaptcha-v2).

```python
solution = capzy.solve(
    type="ReCaptchaV2EnterpriseTaskProxyLess",
    website_url="https://example.com/login",
    website_key="6LcXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
)
```

Returns `gRecaptchaResponse`.

Example: [recaptcha_v2_enterprise.py](../examples/recaptcha_v2_enterprise.py)

## reCAPTCHA v3

Types: `ReCaptchaV3TaskProxyLess`, `ReCaptchaV3Task`

```python
solution = capzy.solve(
    type="ReCaptchaV3TaskProxyLess",
    website_url="https://example.com/checkout",
    website_key="6LcXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
    page_action="checkout",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | Page that runs reCAPTCHA. |
| `website_key` | yes | The `render=` key in the `api.js` URL. |
| `page_action` | recommended | The action the page passes to `grecaptcha.execute(sitekey, {action: ...})`. Defaults to `verify`. |
| `api_domain` | no | Host the page loads reCAPTCHA from, for example `www.recaptcha.net`. Defaults to `www.google.com`. |
| `user_agent` | no | User-Agent to solve with. |

Returns `gRecaptchaResponse`. It usually also includes `userAgent` and
`expireTime` (Unix time in milliseconds after which the token is no longer
valid). Send the token where the page's own script would, usually the
`g-recaptcha-response` field or a token field in the request body.

Example: [recaptcha_v3.py](../examples/recaptcha_v3.py)

## reCAPTCHA v3 Enterprise

Types: `ReCaptchaV3EnterpriseTaskProxyLess`, `ReCaptchaV3EnterpriseTask`

Use these when the page loads `recaptcha/enterprise.js` and calls
`grecaptcha.enterprise.execute`. Parameters are the same as for
[reCAPTCHA v3](#recaptcha-v3), plus:

| Parameter | Required | Description |
|---|---|---|
| `enterprise_payload` | no | Extra fields the page passes to `execute()`, for example `{"s": "..."}`. |

```python
solution = capzy.solve(
    type="ReCaptchaV3EnterpriseTaskProxyLess",
    website_url="https://example.com/checkout",
    website_key="6LcXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
    page_action="checkout",
)
```

Returns `gRecaptchaResponse`, like reCAPTCHA v3.

Example: [recaptcha_v3_enterprise.py](../examples/recaptcha_v3_enterprise.py)

## FunCaptcha

Arkose Labs FunCaptcha.

Types: `FunCaptchaTaskProxyLess`, `FunCaptchaTask`

```python
solution = capzy.solve(
    type="FunCaptchaTaskProxyLess",
    website_url="https://example.com/signup",
    website_public_key="XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX",
    funcaptcha_api_js_subdomain="example-api.arkoselabs.com",
    data="BLOB_FROM_THE_TARGET_PAGE",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | Page that shows the challenge. |
| `website_public_key` | yes | The Arkose public key. |
| `funcaptcha_api_js_subdomain` | recommended | Host that serves `api.js`, taken from the script URL `https://<host>/v2/<public-key>/api.js`. Most deployments need it. |
| `data` | no | The blob the page passes to Arkose (`data: {blob: ...}`). It is single-use: capture a fresh one for every solve. |

Returns `token`. Submit it the way the page's Arkose callback would, often the
`fc-token` form field.

Example: [funcaptcha.py](../examples/funcaptcha.py)

## GeeTest v4

Types: `GeeTestV4TaskProxyLess`, `GeeTestV4Task`

```python
solution = capzy.solve(
    type="GeeTestV4TaskProxyLess",
    website_url="https://example.com/login",
    captcha_id="b6e7caefb2533fd5b1fb05c1a3aebd6e",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | Page that shows the widget. |
| `captcha_id` | yes | The `captchaId` passed to `initGeetest4`. |
| `risk_type` | no | Only when the page passes a signed `risk_type` to `initGeetest4`. |
| `api_server` | no | Host of a privately hosted GeeTest deployment. |

Returns `captcha_id`, `lot_number`, `pass_token`, `gen_time` and
`captcha_output`. Send all five to the site's verify endpoint. `token` holds
the same five values as a JSON string.

Example: [geetest_v4.py](../examples/geetest_v4.py)

`GeeTestTaskProxyLess` and `GeeTestTask` choose the version from the
parameters: `captcha_id` selects v4, `gt` with `challenge` selects v3.

GeeTest tasks drive the live widget by its identifier and do not accept raw
puzzle images. `createTask` rejects a GeeTest task that lacks `website_url` or
an identifier (`captcha_id`, or `gt` with `challenge`) with
`ERROR_INVALID_PARAMS`.

## GeeTest v3

Types: `GeeTestV3TaskProxyLess`, `GeeTestV3Task`

```python
solution = capzy.solve(
    type="GeeTestV3TaskProxyLess",
    website_url="https://example.com/login",
    gt="022397c99c9f646f6477822485f30404",
    challenge="b6e7caefb2533fd5b1fb05c1a3aebd6e",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | Page that shows the widget. |
| `gt` | yes | The site's static `gt` key. |
| `challenge` | yes | A one-time challenge from the site's backend. Fetch a fresh one right before each solve. |

Returns `challenge`, `validate` and `seccode`; submit them as
`geetest_challenge`, `geetest_validate` and `geetest_seccode`. `token` is the
same value as `validate`.

Example: [geetest_v3.py](../examples/geetest_v3.py)

## CaptchaFox

Type: `CaptchaFoxTask` (**proxy required**). `CaptchaFoxTaskProxyLess` is
rejected with `ERROR_PROXY_REQUIRED` because tokens only verify from the IP
that solved them.

```python
solution = capzy.solve(
    type="CaptchaFoxTask",
    website_url="https://example.com/login",
    website_key="sk_XXXXXXXXXXXXXXXXXXXXXXXX",
    proxy="http://user:pass@203.0.113.10:8080",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | Page that shows the widget. |
| `website_key` | yes | The widget's `data-sitekey`. |
| `proxy` | yes | Your proxy. Submit the token through the same proxy. |
| `user_agent` | no | User-Agent to solve with. |

Returns `token`. Put it in the `cf-captcha-response` form field or pass it to
the widget's callback.

Example: [captchafox.py](../examples/captchafox.py)

## MTCaptcha

Types: `MtCaptchaTaskProxyLess`, `MtCaptchaTask`

```python
solution = capzy.solve(
    type="MtCaptchaTaskProxyLess",
    website_url="https://example.com/login",
    website_key="MTPublic-XXXXXXXXX",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | Page that shows the widget. |
| `website_key` | yes | The sitekey in the page's `mtcaptchaConfig`. |

Returns `token`. Put it in the `mtcaptcha-verifiedtoken` form field.

Example: [mtcaptcha.py](../examples/mtcaptcha.py)

## Friendly Captcha

Types: `FriendlyCaptchaTaskProxyLess`, `FriendlyCaptchaTask`

```python
solution = capzy.solve(
    type="FriendlyCaptchaTaskProxyLess",
    website_url="https://example.com/signup",
    website_key="FCMXXXXXXXXXXXXX",
    version="1",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | Page that shows the widget. |
| `website_key` | yes | The `data-sitekey` of the `.frc-captcha` element. |
| `version` | no | `"1"` (default) or `"2"` for widgets loaded from `frcapi.com`. |

Returns `token`. Put it in the `frc-captcha-solution` form field
(`frc-captcha-response` for version 2 widgets).

Example: [friendly_captcha.py](../examples/friendly_captcha.py)

## ALTCHA

Types: `AltchaTaskProxyLess`, `AltchaTask`

```python
solution = capzy.solve(
    type="AltchaTaskProxyLess",
    website_url="https://example.com/contact",
    challenge_url="https://example.com/api/altcha/challenge",
)
```

| Parameter | Required | Description |
|---|---|---|
| `challenge_url` | one of these two | The URL the widget fetches its challenge from (its `challengeurl` attribute). Capzy fetches it, through your proxy on `AltchaTask`. |
| `challenge` | one of these two | The challenge object you already fetched: `{"algorithm", "challenge", "salt", "maxnumber", "signature"}`. `challenge` and `salt` are required. Algorithms: `SHA-256` (default), `SHA-384`, `SHA-512`, `SHA-1`. |
| `website_url` | recommended | Page that shows the widget; used as the Origin and Referer when fetching `challenge_url`. |

`createTask` rejects a request with neither `challenge_url` nor `challenge`
with `ERROR_INVALID_PARAMS`.

Returns `token`, the base64 payload to submit as the `altcha` form field, and
`payload`, the same data as an object.

Example: [altcha.py](../examples/altcha.py)

## Lemin

Lemin cropped-piece captcha.

Types: `LeminTaskProxyLess`, `LeminTask`

```python
solution = capzy.solve(
    type="LeminTaskProxyLess",
    website_url="https://example.com/login",
    website_key="CROPPED_XXXXXXX_XXXXXXXXXXXXXXXX",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | Page that shows the widget. |
| `website_key` | yes | The captcha id in the Lemin script URL (`CROPPED_...`). |

Returns `answer` and `challenge_id`. Put them in the `lemin_answer` and
`lemin_challenge_id` form fields.

Example: [lemin.py](../examples/lemin.py)

## Capy

Capy puzzle captcha.

Types: `CapyTaskProxyLess`, `CapyTask`

```python
solution = capzy.solve(
    type="CapyTaskProxyLess",
    website_url="https://example.com/login",
    website_key="PUZZLE_XXXXXXXXXXXXXXXXXXXXXXXXXXXX",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | Page that shows the puzzle. |
| `website_key` | yes | The `k=` value in the Capy script URL. |
| `api_server` | no | For sites that host their own Capy server: the host from the page's `<script src=".../puzzle/get_js/?k=...">` tag. Defaults to `https://jp.api.capy.me`. |

Returns `captchakey`, `challengekey` and `answer`. Copy them into the hidden
`capy_captchakey`, `capy_challengekey` and `capy_answer` fields.

Example: [capy.py](../examples/capy.py)

## NetEase Yidun

NetEase Yidun (NECaptcha). One task type handles every Yidun variant the page
shows (slider, click puzzles).

Types: `YidunTaskProxyLess`, `YidunTask`. The older names
`YidunSliderTaskProxyLess` and `YidunSliderTask` are still accepted.

```python
solution = capzy.solve(
    type="YidunTaskProxyLess",
    website_url="https://example.com/login",
    website_key="5a0e2d04ffa44caba3f740e6a8b0fa84",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | Page that shows the captcha. |
| `website_key` | yes | The `captchaId` passed to `initNECaptcha`. |
| `user_agent` | no | User-Agent to solve with. |

Returns `token`, `validate` (the same value) and `userAgent`. Submit the token
as `NECaptchaValidate`, with the returned User-Agent.

Example: [yidun.py](../examples/yidun.py)

## Yandex SmartCaptcha

Types: `YandexSmartCaptchaTaskProxyLess`, `YandexSmartCaptchaTask`

```python
solution = capzy.solve(
    type="YandexSmartCaptchaTaskProxyLess",
    website_url="https://example.com/login",
    website_key="ysc1_XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | Page that shows the widget. |
| `website_key` | yes | The widget's `data-sitekey` (`ysc1_...`). |

Returns `token`. Put it in the `smart-token` form field. The token is
single-use and short-lived, so submit it soon after solving.

Example: [yandex.py](../examples/yandex.py)

## Tencent Captcha

Tencent Captcha (T-Captcha).

Types: `TencentTaskProxyLess`, `TencentTask`

```python
solution = capzy.solve(
    type="TencentTaskProxyLess",
    website_url="https://example.com/login",
    app_id="190000000",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | Page that shows the captcha. |
| `app_id` | yes | The numeric app id passed to `new TencentCaptcha(...)`. `website_key` is accepted as well. |
| `captcha_script` | no | URL of the site's own copy of `TCaptcha.js`, only if it loads one. |

Returns `ticket` and `randstr`. Send both to the site's verify request, as its
own callback would.

Example: [tencent.py](../examples/tencent.py)

## Binance bCAPTCHA2

Type: `BinanceCaptchaTask` (one type, no proxy variant)

Trigger the captcha in your own session first (for example by starting a
login), then send its validate id.

```python
solution = capzy.solve(
    type="BinanceCaptchaTask",
    website_url="https://www.binance.com/en/login",
    validate_id="YOUR_VALIDATE_ID",
    biz_id="login",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | recommended | Page where the captcha was triggered. |
| `validate_id` | yes | The `securityCheckResponseValidateId` from your session. |
| `biz_id` | no | The captcha scene (`bizId`). Defaults to `login`. |

Returns `token` and `validateId`. Send both on the request that triggered the
captcha.

Example: [binance.py](../examples/binance.py)

## Alibaba Cloud CAPTCHA

Types: `AntiAlibabaCaptchaTaskProxyLess`, `AntiAlibabaCaptchaTask`

```python
solution = capzy.solve(
    type="AntiAlibabaCaptchaTaskProxyLess",
    website_url="https://example.com/login",
    website_key="YOUR_APPKEY",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | Page that shows the captcha. |
| `website_key` | yes | The appkey the page passes to the captcha widget. |

Returns `token`. Submit it with the form or request the widget protects.

Example: [alibaba.py](../examples/alibaba.py)

---

## Cloudflare Challenge

The full-page "Just a moment..." check, not the Turnstile widget.

Type: `AntiCloudflareTask` (**proxy required**). `AntiCloudflareTaskProxyLess`
is rejected with `ERROR_PROXY_REQUIRED` because `cf_clearance` only works from
the IP that solved it.

```python
solution = capzy.solve(
    type="AntiCloudflareTask",
    website_url="https://example.com/",
    proxy="http://user:pass@203.0.113.10:8080",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | The protected page. |
| `proxy` | yes | Your proxy. Replay through the same proxy. |
| `user_agent` | no | User-Agent to solve with. Replay with the same one. |

Returns:

| Field | Description |
|---|---|
| `token` | The `cf_clearance` value. |
| `cookies` | All cookies to send, as a name to value map that includes `cf_clearance`. |
| `userAgent` | The User-Agent to send with every request. |

Example: [cloudflare_challenge.py](../examples/cloudflare_challenge.py)

## AWS WAF

Types: `AntiAwsWafTaskProxyLess`, `AntiAwsWafTask`

Handles both AWS WAF protections, the silent JavaScript challenge and the
visible image CAPTCHA, from the page URL. The resulting token is not tied to
the solving IP on most sites, so the `ProxyLess` type usually works.

```python
solution = capzy.solve(
    type="AntiAwsWafTaskProxyLess",
    website_url="https://example.com/",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | The protected page. |
| `aws_challenge_js` | no | URL of the page's `challenge.js`. For single-page apps where the challenge is not in the first HTML response. |
| `aws_api_js` | no | URL of the page's `jsapi.js`, for sites that integrate AWS WAF through the JavaScript SDK. |
| `aws_key`, `aws_iv`, `aws_context` | no | Values from the page's `window.gokuProps`. When you send them, also send `aws_challenge_js` or `aws_api_js`. |
| `user_agent` | no | User-Agent to solve with. |

Returns `token` (send it as the `aws-waf-token` cookie), `userAgent` and
`cookies`.

Example: [aws_waf.py](../examples/aws_waf.py)

## AWS WAF image classification

Type: `AwsWafClassification`

Answers only the image-grid step ("choose all the chairs") of an AWS WAF
CAPTCHA that you drive in your own browser. For a full solve that returns the
token, use [AWS WAF](#aws-waf).

```python
solution = capzy.solve(
    type="AwsWafClassification",
    images=[b64(f"tile_{i}.png") for i in range(9)],
    question="aws:grid:chair",
)
```

| Parameter | Required | Description |
|---|---|---|
| `images` | yes | Up to 9 grid tiles, top-left to bottom-right, captured as the browser renders them. AWS's raw tile bytes are obfuscated and are rejected with `ERROR_INVALID_TASK_DATA`. |
| `question` | yes | `aws:grid:<object>`, for example `aws:grid:chair`. Other question types are rejected with `ERROR_TASK_NOT_SUPPORTED`. |

Returns `objects` (0-based indices of the matching tiles) and `label`. The
task is solved while `createTask` runs, so the first poll returns the answer.

Example: [aws_waf_classification.py](../examples/aws_waf_classification.py)

## DataDome slider

Type: `DataDomeSlider` (**proxy required**). The older name
`DataDomeSliderTask` is still accepted.

The solver loads the protected page itself through your proxy and solves
whatever DataDome shows there (slider or device check).

```python
solution = capzy.solve(
    type="DataDomeSlider",
    website_url="https://example.com/protected-page",
    proxy="http://user:pass@203.0.113.10:8080",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | The protected page. |
| `proxy` | yes | Your proxy. Replay through the same proxy. |
| `user_agent` | no | User-Agent to solve with. Replay with the same one. |
| `captcha_url` | no | A captured `geo.captcha-delivery.com` URL. Not needed; a URL containing `t=bv` is rejected with `ERROR_IP_BLOCKED` because DataDome has blocked that IP. |

Returns:

| Field | Description |
|---|---|
| `token` | The `datadome` cookie value. |
| `cookie` | The same cookie as a full `Set-Cookie` string. |
| `userAgent` | The User-Agent the cookie is bound to. |

Example: [datadome.py](../examples/datadome.py)

## DataDome interstitial

The full-page device check that DataDome shows before the real page loads.

Type: `DataDomeInterstitial`. The older name `DataDomeInterstitialTask` is
still accepted. Always send your proxy: the cookie is bound to the solving IP.

```python
solution = capzy.solve(
    type="DataDomeInterstitial",
    website_url="https://example.com/",
    proxy="http://user:pass@203.0.113.10:8080",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | The page that shows the device check. |
| `proxy` | yes | Your proxy. Replay through the same proxy. |
| `user_agent` | no | User-Agent to solve with. Replay with the same one. |

Returns `token`, `cookie` and `userAgent`, as for the
[DataDome slider](#datadome-slider).

## PerimeterX

PerimeterX (HUMAN Security) "press and hold" challenge.

Type: `AntiPerimeterXTask` (**proxy required**). `AntiPerimeterXTaskProxyLess`
is rejected with `ERROR_PROXY_REQUIRED` because the cookies only work from the
IP that earned them.

```python
solution = capzy.solve(
    type="AntiPerimeterXTask",
    website_url="https://example.com/",
    proxy="http://user:pass@203.0.113.10:8080",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | The protected page. |
| `proxy` | yes | Your proxy. Replay through the same proxy. |
| `user_agent` | no | User-Agent to solve with. Replay with the same one. |

Returns:

| Field | Description |
|---|---|
| `token` | The `_px3` value. |
| `cookie` | All `_px` cookies as a ready-to-use `Cookie` header. |
| `cookies` | The same cookies as a list of `{name, value, domain, path}`. |
| `userAgent` | The User-Agent to send with every request. |

Example: [perimeterx.py](../examples/perimeterx.py)

## PerimeterX block replay

Type: `AntiPerimeterXBlockTask` (**proxy required**)

Use this when your own request was blocked with a PerimeterX 403. You send the
block, and Capzy solves it in that same session, so the clearance is tied to
your existing visitor id.

```python
solution = capzy.solve(
    type="AntiPerimeterXBlockTask",
    website_url="https://example.com/protected",
    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) ...",
    block_data="<!doctype html><html>...</html>",
    cookies="_pxvid=...; _pxhd=...",
    proxy="http://user:pass@203.0.113.10:8080",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | The URL that returned the 403. |
| `proxy` | yes | The proxy the blocked request used. |
| `user_agent` | yes | The User-Agent the blocked request used. |
| `block_data` | yes | The raw 403 response body: the HTML block page or the JSON block payload. |
| `cookies` | yes | Cookies from the blocked session: a list of `{name, value}`, a `{name: value}` dict, or a `"a=b; c=d"` string. |
| `block_mode` | no | `"html"` or `"xhr"`. Detected from `block_data` when omitted. |
| `pxAppId`, `uuid`, `vid`, `pxhd` | no | Override the session values parsed from `block_data`. |

Returns the same fields as [PerimeterX](#perimeterx), plus `uuid` and `vid`
(the visitor id the clearance is bound to) and `consumedBlock`, `blockAppId`
and `blockHostUrl`, which confirm the block you sent was used.

## PerimeterX invisible

Type: `PerimeterXInvisibleTask` (**proxy required**)

For sites that issue PerimeterX clearance without showing a challenge. Capzy
loads the page, lets PerimeterX observe a real session and returns the cookies
it issues. If a challenge does appear, it is solved.

```python
solution = capzy.solve(
    type="PerimeterXInvisibleTask",
    website_url="https://example.com/login",
    proxy="http://user:pass@203.0.113.10:8080",
)
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | The page to get clearance for. |
| `proxy` | yes | Your proxy. Replay through the same proxy. |
| `user_agent` | no | User-Agent to solve with. |

Returns `token`, `cookie`, `cookies` and `userAgent` as for
[PerimeterX](#perimeterx), and `vid` when one was issued.

## Imperva

Imperva (Incapsula) `reese84` and `___utmvc` challenges.

Types: `AntiImpervaTaskProxyLess`, `AntiImpervaTask`. The result is not tied to
the solving IP, so the `ProxyLess` type works.

```python
solution = capzy.solve(
    type="AntiImpervaTaskProxyLess",
    website_url="https://www.example.com/",
    version="reese84",
)
cookies = {c["name"]: c["value"] for c in solution["cookies"]}
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | The protected page. |
| `version` | yes | `"reese84"` for the current challenge, `"utmvc"` for the older `___utmvc` cookie. |
| `script_url` | reese84: no, utmvc: yes | reese84: the challenge script URL from the page. It changes on every load, so capture it right before solving, or omit it and Capzy finds it. utmvc: the `_Incapsula_Resource` script URL. |
| `cookies` | utmvc: yes | Every `incap_ses_*` cookie of your session, as a list of `{name, value}`. |
| `user_agent` | no | User-Agent to solve with. Replay with the same one. |

`createTask` rejects a missing or unknown `version`, and a `utmvc` request
without `script_url` or `cookies`, with `ERROR_INVALID_PARAMS`.

Returns, for `reese84`: `reese84` (the cookie value), `cookies` (every cookie
to set, as a list of `{name, value, ...}`), `userAgent` and `domain`. For
`utmvc`: `utmvc` (set it as the `___utmvc` cookie), `userAgent` and `domain`.

Example: [imperva.py](../examples/imperva.py)

## Akamai Bot Manager web

Akamai Bot Manager on websites (the `_abck` cookie).

Type: `AntiAkamaiWebTask` (**proxy required**). `AntiAkamaiWebTaskProxyLess` is
rejected with `ERROR_PROXY_REQUIRED` because the cookies only work from the IP
that solved them. For native mobile apps, see
[Akamai BMP mobile](#akamai-bmp-mobile).

```python
solution = capzy.solve(
    type="AntiAkamaiWebTask",
    website_url="https://example.com/protected-page",
    proxy="http://user:pass@203.0.113.10:8080",
)
raw = solution["cookies"]
cookies = raw if isinstance(raw, dict) else {c["name"]: c["value"] for c in raw}
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | The protected page. |
| `proxy` | yes | Your proxy. Replay through the same proxy. |
| `user_agent` | no | User-Agent to solve with. Replay with the same one. |

Returns `cookies` (`_abck`, `bm_sz` and the other Akamai cookies, as a name to
value map or a list of `{name, value, ...}`) and `userAgent`. Replay through
the same proxy, with the returned User-Agent and an HTTP client with a real
browser TLS fingerprint (`pip install "capzy[tls]"`).

Example: [akamai_web.py](../examples/akamai_web.py)

## Akamai BMP mobile

Akamai Bot Manager Premier for native iOS and Android apps: generates the
sensor the app's SDK sends in the `X-acf-sensor-data` header.

Types: `AntiAkamaiBMPTaskProxyLess`, `AntiAkamaiBMPTask`. The sensor is not
tied to an IP, so the `ProxyLess` type works.

```python
solution = capzy.solve(
    type="AntiAkamaiBMPTaskProxyLess",
    package_name="com.example.app",
    version="3.3.4",
    platform="android",
    count=2,
)
```

| Parameter | Required | Description |
|---|---|---|
| `package_name` | yes | The protected app's bundle id. |
| `version` | yes | The Akamai BMP SDK version bundled in the app, for example `"3.3.4"`. |
| `platform` | no | `"android"` (default) or `"ios"`. |
| `count` | no | Number of sensors to generate in one task, 1 to 50. Defaults to 1. |
| `device_id` | no | A `deviceId` from an earlier task, to keep the same device for a session. |

Returns:

| Field | Description |
|---|---|
| `sensors` | List of sensor strings. Send one per request in the `X-acf-sensor-data` header. |
| `sensor` | The first sensor. |
| `deviceId` | The device the sensors describe. Pass it as `device_id` on later tasks. |
| `version`, `platform` | Echo of the request. |
| `brand`, `model`, `androidVersion` | Android: the device. Keep your request's User-Agent consistent with it. |
| `hardware`, `iosVersion` | iOS: the device. |

Example: [akamai_bmp.py](../examples/akamai_bmp.py)

## Kasada

Type: `KasadaCaptchaTask` (**proxy required**). `KasadaCaptchaTaskProxyLess` is
rejected with `ERROR_PROXY_REQUIRED` because the headers only work from the IP
that produced them.

```python
solution = capzy.solve(
    type="KasadaCaptchaTask",
    website_url="https://example.com/login",
    proxy="http://user:pass@203.0.113.10:8080",
)
headers = {k: v for k, v in solution.items() if k.startswith("x-kpsdk-") and v}
headers["User-Agent"] = solution["userAgent"]
```

| Parameter | Required | Description |
|---|---|---|
| `website_url` | yes | An HTML page on the protected site. The Kasada script URL (ending in `/p.js`) is rejected. |
| `proxy` | yes | Your proxy. Send the protected request through the same proxy. |
| `user_agent` | no | User-Agent to solve with. |

Returns the `x-kpsdk-*` headers (`x-kpsdk-ct`, `x-kpsdk-cd`, `x-kpsdk-v`,
`x-kpsdk-h` and others; some can be empty), `userAgent`, and `cookies` (the
`KP_UIDz` cookies). Send every non-empty `x-kpsdk-*` header, the User-Agent
and the cookies on the protected request.

Example: [kasada.py](../examples/kasada.py)

---

## Temu

Types: `TemuCaptchaTaskProxyLess`, `TemuCaptchaTask`. The proxy variant
requires a proxy.

Temu shows one of three puzzles. There is no token: capture the puzzle image
from the widget in your browser session, send it, and replay the returned
positions in that same session. `createTask` rejects a request without
`image` with `ERROR_INVALID_PARAMS`.

```python
solution = capzy.solve(
    type="TemuCaptchaTaskProxyLess",
    challenge_type="slide",
    image=b64("background.png"),
    piece_image=b64("piece.png"),
    puzzle_width=270,
)
```

| Parameter | Required | Description |
|---|---|---|
| `challenge_type` | yes | `"slide"`, `"swap"` or `"click"`. |
| `image` | yes | The puzzle image (for `slide`, the background with the gap). |
| `piece_image` | slide | The sliding piece, when the widget shows it separately. |
| `refImage` | swap | The reference image, when the widget shows one. |
| `question` | click | The prompt text shown with the puzzle. |
| `puzzle_width`, `puzzle_height` | recommended | Size the puzzle is rendered at on the page, in CSS pixels, so the returned positions match your widget. |

Returns, by `challenge_type`:

| Type | Fields | What to do |
|---|---|---|
| `slide` | `slideProportion`, `slideDistance` | Drag the handle by `slideProportion * (track width - handle width)`, or by `slideDistance` CSS pixels. |
| `swap` | `coordinates`: two `{x, y}` points | Drag the first point onto the second. |
| `click` | `clickTargets`: list of `{x, y}` | Click each point in order. |

Example: [temu.py](../examples/temu.py)

## Shopee

Types: `ShopeeSliderTaskProxyLess`, `ShopeeSliderTask`,
`ShopeeCurveTaskProxyLess`, `ShopeeCurveTask`

Image in, answer out: you send the background and the piece, Capzy returns
where the piece belongs, and you perform the drag in your own session. The
browser helper `capzy.solvers.shopee` extracts the images, drags and retries
for you; see [Browser solvers](./browser-solvers.md).

```python
solution = capzy.solve(
    type="ShopeeSliderTaskProxyLess",
    image=b64("background.png"),
    piece_image=b64("piece.png"),
)
```

| Parameter | Required | Description |
|---|---|---|
| `image` | yes | The background with the gap, base64. |
| `piece_image` | yes | The movable piece, base64. |
| `challenge_type` | no | `"line"` (default) or `"curve"` (the piece follows an arc). This parameter, not the task type, selects the algorithm. |
| `trajectory` | no | Curve only: piece positions you sampled while moving the slider, as a list of `{"sliderPos", "pieceX", "pieceY"}` in image pixels. |

Returns, for `line` (and for `curve` without a trajectory):

| Field | Description |
|---|---|
| `slideXProportion` | The gap's centre as a fraction (0 to 1) of the background width. Multiply by the rendered puzzle width. |
| `slideOffset` | The same position in background-image pixels. |
| `candidates` | Likely gap positions, best first, as `{x, proportion}`. Try the next one if Shopee rejects the drag. |
| `puzzleWidth`, `puzzleHeight` | Size of the background image in pixels. |

For `curve` with a `trajectory`, returns `pixelsFromSliderOrigin`: how far to
drag the slider from its start, in the same units as `sliderPos`.

Examples: [shopee_slider.py](../examples/shopee_slider.py),
[shopee_curve.py](../examples/shopee_curve.py)

## TikTok

TikTok and other ByteDance products (CapCut, Lark, Douyin).

Types: `TikTokCaptchaTaskProxyLess`, `TikTokCaptchaTask`. Neither needs a proxy.

Image in, answer out. The recommended way to solve TikTok captchas is the
browser helper `capzy.solvers.tiktok`, which detects the challenge, sends the
images, performs the drag or clicks and retries; see
[Browser solvers](./browser-solvers.md). To call the task directly, choose the
subtype with `captcha_type`:

| `captcha_type` | Send | Returns |
|---|---|---|
| `whirl` (rotate) | `inner_image`, `outer_image`, optional `slider_width` | `angle`, `slideProportion`, `distance` |
| `slide` | `image` (background), `piece_image`, optional `puzzle_width` | `slideXProportion`, `distance` |
| `3d` | `image` | `pointOneProportionX`, `pointOneProportionY`, `pointTwoProportionX`, `pointTwoProportionY` |
| `icon` | `image`, `question` | `proportionalPoints` |

```python
solution = capzy.solve(
    type="TikTokCaptchaTask",
    captcha_type="whirl",
    inner_image=b64("inner.png"),
    outer_image=b64("outer.png"),
    slider_width=300,
)
```

Example: [tiktok.py](../examples/tiktok.py)

## Shein

The Shein captcha is solved with the browser helper `capzy.solvers.shein`,
which uses the `SheinCaptchaTask` type internally. See
[Browser solvers](./browser-solvers.md).

---

## Image to text

Type: `ImageToTextTask`

```python
solution = capzy.solve(type="ImageToTextTask", body=b64("captcha.png"), case="mixed")
```

| Parameter | Required | Description |
|---|---|---|
| `body` | yes | The captcha image, base64. |
| `case` | no | Characters to return: `"mixed"` (default), `"letters"`, `"numbers"` or `"alphanumeric"`. |

Returns `text`. The task is solved while `createTask` runs, so `solve()`
returns after the first poll.

Example: [image_to_text.py](../examples/image_to_text.py)

## Math captcha

"What is 7 + 3?" style images.

Type: `MathCaptchaTask`

```python
solution = capzy.solve(type="MathCaptchaTask", body=b64("captcha.png"))
```

| Parameter | Required | Description |
|---|---|---|
| `body` | yes | The captcha image, base64. |

Returns `text` (the result to type in) and `expression` (the expression that
was read).

Example: [math_captcha.py](../examples/math_captcha.py)

## Coordinates

"Click the cat" style images.

Type: `CoordinatesTask`

```python
solution = capzy.solve(
    type="CoordinatesTask",
    body=b64("challenge.png"),
    comment="Click the cat",
)
```

| Parameter | Required | Description |
|---|---|---|
| `body` | yes | The challenge image, base64. |
| `comment` | recommended | The instruction shown with the image. The answer depends on it. |

Returns `coordinates`, a list of `{x, y}` points in the image's own pixels
(`clickTargets` holds the same list). Scale each point by
`rendered width / image width` before clicking it on the page.

Example: [coordinates.py](../examples/coordinates.py)

## Rotate

Rotate-to-upright images.

Type: `RotateTask`

```python
solution = capzy.solve(type="RotateTask", body=b64("tilted.png"))
```

| Parameter | Required | Description |
|---|---|---|
| `body` | yes | The rotated image, base64. |

Returns `angle`: how many degrees to rotate the image clockwise to make it
upright.

Example: [rotate.py](../examples/rotate.py)

---

## Other task types

The API supports more task types than this page covers. They are documented
at [capzy.ai/docs](https://capzy.ai/docs), and the SDK can send any of them:
pass the type as `type=` and its parameters as keyword arguments, in camelCase
when the SDK has no snake_case form for them.

---

Next: [Proxies](./proxies.md)
