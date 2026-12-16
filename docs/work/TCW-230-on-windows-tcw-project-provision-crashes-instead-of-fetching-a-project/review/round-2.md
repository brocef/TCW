---
verdict: accepted
judges: 2
---

# Review round 2

**Who reviewed.** A separate read-only reviewer agent (`tcw:reviewer`),
which wrote none of the code, judged commit `e2e36fd4`. It ran in copies
extracted with `git archive`, and confirmed that `tcw` imported from each.
`judges: 2` because `implement/` now holds two rounds.

## Review round 1's findings

All five findings (2–6) are answered as implement round 2 says:

- **Finding 2.** The `..` gap is recorded in S-12, and `_bound_problem` is
  not this item's code.
- **Finding 3.** `_remove_clone(keep_going=True)` is exactly
  `rmtree(ignore_errors=True)` on POSIX. That was checked under WSL, where
  the mutant without the early return differs. On Windows it removes what
  it can and leaves the rest. Without `keep_going` it raises as round 1 did.
- **Finding 4.** Implement round 2 states the correct count.
- **Finding 5.** The wording is fixed.
- **Finding 6.** `_plain_path` behaves as round 1's inline code did, and it
  is tested on every system.

## Mutants

| Mutant                                                     | Red                                                                            |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------ |
| `_plain_path` without its UNC branch                       | `test_the_final_path_loses_only_its_long_path_prefix`                          |
| the handler always raises                                  | `test_a_cleanup_after_a_failure_removes_what_it_can`                           |
| `rmtree(ignore_errors=True)` on Windows too                | the same test (`loose` remains)                                                |
| the handler never raises                                   | the same test (`DID NOT RAISE`)                                                |
| no `chmod`                                                 | the same test                                                                  |
| no POSIX early return                                      | the POSIX test's assertions, run under WSL                                     |
| round 1's behaviour: stop at the first failure, swallowed | **survived** in `e2e36fd4`; red once finding 1 below was applied               |

## Criteria

- **AC1–AC9: met.**
  - The reviewer ran AC2's hand check again through the CLI, with `HOME`
    and XDG isolated. All four cases behaved as expected, and no staging
    folder was left.
  - The capability records `fetch-a-project-that-is-not-on-this-machine`
    and `provision-declared-stores` still describe the code.
- **AC10: met by comparison.**
  - It covered `test_fetch_project`, `test_fetch_project_platform`,
    `test_store_provisioning` and `test_project_provision`.
  - The same 28 failures appear at `e70dd31a` and at `e2e36fd4`, and all 28
    are TCW-231's.
  - The full suite was not run again. Round 2 changes only `_remove_clone`
    and `_plain_path`.

## Findings, and what was done

1. **Low, applied after the verdict.** The Windows cleanup test did not
   guard round 1's stop-at-the-first-failure behaviour. On Python 3.12,
   `rmtree` removes `objects/loose` before it reaches the held file. The
   held file now sits in `a/`, which is visited first. The mutant above
   then goes red, and the test passes with the code.
2. **Low, applied.** S-12 now says "on the same volume".
3. **Low, applied.** The release note names the one harmless case Windows
   accepts and macOS and Linux refuse.
4. **Info.** Implement round 2's commit corrected review round 1's verdict
   from accepted to rejected, and said so. The reviewer did not judge that
   correction.
5. **Info, applied.** The changelog's short line is rewrapped.

## Not checked

- The full bare suite. About 250 failures predate this item on Windows
  (TCW-231), and the macOS and Linux CI runs on push.
- The POSIX test under pytest. Its assertions ran under WSL's Python 3.10.
