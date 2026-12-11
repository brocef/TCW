# Implement round 2

Answers review round 1 (rejected). Written by the lead session, which made
the fixes itself. One commit on branch `impl-196`: `9885eb51`.

## What changed

1. **The hook test can now fail for the reason it names**
   (`tests/test_tcw_folder_layout.py`). `_set_spec_bindings` takes the
   project's name; each project's `post` list starts with `inherit: true`,
   and its hook script is named after the project
   (`.tcw/hooks/parent.sh`, `.tcw/hooks/child.sh`), not `x.sh` in both. If
   stage bindings ever crossed a parent link, the parent's hook would be
   added to the child's list, and its command, run from the child's root,
   would find no `parent.sh` there and fail the move. The two other callers
   and the `git check-ignore` test use the new names.

   **Correction to round 1:** round 1 said each claim of this file had been
   broken once on purpose and the matching test failed. For the hook test
   that was not true: the break changed the test's own fixture, not TCW's
   behavior, and the test could not fail.

   **Checked by breaking TCW, not the test:** with `_inherited_part` in
   `tcw/config.py` changed to pass `stages` as well as `tags` (so stage
   bindings cross the parent link), `test_a_move_runs_only_the_projects_own_hook`
   fails ("spec post hook `sh .tcw/hooks/parent.sh` ... failed (exit 127)"),
   as does the prompt test. (An earlier version of this round said the two
   `file:` tests failed too; in that run they failed only because their
   calls had not yet been given the new argument. Review round 2 reran the
   mutation: exactly the hook test and the prompt test fail.) `tcw/config.py` was then
   restored from a copy; `git status` shows it unchanged.

2. **What the guide says `tcw validate` checks** (`docs/guide/configuration.md`,
   "Why there"): now "checks your configuration and the stores, not the
   other files in `.tcw/`", instead of "checks only the stores".

3. **The guide's binding example** now reads
   `generate: sh .tcw/hooks/spec-notes.sh`, like the new section's own
   example, so the script needs no execute bit.

## Checks

- Full suite as CI runs it: bare `pytest` from the worktree root with the
  worktree's `.venv/bin` first on the search path for programs, at
  `9885eb51`: `9102 passed, 115 skipped in 996.58s`, exit 0.
- `tests/test_tcw_folder_layout.py`, `test_git_example.py`, `test_examples.py`,
  `test_shipped_text.py` and `test_docs_describe_3_0.py`: 385 passed.

## Documentation entries

No new entry fires: the changes correct a test and two sentences already
covered by round 1's Guide-Topic-Change answer.
