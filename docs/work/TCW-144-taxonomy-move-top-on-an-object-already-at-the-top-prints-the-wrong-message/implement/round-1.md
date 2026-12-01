# Implement — round 1

The lifecycle was worked by hand: `tcw/` was being edited, so the `tcw` CLI
did not drive it (CLAUDE.md's exception). This was an autonomous run; no
ticket was moved and nothing was written to Jira from it. The code was run
from a virtual environment in a git worktree (`.venv/bin/tcw`,
`.venv/bin/pytest`), so the tests exercised this branch's source.

## What was done, by plan step

1. Tests first. `tests/test_tree_move.py` gained
   `test_a_move_to_where_the_object_already_is_says_so` (6 cases: taxonomy
   `--top`, `--top --json`, `--into` by id-path and by full identifier,
   capabilities `--top` and `--into`) and
   `test_an_override_already_at_the_top_says_it_is_already_there`.
   `tests/work/test_move.py` gained
   `test_a_move_to_where_the_item_already_is_says_so` (2 cases: `--top` and
   `--into`). Before the code change, exactly these 9 failed, every one
   because standard error still said `already has that name`; the other 73
   tests in the two files passed.
2. `tcw/move.py`, `_moved_to` only: `--top` on an object already at the top
   raises `Refused` (exit 3) with `<full id> is already at the top of the
   store; nothing was changed`; `--into` the folder it is already in raises
   `Refused` with `<full id> is already in <id-path>; nothing was changed`,
   after the walk down the destination. Docstring extended. `_check_free` is
   unchanged, so `rename` to the same name still says `already has that name`.
3. Records: one sentence added to the first paragraph of each of
   `docs/capabilities/taxonomy/rename-or-move-a-term/description.md`,
   `docs/capabilities/capabilities/rename-or-move-a-capability/description.md`
   and `docs/capabilities/work/move-a-work-item/description.md`.
4. Documentation sync: `tcw work docs` checked entry by entry, and the plan's
   table holds. Written:
   `docs/changelogs/upcoming/TCW-144-taxonomy-move-top-on-an-object-already-at-the-top-prints-the-wrong-message.md`
   (`## Fixed`) and
   `docs/release-notes/upcoming/TCW-144-taxonomy-move-top-on-an-object-already-at-the-top-prints-the-wrong-message.md`
   (`## Fixes`). README, the guides, the skills, the configure references
   and `docs/use-cases.md` do not fire; a search of `README.md`,
   `docs/guide/` and `skills/` for `already has that name` and
   `nothing was changed` finds nothing.

## Test results (run in this session)

- `pytest tests/test_tree_move.py tests/work/test_move.py` before the code
  change: 9 failed, 73 passed (the 9 new cases, all on the old wording).
- The same two files after the change: 82 passed.
- Every test file that runs a move or names `move_object` / `_moved_to`
  (`tests/migrate/test_migrate_f_single.py`, `tests/move_stops.py`,
  `tests/test_cli_contract.py`, `tests/test_docs_describe_3_0.py`,
  `tests/test_ownership_sweep.py`, `tests/test_owning_project.py`,
  `tests/test_taxonomy.py`, `tests/test_tree_move.py`,
  `tests/work/jira/test_jira_move.py`, `tests/work/memory_backend.py`,
  `tests/work/test_move.py`): 451 passed. The only other test asserting the
  old words is `test_rename_to_the_same_name_is_refused`, which passes.
- `tcw validate` from the worktree root: 0 errors, 0 warnings, 0 unresolved.
- The whole suite was **not** run here, by instruction: the main session runs
  it on the merged result. The plan's Step 2 "Done when" asks for it.
- The spec's reproduction, rerun in a scratch project (`demo`, a term
  `widget` with `widget/part`, capabilities `toplevel` and `auth/login`, one
  work item), committed before the commands:

  ```
  $ tcw taxonomy move widget --top
  tcw taxonomy move: demo.taxonomy/widget is already at the top of the store; nothing was changed
  exit=3
  $ tcw taxonomy move widget/part --into widget
  tcw taxonomy move: demo.taxonomy/widget/part is already in widget; nothing was changed
  exit=3
  $ tcw taxonomy move widget/part --into demo.taxonomy/widget
  tcw taxonomy move: demo.taxonomy/widget/part is already in widget; nothing was changed
  exit=3
  $ tcw taxonomy move widget --top --json
  tcw taxonomy move: demo.taxonomy/widget is already at the top of the store; nothing was changed
  exit=3
  $ tcw capabilities move toplevel --top
  tcw capabilities move: demo.capabilities/toplevel is already at the top of the store; nothing was changed
  exit=3
  $ tcw capabilities move auth/login --into auth
  tcw capabilities move: demo.capabilities/auth/login is already in auth; nothing was changed
  exit=3
  $ tcw work move 2026-12-01-thing --top
  tcw work move: demo.work/2026-12-01-thing is already at the top of the store; nothing was changed
  exit=3
  $ tcw taxonomy rename widget widget
  tcw taxonomy rename: demo.taxonomy/widget already has that name
  exit=3
  $ tcw taxonomy move widget/part --top
  demo.taxonomy/widget/part -> demo.taxonomy/part
  exit=0
  ```

  `git status` afterwards showed only the last command's move (the control
  that a real move still works); every refused command wrote nothing. The
  override case of the reproduction (a `core`/`app` pair) was covered by
  `test_an_override_already_at_the_top_says_it_is_already_there` rather than
  rerun by hand.

## What the plan or spec got wrong

- Nothing in the code steps. The plan's Step 2 placement was checked against
  an advisor's correction (below) and already met it.
- Minor: the spec's reproduction says the scratch project holds `widget/part`
  without saying how it is made. `tcw taxonomy add widget/part` makes a
  top-level `widget-part`; the nested term needs
  `tcw taxonomy add part --parent widget`.

## Records changed

- Changed descriptions: `tcw.capabilities/taxonomy/rename-or-move-a-term`,
  `tcw.capabilities/capabilities/rename-or-move-a-capability`,
  `tcw.capabilities/work/move-a-work-item`. No status or other field changed;
  no taxonomy term changed.

## Rejections answered

None (first round).

## Autonomous decisions

- Should a move to where the object already is keep being refused with exit 3, or succeed quietly with exit 0? Codex said (a), keep exit 3; the second advisor said (a) and corrected where the check goes (on the move path only, before `_check_free`, never inside it, because `rename` shares `_check_free` and its words are pinned by `tests/work/test_move.py`). Chosen: exit 3 with the new messages, because both advisors agreed and it matches TCW-114 Design 5.4 (c); the check went in `_moved_to`, which I confirmed `move_object` calls only when `new_name is None` and before `_check_free`, so the plan's placement already satisfied the correction and was kept. Recorded in the spec ("Settled by the advisors at implement") and the plan (Step 2).
- My own: brought this branch up to `main` (a fast-forward from `be403916` to `55eda262`) before starting, because the worktree was made from a commit older than the one that added this item's spec and plan.
