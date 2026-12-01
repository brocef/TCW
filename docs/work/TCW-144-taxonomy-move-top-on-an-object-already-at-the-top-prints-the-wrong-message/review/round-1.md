---
verdict: accepted
judges: 1
---

# Review — round 1

Reviewed by a read-only reviewer agent that did not write the code, against
the spec, plan, `capabilities.yaml` and commit 9fb2ce7a. The author of this
round (the session running the autonomous run) did not write the code either.

## Checks run for this verdict

- Bare `pytest` from the repository root, as CI runs it, on the merge of
  all four items (f261ff9e): `8518 passed, 115 skipped in 1122.55s (0:18:42)`.
  The review fixes after it changed only `tests/test_interrupt.py`,
  `tests/serve/test_process.py` and `tests/test_possessive_wording.py`;
  those three files rerun on 7495db16: `23 passed`.
- `tcw validate` on 7495db16: 0 errors, 0 warnings, 0 unresolved.
- `documentation-sync`: run once over the combined change of TCW-132, 139,
  142 and 144 after the review fixes. Fired and answered: each item's
  upcoming changelog and release-notes files, the guides (`cli.md`,
  `web-viewer.md`, `multi-repo.md`, `taxonomy-and-capabilities.md`,
  `linking-and-validation.md`), the work skill's exit-code table and
  `docs/use-cases.md` S-8 (TCW-139). The TCW-132 and TCW-139 changelog
  entries were updated to name their review fixes. README, the Jira guide
  and the configuration references do not fire.

## Acceptance criteria

1. Met: taxonomy `--top` — test `[argv0]`; by hand, `demo.taxonomy/invoice is already at the top of the store; nothing was changed`, exit 3, nothing written.
2. Met: taxonomy `--into` its current folder — `[argv2]`, `[argv3]`; by hand also `--into invoice/` and a `tcw://` identifier.
3. Met: capabilities and work — `[argv4]`, `[argv5]`, `tests/work/test_move.py::test_a_move_to_where_the_item_already_is_says_so`; by hand on each axis. A Jira-backed item was not run; the check runs before any backend call (read).
4. Met: `--json` — `[argv1]` and by hand.
5. Met: an override already at the top — `test_an_override_already_at_the_top_says_it_is_already_there`, which fails on the old code.
6. Met: rename keeps "already has that name" — `test_rename_to_the_same_name_is_refused`, and by hand.
7. Met: real moves unchanged — the other 73 tests in the two files pass on old and new code.

With the pre-change `tcw/move.py` put back, exactly the 9 new cases fail
(reviewer's run).

## Records

The three changed capability descriptions (`taxonomy/rename-or-move-a-term`,
`capabilities/rename-or-move-a-capability`, `work/move-a-work-item`) each
gain one sentence that matches the code.

## Findings, and what was done

1. Not part of this change, filed as TCW-180: a move `--into` a folder
   spelled in different letter case. `--into Invoice` when the object is
   under `invoice` prints `docs/taxonomy/Invoice/refund already exists`,
   as before this change; identifiers are case-sensitive, so it is not a
   move to where the object already is. Worse, `tcw capabilities move cli
   --into Auth` (folder `auth`) succeeds, reporting `Auth/cli` while the
   folder lands in `auth/cli` on macOS.

No other findings.
