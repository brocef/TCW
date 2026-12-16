---
verdict: rejected
judges: 1
---

# Review round 1

**Who reviewed.** A separate read-only reviewer agent (`tcw:reviewer`),
which wrote none of the code, judging commit `44dfa1a4` against base
`4507ffd8`. It read the stage text from `tcw work stage prompt review`. The
slug form needs Jira credentials, which this machine lacks. It ran
everything in an extracted copy of the commit, from which `tcw` was confirmed
to import. The session that wrote the code wrote this record from its report.

## Acceptance criteria

1. **Met.** `tests/test_fetch_project.py`: `42 passed, 1 skipped`, against
   `21 failed, 22 passed` at base. The skip states its reason.
2. **Met.** The reviewer ran the hand check again through the CLI, with
   `HOME` and XDG isolated:
   - absent: exit 0;
   - empty: exit 0;
   - non-empty: exit 1, and the file is kept;
   - the wrong project: exit 1, with nothing left.

   At base, the absent case exits 1 with a traceback.
3. **Met.** Adding `FILE_SHARE_DELETE` to the share mode turns the pin test
   red ("DID NOT RAISE OSError").
4. **Met**, by three tests.
5. **Met.** All four cases have tests, and the junction test goes red when
   `_is_link` is removed from either function.
6. **Met.** Removing the `chmod` turns it red. It also turns
   `test_an_unknown_ref_fails_and_leaves_nothing_behind` red, so the
   `_obtain` cleanup is tested too.
7. **Met, by an equivalent.** The pytest test runs only off Windows. Its
   assertions were run on Linux (WSL Ubuntu, Python 3.10):
   - at the commit, the same call list as at base: the `O_DIRECTORY` open,
     the `dir_fd` mkdir, and the `src_dir_fd`/`dst_dir_fd` rename;
   - with the POSIX `mkdir` made by path, the assertions fail.
8. **Met, once this round records two mutants the implement round left
   out.** The two mutants:
   - the share-mode mutant, against the AC3 pin test;
   - the POSIX mkdir-by-path mutant, against the AC7 assertions.

   Both went red. The reviewer also re-ran four of the round's own mutants,
   and each went red on the test it claims.
9. **Met.** S-12 matches the code.
10. **Met, from the recorded lists.** 611 failures, none new, 58 fixed. In
    `tests/test_project_provision.py`, 27 fail, all of them already failing
    at base.

## The Windows pin

The reviewer found no way for a fetch to write outside the folder it
checked, and no way to delete user data:

- **The invalid-handle comparison** works: an absent folder raises with
  `winerror` 2.
- **The buffer bound** is checked.
- **No handle leaks** on either refusal. With the `os.close` removed, a
  probe showed both folders could not be renamed.
- **A UNC path through `\\localhost\C$`** is held, and pinned.
- **An 8.3 short name** is refused, which errs on the safe side.
- **`rmdir`** never removes a link's target.

Every `sys.platform` branch keeps the old POSIX call.

## Suite, as CI runs it

On Windows, the bare suite cannot pass: 611 of its failures predate this
item (TCW-231, TCW-229). The comparison above is the gate here. The macOS
and Linux suite runs in CI on push.

## Documentation

`tcw work docs` fires only the changelog, the release note and use-cases.
No guide, README, CONTRIBUTING or skill says anything about provisioning on
Windows. `capabilities.yaml` declares nothing, and the record
`cli/fetch-a-project-that-is-not-on-this-machine` names no platform. Its
claims now hold on Windows. Prettier passes, as the project configures it.

## Findings

1. **Medium (process), answered here.** The two AC8 mutant rows were
   missing from the implement round. They are recorded above.
2. **Low.** On Windows, `../nowhere/../base` is accepted where POSIX refuses
   it. That is safe, because Windows collapses `..` by text, but it falls
   short of Goal 1's "refuses exactly", and nothing records it.
3. **Low.** `_obtain`'s cleanup used to be `rmtree(ignore_errors=True)`.
   `suppress(OSError)` around `_remove_clone` stops at the first failure
   instead of removing what it can. That is a POSIX change on an error path.
4. **Low.** The round says 39 failures remain in
   `tests/test_project_provision.py`; it is 27.
5. **Low.** Two wording problems:
   - the release note speaks of `.tcw-staging-…` folders left behind, but a
     released Windows version crashed before making one. The leftover users
     saw was the store checkout's `.<name>.tcw-<hex>`;
   - the changelog drops "on the same volume".
6. **Info.** No test covers the UNC prefix stripping. Removing it left all
   10 tests passing.

**Verdict: rejected.** Each finding is small, but findings 3 and 5 change
code and user-facing text, and an accepted verdict would send them to qa
without anyone having judged them. Implement round 2 answers findings 2–6;
review round 2 judges it.
