# Plan — Test the suite the way CI runs it, and notice red CI runs, unpublished tags and a shadowing install

Implements `../spec/spec.md`.

## Step 1 — Collecting as CI does

`tests/test_suite_collects.py`. Proved by taking `pythonpath` out of `pyproject.toml` in a scratch copy.

## Step 2 — The check

Tests first, in `tests/test_cut_version.py`, with the two questions answered by the test. Then `release_notices` in `scripts/cut_version.py`, `--check`, and its call at the start of a cut.

## Documentation Sync

- `docs/development/releasing.md`, and the Versioning section of `AGENTS.md`.
- `docs/changelogs/upcoming/`: one entry. No release note: no user of TCW sees this.

## Verification

`--check` run against the real repository and PyPI; the QA plan.
