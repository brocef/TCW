# Plan — Test where a clone goes when a worktree's path lands on a 3.x copy

One agent, on the branch `fix/lookup-messages`, which holds TCW-149, 162, 170, 172, 173, 187 and 257. The numbers after a step are the criteria it covers.

## Steps

1. **The test (1).** `tests/test_manifest_worktree.py`, after TCW-172's change, whose function it then covers.
2. **The whole suite**, as CI runs it, with bare `pytest`.

New tests are also run against the code before the change, where they must fail, except the one of this item, which is checked by breaking the line it covers.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-173-add-a-test-for-read-from-s-use-of-the-any-version-project-test.md`. Nothing a user sees changes, so only the changelog is written.
- No other document: only a test is added.
- No other entry fires: no configuration key, skill or example changes.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
