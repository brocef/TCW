# Implement — round 1

The lifecycle was worked by hand: `tcw/` was being edited, so the `tcw` CLI
did not drive it (CLAUDE.md's exception). This was an autonomous run; no
ticket was moved and nothing was written to Jira from it. The code was run
from a virtual environment in a git worktree (`.venv/bin/tcw`,
`.venv/bin/pytest`), so the tests exercised this branch's source.

## What was done, by plan step

1. Tests first. `tests/test_tree_move.py` gained the `tree` helper,
   `test_into_a_folder_spelled_in_other_letter_case_is_refused` (the plan's
   6 cases), `test_into_a_file_spelled_in_other_letter_case_is_refused_without_a_retry`
   (added for the advisors' file-wording refinement, below) and
   `test_into_a_folder_spelled_as_on_disk_still_moves`.
   `tests/work/test_move.py` gained its `tree` helper and
   `test_into_a_folder_spelled_in_other_letter_case_is_refused` (3 cases:
   the epic's folder in upper case, `archive`, `archive/sub`).
   `tests/work/jira/test_jira_move.py` gained
   `test_into_a_folder_spelled_in_other_letter_case_sets_no_ticket`. None
   probes the disk or skips. Before the code change, exactly these 11 failed
   (the plan's 10 plus the file case); `..._still_moves` passed. Why each
   failed, read from the output:
   - `--into auth`, `INVOICE`, `demo.taxonomy/Invoice`, `INVOICE/stuff`, the
     three work cases and the Jira case: the command exited 0 and moved.
   - `cli/x --into CLI`: exited 3, but naming `docs/capabilities/CLI/x
     already exists` (the plan expected exit 0 here; on macOS `CLI/x` is
     `cli/x` itself, so check c stopped it with the misleading path). Still
     the defect: the path named is the typed spelling, not the disk's.
   - `invoice/refund --into Invoice`: exited 3 naming
     `docs/taxonomy/Invoice/refund`, as the spec predicted.
   - The file case: exited 1, from `mkdir` failing on the file.
2. `tcw/move.py`, `_moved_to` only: `exact_child(folder, part)` is asked
   first and on its own; a string answer raises `Refused` (exit 3). When the
   entry is a folder the message is the spec's (`'<part>' in <into> is
   spelled <X> here (<path>); letter case counts in an id-path, so give it as
   <X>`); when it is a file, `'<part>' in <into> differs only in letter case
   from the file <X> here (<path>); a folder cannot be made beside an entry
   whose name differs from it only in letter case`. Then
   `exists = found is True and (folder / part).is_dir()`. Placed after the
   fixed-folder and reserved-name checks and before the tracker-key check.
   Docstring extended. `_check_free` unchanged.
   Mutation check: with the old line restored and the refusal disabled, the
   same 11 went red again; restored.
3. Records: one sentence added to
   `docs/capabilities/work/move-a-work-item/description.md`, as the plan
   gives it.
4. Documentation sync: `tcw work docs` checked entry by entry; the plan's
   table holds. Written:
   `docs/changelogs/upcoming/TCW-180-a-move-into-a-folder-spelled-in-different-letter-case-reports-one-identifier-and-writes-to-another.md`
   (`## Fixed`),
   `docs/release-notes/upcoming/TCW-180-a-move-into-a-folder-spelled-in-different-letter-case-reports-one-identifier-and-writes-to-another.md`
   (`## Fixes`), the `tcw work move` bullet in `docs/guide/work.md`, and the
   "Renaming and moving an item" paragraph in
   `skills/work/references/commands.md`. README, `docs/guide/jira.md`, the
   configure references and `docs/use-cases.md` do not fire.
5. Spec: a section "Settled by the advisors at implement" records the
   advisors' answers and the three refinements; Decision 5 points to it.

## Test results (run in this session)

- `pytest tests/test_tree_move.py tests/work/test_move.py
  tests/work/jira/test_jira_move.py` before the code change: 11 failed (the
  new cases, for the reasons above), the rest passed. After: 121 passed.
- Every test file that runs a move (`tests/migrate/test_migrate_f_single.py`,
  `tests/test_cli_contract.py`, `tests/test_docs_describe_3_0.py`,
  `tests/test_ownership_sweep.py`, `tests/test_owning_project.py`,
  `tests/test_taxonomy.py`, `tests/test_tree_move.py`,
  `tests/work/jira/test_jira_move.py`, `tests/work/test_move.py`), with
  `tests/test_object_folders.py`, `tests/test_object_folder_sweep.py` and
  `tests/test_plugin_manifests.py`: 590 passed. (`tests/move_stops.py` and
  `tests/work/memory_backend.py` are helpers, run through those files.)
- `tcw validate` from the worktree root: 0 errors, 0 warnings, 0 unresolved.
- The whole suite was **not** run here, by instruction: the main session
  runs it on the merged result. The plan's Step 2 "Done when" asks for it,
  and the Verification asks that the CI run on `ubuntu-latest` show the new
  tests passed there, not skipped.
- The spec's reproduction, rerun on macOS in a scratch project (`demo`;
  capabilities `Auth`, `Cli`, `Web`; terms `invoice`, `invoice/refund`,
  `ledger`; two items, one moved `--into Archive` first):

  ```
  $ tcw capabilities move Cli --into auth
  tcw capabilities move: 'auth' in auth is spelled Auth here (docs/capabilities/Auth); letter case counts in an id-path, so give it as Auth
  exit=3
  $ tcw taxonomy move ledger --into INVOICE
  tcw taxonomy move: 'INVOICE' in INVOICE is spelled invoice here (docs/taxonomy/invoice); letter case counts in an id-path, so give it as invoice
  exit=3
  $ tcw taxonomy move invoice/refund --into Invoice
  tcw taxonomy move: 'Invoice' in Invoice is spelled invoice here (docs/taxonomy/invoice); letter case counts in an id-path, so give it as invoice
  exit=3
  $ tcw work move 2026-12-01-beta-thing --into archive
  tcw work move: 'archive' in archive is spelled Archive here (docs/work/Archive); letter case counts in an id-path, so give it as Archive
  exit=3
  $ tcw capabilities move Cli --into Auth
  demo.capabilities/Cli -> demo.capabilities/Auth/Cli
  exit=0
  ```

  The list of files and folders was the same before and after the four
  refused commands (the scratch project was not a git repository, so the
  check was by listing, not `git status`; the tests compare bytes too).

## What the plan or spec got wrong

- Plan Step 1's "Done when" says `cli/x --into CLI` fails before the change
  because the command exits 0. On macOS it exits 3 with `docs/capabilities/CLI/x
  already exists` (check c sees the object itself through the case-ignoring
  lookup). It still fails the new test, for the defect's reason (a path in
  the typed spelling), so nothing else changed.
- Plan count: 11 new failing tests, not 10, because of the file case added
  for the advisors' refinement.

## Records changed

- Changed description: `tcw.capabilities/work/move-a-work-item`. No status
  or other field changed; no taxonomy term changed.

## Rejections answered

None (first round).

## Autonomous decisions

- Q1, refuse or resolve to the spelling on disk? Codex said (a), refuse; the
  second advisor said (a). Chosen: refuse, as the spec's Decision 1.
- Q2, exit 3 or exit 2? Both advisors said (a), exit 3. Chosen: exit 3, as
  Decision 2.
- Q3, where the check goes in the walk? Both advisors said (a), after the
  reserved-name and fixed-folder checks; the second advisor showed that the
  other order would answer `--into <item>/Spec` with "give it as spec" and
  then refuse that retry as a reserved name. Chosen: (a), as Decision 4.
- Refinement, file versus folder: when the entry matching in other case is a
  file, the message does not say "give it as <X>", since that retry would
  fail at `mkdir`; it says a file of that name is there. Implemented and
  pinned by its own test; recorded in the spec.
- Refinement, detection independent of `is_dir()`: `exact_child` is asked
  before and apart from `is_dir()`, so a disk that respects case refuses as
  well. The plan's code already had this shape; recorded in the spec as a
  requirement. It cannot be shown red on macOS (where `is_dir()` finds the
  folder either way); the CI run on `ubuntu-latest` is where it is exercised.
- Refinement, `--parent` comparison: recorded in the spec that `--parent`
  case variants exit 4, so "matches `--parent`" holds for refusing, not for
  the exit code.
- My own: the exact words for the file case, `'<part>' in <into> differs
  only in letter case from the file <X> here (<path>); a folder cannot be
  made beside an entry whose name differs from it only in letter case`.
  Chosen to keep the walk's `'<part>' in <into>` shape and to give a reason
  that holds on both kinds of disk.
- My own: brought this branch up to `main` (a fast-forward from `be403916`
  to `ec265460`) before starting, because the worktree was made from a
  commit older than the one that added this item's spec and plan.
