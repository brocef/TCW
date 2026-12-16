---
verdict: accepted
judges: 4
---

# Review round 4

A check of implement round 4 (`8a4f2ad3`) by the Mac session. Review round 3's last section set the rule: if round 4 answered its three findings, it would be accepted after checking those findings and running the suite, with no fresh full review. It did:

1. **The override line**, `tcw/cli.py:326`, prints `path_text(override.locator)`. `test_manifest_cli` ac14 and `test_project_overrides` expect `/`.
2. **`tcw/provision.py`**: `:121` prints `{path_text(asker)}/.tcw/…`, and `:156` and `:170` print `'{path_text(owner)}'`. The negative assertions in `test_project_provision` ac27 and ac32 now build the `/` spelling, so they can fail.
3. **Simulated-Windows tests**: `tests/test_path_text.py` has seven new tests that set `sys.platform` to `win32`, with inputs holding `\`. They run on every system, macOS and Linux CI included. Checked on macOS: with `path_text` removed from `StateFileProblem` (`tcw/errors.py:44`), `test_a_state_file_problem_names_its_file_with_slashes` fails, and it passes again once restored. The Windows session reports the same for all seven.

The lows are folded in, as `implement/round-4.md` lists. Those are `Unreadable`'s key, the text kept as written, the non-path wrappers removed, the docstrings, the imports, and the release note and changelog.

On macOS at `8a4f2ad3`:
- `test_path_text`, `test_project_provision`, `test_manifest_cli` and `test_project_overrides`: 156 passed, 3 skipped;
- the full suite, run bare: 10005 passed, 135 skipped, exit 0.

The Windows session reports the full Windows suite at 9944 passed, 0 failed.
