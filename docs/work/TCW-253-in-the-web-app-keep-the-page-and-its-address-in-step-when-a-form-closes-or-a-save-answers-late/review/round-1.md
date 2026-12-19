---
verdict: accepted
judges: 1
---

# Review round 1 — In the web app, keep the page and its address in step when a form closes or a save answers late

**Who reviewed.** A read-only reviewer that did not write the code, in two rounds. It rejected the first and accepted the second. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 7. Met: `web/client/src/ui/app.test.tsx`, with the criterion's case named in each test. 5 has a test for Cancel and one for the item's row.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The whole suite, split by file, on the merged code: 11,026 tests passed, none failed and 201 were skipped, on Python 3.12.13 and on 3.14.6. CI on what was merged: run 50453359493 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

- **Accepted; the reason for the rejection.** Closing the form by the item's own row lost the kept save, and the old title was shown. Fixed, with a test.
- **Accepted.** A late save read the whole project again, with the board. It reads the lists of entries only.
- **Accepted.** The changelog said that a kept save is dropped when the scope changes. It may be applied then, to the same item, which is read again. The changelog no longer says it.
- **Not changed.** When two saves answer out of order, the older may show until the read that always follows.
- **Not changed.** "Load the item again" with a kept save has no test of its own; the reviewer tried it and it works.
