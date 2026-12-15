# Implement round 1

Implemented by a subagent in the autonomous bug run (2026-12-15) on branch `fix/TCW-198`; the run was paused part-way to keep the machine to two agents, and this round was written by the coordinating session from the implementer's notes and the branch.

## What changed

- `tcw/store/base.py`: one rule, `CAP_STATUS_REQUIRES` (Partial needs Gaps, Blocked needs Blocked by), and `status_requirement_problems`. `tcw validate`'s `_field_findings` now uses it, so its findings read as before.
- `tcw/store/fs.py`: `FsCapabilitiesStore.add` refuses a missing required field before writing anything, by default; `allow_incomplete=True` turns that off.
- `tcw/serve/records.py`: the web create route passes `allow_incomplete=True`, with a comment saying why (its form has no Gaps or Blocked-by input, and it already saves and reports the finding as a warning).
- `tcw/capabilities/cli.py`: `capabilities add` gains `--field K=V` (the helper `set` already uses); `--status` lost its argument-parser default so a status given twice is refused (the store's own default of Missing still applies).
- Tests: `tests/test_capabilities.py` and `tests/test_capabilities_cli_contract.py` (new tests for both refusals and for `--field`); `tests/serve/test_records.py`, `tests/test_findings_type.py`, `tests/test_validate_target.py` pass `allow_incomplete=True` where they deliberately write such records. Plan step 4's Partial web test already existed, so only a Blocked one was added.
- Documentation: `skills/capabilities/SKILL.md`, `skills/setup/references/capabilities.md`, `docs/guide/taxonomy-and-capabilities.md`, the `add-a-capability` capability record (this item's declared change), and the upcoming changelog and release-note entries.

## Tests seen failing first

The new tests were written first and failed for the bug's reasons: the refusal tests with "DID NOT RAISE" (store) and exit 0 (command), the `--field` tests with "unrecognized arguments: --field". The web opt-out was checked by removing it: the web tests then failed.

## Checks

- Targeted tests: 1051 passed; documentation tests: 767 passed; `tcw validate`: 0 errors.
- QA plan run by hand by the implementer: all five scenarios as expected.
- The web page itself was not tried in a browser; the route test covers it.
- Full suite, bare pytest from the worktree root (run by the coordinating session): `9312 passed, 115 skipped in 1419.99s`, no failures.

## Autonomous decisions

- Where the refusal applies / advisor 1 (a separate Opus agent) said: enforce
  it for the command with an exception for the web app, with the check on by
  default in the store and the web route turning it off explicitly / advisor
  2 (Codex) said: agreed, warned that a check off by default is easy for a
  new caller to overlook, and said to justify the web exception by the web
  app's create-then-edit workflow, not by test fixtures, since fixtures can
  write invalid records directly / chosen: on by default in the store; the
  web create route turns it off with `allow_incomplete=True` / why: every
  caller is covered unless it opts out by name, matching the taxonomy store's
  rule at `tcw/store/fs.py:2639`, while the web page keeps its working flow.
- Giving fields at creation with `--field` rather than dedicated options such
  as `--gaps` / decided without consulting; not significant.
- Leaving `tcw capabilities set --status Partial` unchanged / decided without
  consulting; not significant.
- Dropping argparse's default for `add --status` so a `Status` given twice is
  refused / decided without consulting; not significant.
- The wording of the refusal, naming the field and the `--field` option /
  decided without consulting; not significant.

