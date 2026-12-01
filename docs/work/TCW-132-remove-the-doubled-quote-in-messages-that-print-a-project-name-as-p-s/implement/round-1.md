# Implement — round 1

The lifecycle was worked by hand: `tcw/` was being edited, so the `tcw` CLI
did not drive it (CLAUDE.md's exception). This run did not move the ticket or
post comments; the session that started it does that.

## What was done, by plan step

1. The existing tests that pinned the doubled quote now expect the new
   wording: `tests/test_combine.py`, `tests/test_overrides_by_path.py`,
   `tests/test_tree_parent_missing.py`, `tests/test_scope_trees.py` (two
   places), `tests/migrate/test_migrate_overrides.py` (D3 and B9) and
   `tests/migrate/test_migrate_locations.py` (B7, same folder). Where a test
   matches part of the message, it now also asserts `''s` is absent from it,
   following the implementation rule to assert the replaced message is gone.
2. New tests: `not_its_project` (#1) in `tests/test_scope_trees.py`; the two
   B7 cases (#6 a store inside a related project's store, #7 a store holding
   one) in `tests/migrate/test_migrate_locations.py`, sharing a small
   fixture helper `_b7_beside_ws`; and the guard,
   `tests/test_possessive_wording.py`, with a second test that checks the
   scan really reads each folder it names.
   Red, each for the right reason: 14 failed, 253 passed. The failures
   showed the old text (`project 'b''s; give one of them`, `inside 'ws''s
   work store <path>`, `'ws''s work store <path> is inside the work store`,
   and so on), and the guard listed exactly the eight code lines and the
   three guide lines the plan named, nothing else.
3. The eight messages reworded in `tcw/scope.py`, `tcw/output.py`,
   `tcw/migrate/overrides.py` (2), `tcw/migrate/stores.py` (3) and
   `tcw/store/base.py`, strings only. After it: 1 failed (the guard, listing
   only the three guide lines), 266 passed. `grep -rnE "''s\b|!r\}'s" tcw/
   --include=*.py` prints nothing.
4. The three guide lines changed; `grep -rn "''s" docs/guide` prints nothing.
5. Hand check of the guard: appending `X = f"'{1}''s"` to `tcw/labels.py`
   made the guard fail naming `tcw/labels.py:168`; appending `Y =
   f"{1!r}'s"` instead also failed naming that line. Both removed; the file
   is unchanged.

Documentation sync (`tcw work docs`): the changelog and release-notes
entries are written; the three guides are done in step 4. `README.md`,
`docs/guide/jira.md`, the skills, the configure references and
`docs/use-cases.md` do not fire, as the plan said.

## Test results (run in this session)

- `.venv/bin/pytest tests/test_combine.py tests/test_overrides_by_path.py
  tests/test_tree_parent_missing.py tests/test_scope_trees.py
  tests/test_possessive_wording.py tests/migrate/`: 624 passed in 233.25s.
- `.venv/bin/tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- The whole suite was not run here; the session that merges this branch
  runs it on the combined result.

## What the plan or spec got wrong

- Step 2's check for #7 assumed the work store's line is the first B7 line
  for `../docs`. It is the third: `ws`'s taxonomy and capabilities stores
  are inside `../docs` too and are reported first (the spec's Risks says so).
  The test looks for the work store's line among all of them.
- Step 3 for `tcw/output.py`: the new string is too long for one line, so
  the return value is split across two f-strings inside parentheses.
- The branch started behind `main` and did not contain the spec or plan; it
  was fast-forwarded to `main` before work began.

## Records changed

None. `capabilities.yaml` declares nothing, and the capability records
paraphrase these warnings rather than quoting them.

## Rejections answered

None (first round).

## Autonomous decisions

- The rewording rule (`the <thing> of project '<P>'`, the project named alone where nothing follows the possessive, and `itself` kept in the declarations warning so it still means "without what it inherits"): Codex agreed, the second advisor agreed, chosen.
- Substring assertions on the reworded messages also assert `''s` is absent, so a test cannot pass while part of the old text remains: chosen by this run, following `docs/lifecycle/implementation.md`.
- The guard gained a second test checking that the scan actually reads `tcw/`, `docs/guide/`, `docs/capabilities/` and `skills/`, so an empty scan cannot pass it silently: chosen by this run.
- The table row in `docs/guide/linking-and-validation.md` was not re-padded; it is the row's own cell that shrank, and no formatter check covers the guides: chosen by this run, as the plan allowed.
