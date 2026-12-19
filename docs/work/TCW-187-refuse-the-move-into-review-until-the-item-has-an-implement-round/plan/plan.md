# Plan — Refuse the move into review until the item has an implement round

One agent, on the branch `fix/lookup-messages`, which holds TCW-149, 162, 170, 172, 173, 187 and 257. The numbers after a step are the criteria it covers.

## Steps

1. **The script (1 to 4).** `.tcw/hooks/require_artifact.py`, `tests/test_require_artifact.py`.
2. **The binding (5).** `.tcw/tcw-config.yaml`, `tests/test_repo_lifecycle.py`.
3. **The whole suite**, as CI runs it, with bare `pytest`.

New tests are also run against the code before the change, where they must fail.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-187-refuse-the-move-into-review-until-the-item-has-an-implement-round.md`. Nothing a user sees changes, so only the changelog is written.
- `CLAUDE.md`, the table of stages, whose row for `review` says what this repository adds.
- No other entry fires: no configuration key, skill or example changes.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
