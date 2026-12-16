---
verdict: rejected
judges: 2
---

# Review round 2

**Who reviewed.** A separate read-only reviewer agent (`tcw:reviewer`),
which wrote none of the code, judged `f35d91df` against `1d6d9be8`. It
ran the full suite in an archive copy, with `PYTHONPATH` set so that
subprocesses import the copy: `241 failed, 9673 passed, 178 skipped`.

- Four of those failures come from the archive dropping the executable
  bit, so the count matches the round's own run.
- No test fails that passed before.

## Criteria

- **AC1 to AC6: met.**
  - The reviewer ran the hand checks again.
  - It mutated both strip handlers, and each pinning test went red.
- **AC7: met as worded.** All four of round 1's tests pass. But see
  finding 2.
- **AC8.** Not checkable here.

## Round 1's findings

- **Answered:** 1, 3, 4, 5 and 7.
- **Partly answered:** 2 and 6. See findings 1 and 3 below.

## Findings

1. **Medium.** Two messages still print native paths, and round 2 does not
   mention them:
   - the removed-`extends` message, `tcw/store/fs.py:1243`. By hand:
     `tcw capabilities list: C:\…\.tcw\tcw-config.yaml: 'capabilities.extends' was removed…`;
   - the override line at `tcw/cli.py:325-326`, whose `locator` is a
     `Path`.
2. **Medium.** Some tests fail the other way: their expected text, built
   with `str()` or `.resolve()`, holds `\`, while TCW prints `/`. The
   spec's Risks section assigns these to this item, so round 2's statement
   that "the 238 are TCW-231's" is not accurate. They are:
   - `test_project_info::test_ac13_each_setting_with_its_origin`;
   - in `test_project_files_cli`: `ac13` and `ac13a`;
   - in `test_project_provision`: `ac19`, `ac24[this]`, `ac24[3.11]`,
     `ac32` and `ac35`.
3. **Low.** `path_text` still wraps ids, slugs and URL paths, contrary to
   round 2's claim. It changes no output today, because ids are checked
   first, but it breaks the rule that values stay native. The sites:
   - in `tcw/store/fs.py`: `2148`, `3303`, `3306`, `3312`, `3314` and
     `3495`;
   - `tcw/object_folders.py:737-738`;
   - `tcw/taxonomy/cli.py:137`;
   - in `tcw/migrate/overrides.py`: `163`, `167` and `258`;
   - `tcw/work/backend.py:144`;
   - `tcw/work/model.py:284`;
   - `tcw/serve/server.py:358`;
   - the error messages in `tcw/work/jira/client.py`.
4. **Low.** Round 2's reason for keeping `repository.checkout` converted
   is wrong. `tcw/store/checkouts.py:113` and `tcw/migrate/legacy.py:817`
   quote the value as the user wrote it, which the spec leaves out of
   scope.
5. **Nit.** `tcw/move.py:545` and `_chdir` in `tcw/work/cli.py` apply
   `path_text` after `shlex.quote`; `_blocks_removed` applies it before.

All of them go to implement round 3.
