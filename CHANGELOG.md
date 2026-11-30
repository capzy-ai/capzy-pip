# Changelog

All notable changes to `capzy` are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project
follows [Semantic Versioning](https://semver.org/).

## [0.1.1] - 2026-11-30

### Removed

- `report_correct()` and `report_incorrect()` on `CapzyClient` and
  `AsyncCapzyClient`.
- The browser solvers no longer report each attempt's outcome to Capzy, and
  their `report` option is gone.

## [0.1.0] - 2026-11-30

### Added

- Browser solvers for TikTok, Shopee and Shein in `capzy.solvers`. One
  `solve(page_or_driver)` call detects the captcha, solves it, performs the
  drag or clicks, checks the site's verdict and retries on a fresh challenge.
  Works with Playwright (async and sync API) and Selenium. Returns a
  `SolveOutcome` with every attempt; `max_attempts` and `on_attempt` control
  retrying.
- TikTok: rotate, slide, 3D and icon challenges, detected from the current
  widget markup. Slide puzzles are placed with a closed-loop drag.
- Shopee: closed-loop drag onto the gap that works at any rendered size. After
  a rejected drag the retry is the next puzzle Shopee loads (the helper clicks
  refresh if the rejected one stays up); a rejected puzzle is never re-solved.
- `CapzyClient()` reads the API key from the `CAPZY_API_KEY` environment
  variable when none is passed.
- `proxy="http://user:pass@host:port"` (or `host:port:user:pass`) on any task.
- `solve()` returns a `Solution`, a dict that also carries `task_id` and `cost`.
- `report_correct(task_id)` and `report_incorrect(task_id)`.
- `AsyncCapzyClient` with the same methods as coroutines.
- Automatic retries with backoff for capacity limits, network errors and HTTP
  429/5xx (`max_retries`, default 3). A createTask that may have reached the
  server is never re-sent.
- `NetworkError` and `ApiError.retryable`.
- More snake_case parameter names mapped to the API's camelCase.
- Test suite: client unit tests and browser-solver tests on Playwright (sync
  and async) and Selenium.

### Fixed

- A task that failed on the server raised `ApiError` instead of
  `TaskFailedError`.
- The TikTok helper did not recognise the current TikTok widget.
- The Shopee helper computed the drag distance incorrectly and only worked
  when the images were inline `data:` URLs.
- Selenium drags took 250 ms per mouse step.
- The browser helpers blocked the asyncio event loop while waiting for a
  solution.
- `pyproject.toml` and `capzy/_version.py` disagreed on the version; the
  version now lives only in `capzy/_version.py`.
- Many examples sent parameters the API does not read or read fields it does
  not return; every example was checked against the API.

### Changed

- `poll_interval` now defaults to 1 second and is the minimum spacing between
  polls; the API holds each poll open until the task finishes.
- Browser helpers take `max_attempts`; `retries` is still accepted.

### Removed

- `report_score()` and the `min_score` parameter mapping.

## [0.0.2] - 2026-05-16

### Fixed

- Corrected GitHub repo URL in README, docs, and `pyproject.toml`
  project metadata (was `github.com/capzy/capzy-pip`, now
  `github.com/capzy-ai/capzy-pip`).
- Removed obsolete "PyPI listing pending approval" callouts now that
  `pip install capzy` works.

## [0.0.1] - 2026-05-16

Initial release on PyPI.

### Added

- `CapzyClient`: sync HTTP client with `solve`, `create_task`,
  `get_task_result`, `report_score`, `get_balance`.
- `solve(type=..., **params)`: submits + polls. Single-call solve for
  every supported captcha; takes the wire-level task `type` as a string
  and the task params as kwargs.
- Auto camelCase conversion of snake_case task params
  (`website_url` → `websiteURL`, `proxy_address` → `proxyAddress`, etc.)
  so you can write Python-style names without thinking about the wire
  format. CamelCase passes through untouched.
- `ApiError`, `TaskFailedError`, `TaskTimeoutError` for structured error
  handling; refunded tasks raise rather than silently succeed.
- Per-call polling tunables (`poll_interval`, `max_wait`).
- Session injection for proxies / retries / custom TLS.
- Examples for every currently-supported captcha service
  (Cloudflare Turnstile / Challenge, reCAPTCHA v2/v3 and Enterprise,
  FunCaptcha, GeeTest v3 / v4, CaptchaFox, MTCaptcha, Friendly Captcha,
  ALTCHA, Lemin, Capy, NetEase Yidun, Yandex SmartCaptcha, Binance
  bCAPTCHA2, Tencent, Shopee Slider, Shopee Curve, Temu, Alibaba,
  AWS WAF, DataDome, PerimeterX, Imperva, Akamai BMP, Kasada,
  Image-to-Text, Math, Coordinates, Rotate).
- Documentation set under [docs/](./docs).
