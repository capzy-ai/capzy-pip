# Publishing a release

Internal checklist for maintainers.

Releases are uploaded to PyPI by the GitHub Actions workflow
[`.github/workflows/publish.yml`](../.github/workflows/publish.yml). It runs
when a GitHub Release is published (and can also be started by hand from the
Actions tab). The workflow builds the sdist and wheel with `python -m build`,
validates them with `twine check`, and uploads them using PyPI Trusted
Publishing (OIDC), so no API token is stored in the repository.

The workflow does not run the test suite. Run it locally before tagging.

Trusted Publishing is configured on PyPI at
https://pypi.org/manage/account/publishing/ for project `capzy`, owner
`capzy-ai`, repository `capzy-pip`, workflow `publish.yml`.

## Where the version lives

The version is defined in one place, `capzy/_version.py`:

```python
__version__ = "0.1.0"
```

`pyproject.toml` declares the version as dynamic and hatchling reads it from
that file (`[tool.hatch.version] path = "capzy/_version.py"`). Do not add a
`version =` line to `pyproject.toml`.

## Release steps

1. **Update the version** in `capzy/_version.py`, following
   [Semantic Versioning](https://semver.org/).

2. **Update the changelog.** Add a section to [CHANGELOG.md](../CHANGELOG.md)
   under a new `## [X.Y.Z] - YYYY-MM-DD` heading.

3. **Run the tests.**

   ```bash
   pip install -e ".[dev]"
   pytest
   ```

   The browser-solver tests are skipped when Playwright or Selenium is not
   installed. To run them as well:

   ```bash
   pip install playwright selenium
   playwright install chromium
   pytest
   ```

4. **Build and check the distributions locally.**

   ```bash
   rm -rf dist/
   python -m pip install --upgrade build twine
   python -m build
   python -m twine check dist/*
   ```

   Confirm that the file names in `dist/` carry the new version, for example
   `capzy-X.Y.Z-py3-none-any.whl` and `capzy-X.Y.Z.tar.gz`.

5. **Commit and push to `main`.**

   ```bash
   git add capzy/_version.py CHANGELOG.md
   git commit -m "Release vX.Y.Z"
   git push origin main
   ```

6. **Tag the release commit.**

   ```bash
   git tag -a vX.Y.Z -m "vX.Y.Z"
   git push origin vX.Y.Z
   ```

7. **Publish the GitHub Release.** At
   https://github.com/capzy-ai/capzy-pip/releases/new, choose the tag, set the
   title to `vX.Y.Z`, paste the changelog section as the description and
   select **Publish release**. With the GitHub CLI:

   ```bash
   gh release create vX.Y.Z --title "vX.Y.Z" --notes "<changelog section>"
   ```

8. **Watch the workflow.** The **Publish to PyPI** run appears at
   https://github.com/capzy-ai/capzy-pip/actions and usually finishes within a
   few minutes.

9. **Verify the published package** in a clean virtual environment:

   ```bash
   python -m venv /tmp/capzy-check
   /tmp/capzy-check/bin/pip install --upgrade capzy
   /tmp/capzy-check/bin/python -c "import capzy; print(capzy.__version__)"
   ```

   On Windows, use `\tmp\capzy-check\Scripts\` in place of
   `/tmp/capzy-check/bin/`. Also check the project page at
   https://pypi.org/project/capzy/.

## If something goes wrong

* **The workflow failed before uploading.** Fix the cause and re-run the
  failed job from the Actions tab. Trusted Publishing issues a fresh token for
  every run.
* **A bad release was uploaded.** PyPI never accepts the same version twice.
  Yank the release at https://pypi.org/manage/project/capzy/releases/ (it stays
  installable for anyone who pinned it, but `pip install capzy` skips it),
  then release a new patch version with the fix.
* **The workflow was started by hand.** A manual run builds whatever version
  is on the selected branch. If that version is already on PyPI, the upload
  is rejected.

## Optional: require approval before upload

1. In the GitHub repository, open **Settings**, **Environments**, create an
   environment named `pypi` and add required reviewers.
2. In `.github/workflows/publish.yml`, uncomment the `environment: pypi` line
   of the `publish` job.
3. In the Trusted Publisher settings on PyPI, set **Environment name** to
   `pypi`.

Each release then waits for a reviewer's approval in the Actions UI before it
is uploaded.
