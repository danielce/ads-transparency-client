# Contributing

Thanks for your interest in improving `ads-transparency-client`. This document covers the development workflow.

## Prerequisites

- Python ≥ 3.12
- [`uv`](https://docs.astral.sh/uv/) (any recent version)
- `git`

## Setup

```bash
git clone https://github.com/danielce/ads-transparency-client
cd ads-transparency-client
uv sync --all-extras --all-groups
uv run pre-commit install
```

`uv` will create a `.venv` with the right Python version automatically.

## Day-to-day commands

```bash
uv run ruff check          # lint
uv run ruff format         # auto-format
uv run mypy                # strict type check
uv run pytest              # full test suite with coverage
uv run pytest tests/unit   # only unit tests
```

Before pushing, run all checks at once:

```bash
uv run pre-commit run --all-files
```

## Architecture

The package is split into layers — read [`docs/api-reference.md`](docs/api-reference.md) and the source in `src/ads_transparency_client/`:

- `models.py` — `msgspec.Struct` data models (immutable, typed).
- `regions.py` — region registry (ISO 3166-1 alpha-2 codes).
- `payload.py` — opaque request/response structs that hide Google's numeric field keys.
- `parsers.py` — pure functions for HTML/video-link extraction.
- `transport.py` — `httpx` wrappers (sync + async) with retry, timeout, lazy cookie init.
- `_base.py` — domain logic shared between sync and async clients.
- `client.py` / `async_client.py` — public client classes.

When adding a new API method, put the logic in `_base.py` and expose it on both client classes. Add tests under `tests/integration/`.

## Tests

We use `pytest` with `pytest-asyncio` (auto mode) and `pytest-cov`. Real HTTP is never used in tests — all integration tests use `httpx.MockTransport` with recorded fixtures in `tests/fixtures/`.

To re-record a fixture (rarely needed):

```bash
# Document the date and Google endpoint version in the fixture header.
uv run python scripts/record_fixture.py <endpoint>
```

Coverage threshold is 85%. Run `uv run pytest --cov-report=html` and open `htmlcov/index.html` to find gaps.

## Commit messages

This project follows [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add region-aware pagination
fix: handle empty search suggestions
docs: clarify proxy configuration
test: cover 429 retry path
refactor: extract cookie initialization
chore: bump ruff to 0.7
```

## Releases

Releases are automated via GitHub Actions and [Trusted Publishing](https://docs.pypi.org/trusted-publishers/) (no API tokens).

1. Open a PR with `CHANGELOG.md` updated under `[Unreleased]`.
2. After merge, tag the commit: `git tag v0.X.Y && git push origin v0.X.Y`.
3. The release workflow builds `sdist` + `wheel`, verifies metadata with `twine check`, and publishes to PyPI via OIDC.

Version is derived from git tags by `hatch-vcs`. There is no manual version field in `pyproject.toml`.

## Reporting issues

- Bugs and feature requests: [GitHub Issues](https://github.com/danielce/ads-transparency-client/issues)
- Security vulnerabilities: see [`SECURITY.md`](SECURITY.md)
