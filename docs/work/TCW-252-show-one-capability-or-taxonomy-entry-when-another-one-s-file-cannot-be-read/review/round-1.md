---
verdict: accepted
judges: 1
---

# Review round 1 — Show one capability or taxonomy entry when another one's file cannot be read

**Who reviewed.** A separate read-only agent that did not write the code read `cd9f2478d..ff7b7d58e` and `c3a9c0431` against the specs, ran the affected tests on Python 3.12 and 3.14, broke the code in copies of its own, and tried the commands. It recommended accepting this item. The session that wrote the code wrote this round.

## Acceptance criteria

1, 2, 3, 5, 6. Met: `tests/test_broken_neighbour.py`, and by hand.
4. Met: `test_tcw252_an_entry_opens_beside_one_whose_file_is_broken` in `tests/serve/test_overrides.py`, the three `TCW-252` tests in `web/client/src/ui/app.test.tsx`, and in Chrome.

## Records

None declared, and none needed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10347 passed, 199 skipped, 1 failed` at `de6d5623a`, on Python 3.14, the files split over eight `pytest` commands run at the same time. The one failure was `tests/test_no_node.py`, whose list of functions that may say "node" lacked a new one; it was added in `277e57ac8`, which changes that test file alone, and the file passes. The fixes after it (`dfa4b1b4c`) were tested with the 126 test files that use the changed code or read TCW's source, all passing. CI ran the whole suite on what was merged, `5a51bec77`, on Python 3.11 and 3.14: passed, both jobs and the web build (run 50423220824).
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the web viewer guide, the changelog and the release note, and all are updated.

## Findings

- **Found by hand, mended.** The page still showed only the list's error, because an entry was read only when its list held it.
- **Accepted, mended.** The plan said that no guide changes.
- **Accepted, mended.** The web tests covered capabilities only; one for a term was added.
- **No defect found:** the entry is read once for each read of its list, an entry the list no longer holds is cleared when the list comes back, and a draft survives Retry.
