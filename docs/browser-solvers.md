# Browser solvers: TikTok, Shopee and Shein

Some captchas are image puzzles that you must answer inside your own browser
session: drag a slider, rotate a disc, click the right objects. The answer is
only accepted when it is performed with realistic pointer motion, in the same
session and from the same IP that loaded the challenge.

`capzy.solvers` does that whole job in one call:

1. finds the captcha on the page and identifies its type,
2. reads the challenge images and sends them to Capzy,
3. performs the drag or clicks with human-like motion,
4. checks whether the site accepted the answer,
5. retries on a fresh challenge when it did not.

| Site | Module | Challenges handled |
|---|---|---|
| TikTok (also CapCut, Lark, Douyin) | `capzy.solvers.tiktok` | rotate (`whirl`), slide puzzle (`slide`), two matching objects (`3d`), icon select (`icon`) |
| Shopee (all regions) | `capzy.solvers.shopee` | puzzle slider, both widget generations |
| Shein | `capzy.solvers.shein` | "I am human" checkbox, icon challenge, slide puzzle |

## Install

The SDK does not install a browser library for you. Use the one you already
have:

```bash
pip install capzy playwright && playwright install chromium
# or
pip install capzy selenium
```

## Usage

Every module exposes the same `solve` function. It accepts a Playwright page
(async or sync API) or a Selenium WebDriver.

```python
from capzy.solvers import tiktok

# Playwright, async API
outcome = await tiktok.solve(page)

# Playwright, sync API, or Selenium
outcome = tiktok.solve(page_or_driver)

if outcome:
    print("solved in", len(outcome.attempts), "attempt(s)")
else:
    print(outcome.status, outcome.error)
```

Call it at the point in your flow where the captcha appears (after the login
click, the page load, and so on). It waits up to `wait_timeout` seconds
(default 15) for the captcha to show up, so you do not need your own wait.

The API key comes from the `CAPZY_API_KEY` environment variable. To pass it
explicitly, or to share one client across many solves, use `api_key=` or
`client=`:

```python
from capzy import CapzyClient

capzy = CapzyClient("capzy_...")
outcome = await tiktok.solve(page, client=capzy)
```

Explicit per-driver functions are also available if you prefer them:
`solve_playwright_async`, `solve_playwright` and `solve_selenium`.

## Retries

Retrying is built in and on by default. Each attempt solves the challenge
currently on screen. When the site rejects the answer, the helper moves to a
fresh challenge (it clicks the widget's refresh button when the rejected
challenge stays on screen) and tries again, up to `max_attempts`.

You stay in control through three options:

| Option | Default | Effect |
|---|---|---|
| `max_attempts` | TikTok 3, Shopee 4, Shein 3 | How many challenges to try before giving up. |
| `on_attempt` | `None` | Called with each `Attempt`. Return `False` to stop retrying. |
| `refresh` | `True` | Ask the widget for a new challenge after a rejection when it does not load one by itself. |

```python
def on_attempt(attempt):
    print(attempt.number, attempt.captcha_type, attempt.passed, attempt.error)
    if attempt.number >= 2 and not attempt.passed:
        return False          # stop after two failures

outcome = await tiktok.solve(page, max_attempts=5, on_attempt=on_attempt)
```

Calling `solve` again later is also safe. It always works on whatever
challenge is currently on the page, and returns `status="no_captcha"` when
there is none.

### What you get back

`solve` returns a `SolveOutcome`. It is truthy only when the captcha was
solved.

| Field | Meaning |
|---|---|
| `status` | `"solved"`, `"failed"` (attempts used up or stopped by `on_attempt`), or `"no_captcha"` |
| `solved` | `True` when `status == "solved"` |
| `captcha_type` | Last challenge type seen, for example `"whirl"` or `"slider"` |
| `attempts` | List of `Attempt`, in order |
| `task_ids` | Capzy task ids used, for support requests |
| `error` | Why the last attempt failed, when the outcome is not solved |

Each `Attempt` has `number`, `captcha_type`, `task_id`, `solution` (the answer
Capzy returned), `passed`, `error` and, for Shopee, `candidate` (which ranked
answer was tried, 0 is the best).

### Errors

Problems a retry cannot fix are raised as `ApiError`: an invalid API key, an
empty balance, a task type your account cannot use. Everything else (a
challenge Capzy could not solve, a timeout, a network hiccup, an image that
could not be read) is recorded on the attempt and retried. See
[error-handling.md](./error-handling.md).

### Cost

Each attempt that sends a challenge to Capzy is one task. Tasks that fail or
time out are not charged. Shopee's retries on the same puzzle reuse the answer
already returned and cost nothing extra.

## TikTok

```python
from capzy.solvers import tiktok

outcome = await tiktok.solve(page)                       # detect the type
outcome = await tiktok.solve(page, captcha_type="3d")    # or force one
```

| Type | What the helper does |
|---|---|
| `whirl` (rotate) | Sends the outer ring and inner disc, drags the slider by `(track width - handle width) * angle / 360`. |
| `slide` (puzzle) | Sends the background and piece, then drags while watching the piece and releases when it sits on the gap. |
| `3d` | Sends the image, clicks the two matching objects, waits for Confirm to enable and clicks it. |
| `icon` | Sends the image and the instruction text, clicks the icons in order, then Confirm. |

Options: `captcha_type`, `max_attempts`, `wait_timeout`, `refresh`,
`on_attempt`, `report`, `task_type` (default `TikTokCaptchaTaskProxyLess`).

The same widget protects CapCut, Lark and Douyin; the helper works there too.

## Shopee

```python
from capzy.solvers import shopee

outcome = await shopee.solve(page)
```

Shopee's puzzle shows two gap-like spots on the photo, the real gap and a
decoy. Capzy returns ranked candidates. The helper drags the handle while
reading the piece's real position on the page and releases when the piece is
on the best candidate, so it lands correctly on every region, screen size and
zoom level, including Shopee's curved piece paths.

When Shopee rejects a drag:

* if the same puzzle stays on screen, the next candidate is tried without a new
  task (`candidates_per_puzzle`, default 2);
* if Shopee loads a new puzzle, that puzzle is solved as the next attempt.

Not every answer is accepted on the first puzzle, and Shopee usually serves a
new puzzle after a rejection, so expect some solves to take two or three
puzzles. That is what `max_attempts` (default 4) is for.

Shopee is region-locked. Browse each regional site (shopee.co.id,
shopee.com.br, shopee.com.mx, shopee.tw, ...) from an IP in that country, or
the slider may never appear.

Options: `max_attempts`, `candidates_per_puzzle`, `wait_timeout`, `refresh`,
`on_attempt`, `report`, `task_type` (default `ShopeeSliderTaskProxyLess`).

## Shein

```python
from capzy.solvers import shein

outcome = shein.solve(driver)
```

On Shein's `/risk/challenge` page the helper ticks the "I am human" checkbox,
waits for the icon challenge, captures the scene and the reference bar, clicks
the icons in the order the bar shows and presses Confirm. Regions that serve a
slide puzzle instead are handled automatically.

Options: `max_attempts`, `wait_timeout`, `on_attempt`, `report`, `task_type`
(default `SheinCaptchaTask`).

## Outcome reporting

With `report=True` (the default) the helper tells Capzy whether each answer
was accepted, using `report_correct` / `report_incorrect`. Reports are free and
help improve accuracy for your traffic. Pass `report=False` to turn them off.

## Tips

* Keep one IP for the whole session. The site binds the challenge to the IP
  and cookies that loaded it, and the helper performs the answer in that same
  session.
* Capzy only needs the images for these tasks, so the proxyless task types are
  the right choice even when your browser uses a proxy.
* Run headed or with a well-configured browser profile where you can. Sites
  that distrust a session keep issuing new challenges no matter how good the
  answers are.

## Doing it yourself

If you drive the browser yourself and only want the answer, send the images
directly. See [task-types.md](./task-types.md) and the examples
[tiktok.py](../examples/tiktok.py) and
[shopee_slider.py](../examples/shopee_slider.py). The answers are proportions
of the image, so multiply them by the rendered size on your page:

| Answer | Apply it as |
|---|---|
| TikTok `angle` | slider drag = `(track width - handle width) * angle / 360` |
| TikTok `slideXProportion` | piece moves right by `slideXProportion * rendered background width` |
| TikTok `pointOneProportionX/Y`, `pointTwoProportionX/Y`, `proportionalPoints` | click `x = left + px * width`, `y = top + py * height` on the image |
| Shopee `candidates[i].proportion` | the gap centre is at `proportion * rendered puzzle width`; drag until the piece's centre reaches it |
