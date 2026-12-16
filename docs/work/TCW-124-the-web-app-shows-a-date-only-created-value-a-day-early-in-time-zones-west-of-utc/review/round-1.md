---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`) that did not write the code, on fix/TCW-124 at c6709b98 (made from main at eaf067b3, which has not moved). Recorded by the coordinating session of the autonomous bug run on 2026-12-16.

## Checks run for this round

- `pnpm test`: 19 files, 321 tests passed; the same with `TZ=UTC`.
- `pnpm lint`: exit 0. `pnpm exec tsc --noEmit`: exit 0. `prettier --check` on every changed file: clean.
- `pnpm check:build`: exit 0, and the tree was clean afterwards, so the committed bundle matches a fresh build.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- Python suite: relied on the run of this commit (`9721 passed, 118 skipped`, no failures), started after the bundle was built and staged; the change touches no Python.
- The new test failing before the fix: the reviewer copied the files into a throwaway folder with main's `modified-at.tsx` and got `Tests 1 failed | 2 passed (3)`, `expected 'Created Oct 23, 2026, 5:00 PM' to be 'Created Oct 24, 2026'`; with the fixed file, 3 passed.

## Acceptance criteria

1. Met: a date-only created value shows its own day, with no time, west of UTC (the zone check and the CreatedAt test, which also checks the `datetime` attribute).
2. Met: a modified timestamp is shown as before. The test builds its expected text with the same formatter as the code instead of writing the time out; since the zone check pins Los Angeles, this comes to the same thing.
3. Met: the existing shared-components and content-views tests pass.
4. Met as intended: test, lint and check:build pass; `pnpm typecheck` judged as for TCW-122 and TCW-123 (tsc passes, touched files pass prettier; the whole-repository prettier backlog on main is not this item's).

`capabilities.yaml` declares no change, which is right: the web capability says nothing about how dates are formatted.

## What the reviewer checked beyond the criteria

- Value shapes: `created` is always exactly `YYYY-MM-DD` (a Python `date`, from the file name in the files backend and from `parse_created` in the Jira backend, sent with `isoformat()`); `modified` is always a UTC timestamp ending in `Z`, or empty. No other shape reaches the two components.
- The test's time zone setting: with the default worker pool it does not leak into other test files (checked with a probe file sharing one process); under a thread pool the setting does not take effect, and the zone check then fails loudly instead of passing.
- Every date the web client shows: created and modified go through `CreatedAt` and `ModifiedAt`; comment times always carry a time; the Jira ticket's created value is shown as raw text; the tree sort compares strings. No other display has this bug.
- The headless browser comparison is credible: each browser context sets its zone, the page's own `new Date("2026-12-10").getDate()` gives 9 in Los Angeles and 10 in Berlin, and the two builds differ exactly as predicted ("Dec 9, 2026, 4:00 PM" and "Dec 10, 2026, 1:00 AM" before, "Dec 10, 2026" after).

## Findings

Belongs to this change: none.

Noted, not filed (minor): the shared test fixture `workItem` gives `created` a timestamp shape the server never sends (harmless; those tests only count lines); and CI runs no vitest, so the new test guards local runs only.
