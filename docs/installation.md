# Installation

## Requirements

* Python 3.9 or later (3.9 to 3.13 are supported).
* Linux, macOS or Windows. The package is pure Python and has no build step.
* One runtime dependency, `requests >= 2.28`, installed automatically.

## Install from PyPI

```bash
pip install capzy
```

Upgrade an existing installation:

```bash
pip install --upgrade capzy
```

With other package managers:

```bash
uv pip install capzy
poetry add capzy
```

Check which version is installed:

```bash
python -c "import capzy; print(capzy.__version__)"
```

## Optional extras

| Extra | Installs | Use it for |
|---|---|---|
| `tls` | `httpcloak >= 1.6.8` | Replaying cookies from Akamai, Cloudflare Challenge, F5, PerimeterX or Imperva solves. |
| `dev` | `pytest`, `responses` | Running the SDK's test suite. |

```bash
pip install "capzy[tls]"
```

Some solves return cookies that you send to the protected site yourself. Those
sites also check the TLS fingerprint of your HTTP client, and a default
`requests` or `httpx` handshake is often rejected before the cookies are read.
`httpcloak` is an HTTP client with a real browser TLS fingerprint. See
[examples/akamai_web.py](../examples/akamai_web.py) for a complete replay.

Token-based captchas (reCAPTCHA, Turnstile, GeeTest and similar) do not need
this extra: you submit the token with your normal form or request.

## Browser solvers: Playwright or Selenium

The helpers in `capzy.solvers` (TikTok, Shopee, Shein) drive a browser session
that you already have. The SDK does not install a browser library, so install
the one you use:

```bash
pip install capzy playwright
playwright install chromium
```

or

```bash
pip install capzy selenium
```

See [Browser solvers](./browser-solvers.md) for usage.

## Install from source

Install the latest code from the `main` branch:

```bash
pip install "git+https://github.com/capzy-ai/capzy-pip.git"
```

Install a specific release tag:

```bash
pip install "git+https://github.com/capzy-ai/capzy-pip.git@v0.1.0"
```

## Development install

To work on the SDK itself:

```bash
git clone https://github.com/capzy-ai/capzy-pip.git
cd capzy-pip
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```

The browser-solver tests run on Playwright and Selenium when they are
installed and are skipped otherwise.

## Virtual environments

Installing into a virtual environment keeps the SDK's dependencies separate
from other projects.

macOS and Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install capzy
```

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install capzy
```

## Troubleshooting

**`ModuleNotFoundError: No module named 'capzy'`**
The package was installed into a different interpreter from the one running
your script. Compare `python -c "import sys; print(sys.executable)"` with
`pip --version`, or install with `python -m pip install capzy`.

**`ssl.SSLCertVerificationError`**
Your system's CA certificates are out of date. On macOS, run the
`Install Certificates.command` script that ships with your Python
installation. On Linux, update the `ca-certificates` package. The SDK uses the
standard `requests` TLS stack, so anything that fixes `pip` fixes the SDK too.

**Conflicting `requests` version**
`capzy` needs `requests >= 2.28`. If your project pins an older version, run
`pip install --upgrade requests`.

**`ModuleNotFoundError: No module named 'httpcloak'`**
Install the `tls` extra: `pip install "capzy[tls]"`.

**`ModuleNotFoundError: No module named 'playwright'` (or `selenium`)**
The browser solvers use the library you install. Install Playwright or
Selenium as shown above.

---

Next: [Getting started](./getting-started.md)
