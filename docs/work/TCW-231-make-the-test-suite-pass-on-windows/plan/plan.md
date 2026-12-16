# Plan — make the test suite pass on Windows

1. **Apply the test hunks** of the three triage patches:
   - scripts: rebuilt from that agent's copy, as `scripts.patch`;
   - stores: `stores.patch`;
   - work and serve: `work.patch`.
   Resolve the files that more than one patch touches, such as
   `move_stops.py`, `test_stale_progress_advice.py`, `test_rewrite.py`,
   `test_tree_move.py` and `test_project_provision.py`, by hand.
2. **Merge the helpers.**
   - One `sh_path`, in `tests/shell_support.py`.
   - `tests/_gitbash.py` keeps Git's `bash`.
   - `tests/removal.py` keeps `remove_tree`.
3. **Drop** what TCW-229 round 2 already made in its tests, and the hunks
   in product code, which belong to TCW-233 and TCW-234.
4. **Run the full suite on Windows twice.** Fix what remains until it
   gives `0 failed`.
5. **List every skip that only Windows takes**, with its reason, in the
   implement round.
6. **Documentation:** S-12's known gap, and a changelog entry. Nothing a
   user reads changes, so there is no release note.
