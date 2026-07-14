# Maintenance

This page lists tasks the maintainer needs to repeat on a regular cadence
to keep the library healthy. All of them are tracked here rather than in
CI so that "what does fresh mean?" has a single answer.

## Chrome user-agent freshness

`src/ads_transparency_client/constants.py` ships a hardcoded Chrome UA string
that mimics a stable browser. Google's bot detection gets stricter over time;
a UA that is too old triggers HTTP 401/403 (see `AuthenticationError`).

To update:

1. Check the current stable Chrome version at
   <https://versioninfo.app/chrome/stable>.
2. Bump `_CHROME_MAJOR` in `constants.py`. Both `DEFAULT_USER_AGENT` and
   the `sec-ch-ua` header brand-version update automatically.
3. Run `uv run pytest` — the change is data-only, tests should remain green.
4. Note the bump in `CHANGELOG.md`.

**Cadence:** quarterly, or whenever a user reports `AuthenticationError` on
a fresh IP.

## Region registry

The numeric IDs in `src/ads_transparency_client/regions.py` are Google's
internal region identifiers, not ISO numeric codes. They occasionally change
when Google reorganises the targeting taxonomy.

To refresh:

1. Open <https://adstransparency.google.com> in a browser with DevTools.
2. Switch regions and capture the request bodies for `SearchCreatives`.
3. Diff the captured `"8"` region-IDs against `_REGIONS` in `regions.py`.
4. Add/remove entries; update `len(_REGIONS) >= 230` test threshold if needed.

**Cadence:** yearly, or when a user reports `RegionNotSupportedError` for a
valid ISO code.

## Dependencies

`uv lock --upgrade` bumps everything in the lockfile. Run after every minor
release of `httpx`, `msgspec`, or `httpx-retries` — those are the load-bearing
deps. Other upgrades can wait for monthly sweeps.

```bash
uv lock --upgrade
uv sync --all-extras --all-groups
uv run pytest
uv run ruff check && uv run mypy
```

If a major version bump lands, write a migration note in `CHANGELOG.md` even
when the public API of this library is unchanged — downstream users who pin
the upstream deps need to know.

## Test fixtures

If Google's API payload shape changes, the integration tests in
`tests/integration/` will start failing with `ParseError`. Each fixture is a
captured JSON snapshot — re-capture from a real session and update both the
test fixture and the corresponding parser in `_base.py`.
