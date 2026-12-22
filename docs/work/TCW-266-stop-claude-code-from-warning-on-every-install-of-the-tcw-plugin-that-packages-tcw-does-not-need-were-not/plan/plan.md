# Plan — No warning about packages TCW does not need

1. `package.json`: move the six entries. `pnpm install --lockfile-only` writes `pnpm-lock.yaml`. `tests/test_plugin_manifests.py`: `test_no_package_is_needed_to_run_tcw`. Proof: the test, and a comparison of the two lockfiles.

## Documentation Sync

2. `README.md`: the paragraph on installing in Pi.
3. Release note and changelog entries.

## Verification

- In a clean copy: `pnpm install --frozen-lockfile`, then `check:build`, `prettify:check`, `lint` and `test`.
- Install before and after in a separate Claude Code configuration folder, and compare what it prints.
