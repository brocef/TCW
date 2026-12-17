---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed.** Implement round 1 was reviewed by two separate read-only
adversarial reviews, together with TCW-215 and TCW-214 on the same branch;
both found no defect in this item's part (`review/handoff-20261216T231513Z.md`).
This round's checks were run by the author of the branch's later fixes,
none of which touch this item's files.

**Checks run just now:**

- Full suite as CI runs it: bare `pytest` (no `-n`) from the worktree root, with the worktree's `.venv/bin` first on `PATH`, at `256302fdc` (which includes the merge of `origin/main`, `c226d8c62`): **`10054 passed, 199 skipped in 1360.87s (0:22:40)`**, exit 0.
- `pytest -q tests/test_repo_lifecycle.py tests/test_check_versions.py`:
  `66 passed`.
- `documentation-sync`: the change is to tests only; Any-Code-Change does
  not strictly fire for it, and `docs/changelogs/upcoming/TCW-96-….md`
  records it under Internal anyway. No other entry fires.

## Acceptance criteria

1. **Met.** `test_each_spec_outline_is_bound_once_to_the_spec_prompt` in
   `tests/test_repo_lifecycle.py` passes on the configuration as it is.
2. **Met.** Each of the three edits to `.tcw/tcw-config.yaml` was made,
   run against the test, and reverted, and each turned it red (recorded in
   implement round 1). Read again now: the test compares the full list of
   places each outline is bound, stage, role and condition, so a move, a
   missing `when` or a second binding each change that list.
3. **Met.** Both commands were run again at implement and their counts
   recorded (implement round 1: 112 passed; 622 passed, 1 skipped). The
   failure the TCW-76 review reported did not reproduce.
4. **Met.** Recorded in implement round 1: `tests/test_check_versions.py`
   passed with one busy process per core (18) and with four. The criterion was
   amended at implement from "four", as that round says.
5. **Met.** The full-suite line above.

## Optional finding, not taken

A reviewer suggested comparing bindings by resolved path in `_bound_where`,
so that a binding spelled `./.tcw/prompts/lifecycle/templates/spec.md` could
not get past the test. Not taken in this change: the configuration is this
repository's own file, no binding is spelled that way, and the test's
purpose (catching a moved, unconditioned or doubled binding of the real
path) is met. It is a one-line change if wanted later.

## Records

`capabilities.yaml` lists nothing; no user-facing behavior changes.
