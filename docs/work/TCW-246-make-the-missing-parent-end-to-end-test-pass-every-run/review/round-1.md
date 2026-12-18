---
verdict: accepted
judges: 1
---

# Review round 1 — Make the missing-parent end-to-end test pass every run

**Who reviewed.** A separate read-only agent that did not write the code read
the whole change at `2e408846e` against the spec, ran probe tests of its own,
and recommended accepting it once `pytest` had passed. The session that wrote
the code wrote this round and ran the long suites. What came after
`2e408846e` (a code comment, a sentence and a line break in the documents,
TCW-249's folder and the rounds) was read by the author only; the built web app
is the same.

## Acceptance criteria

Tests are in `web/client/src/ui/app.test.tsx` unless said otherwise.

1. Met: test C1; and in a browser, the form was open 10 times of 10.
2. Met: test C2, in both orders.
3. Met: test C3; a real server without the parent lists `own-cap`.
4. Met: test C4.
5. Met: test C5.
6. Met: test C6.
7. Met: test C7.
8. Met: test C8; and in a browser.
9. Met: test C9, and the two changed tests of TCW-186.
10. Met: `missing-parent.spec.ts` passed 20 runs of 20, 5 tests each, with the
    held-suggestions test and the tree test in it.
11. Met: `pnpm test` 373 passed; `pnpm lint`, `pnpm typecheck` and
    `pnpm check:build` exit 0; `pytest` below.
12. Met: the two C12 tests, for an item and for a term.
13. Met: test C13.
14. Met: test C14 for the board; the lists' half is in C17.
15. Met: inside test C5, under `scope=down`.
16. Met: `work-forms.test.tsx`, "sends the values it opened with, though the
    item was read again since".
17. Met: the three C17 tests.
18. Met: test C18.

The reviewer broke four of the behaviors again in a scratch copy, and the tests
named for them failed, as the implement round says.

## Records

`tcw.capabilities/web`, the one path in `capabilities.yaml`, says what the code
does. The reviewer checked its new paragraph against a real project whose
parent is missing.

## This repository's two rules

- **Bare `pytest`, as CI runs it**, on `2e408846e`:
  `10052 passed, 199 skipped in 1239.83s (0:20:39)`. No Python file differs
  from main on this branch. The tests that read documents, the web app or the
  manifests were run again after the last edits: 1937 passed, 3 skipped.
- **`documentation-sync`** was run over the whole difference. Its triggers fire
  for the web viewer guide, the release note, the changelog and
  `docs/development/use-cases.md`, and all four are updated. They do not fire
  for the README, CONTRIBUTING, the documentation layout, the Jira guide, the
  examples, the skills or the configuration references: no command, key,
  install step or folder changes.

## Findings

None blocks. The implement round says what was done with each small one.
TCW-247, TCW-248 and TCW-249 hold what needs an item of its own.
