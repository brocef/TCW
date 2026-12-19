---
verdict: accepted
judges: 1
---

# Review round 1 — Say why a store below a closed folder cannot be read, and let no rename pass over it

**Who reviewed.** A read-only reviewer that did not write the code read the whole branch and tried the cases on Python 3.14 and, for closed folders, 3.12, and read the corrections its findings led to. Its last report accepts all four items. A second read-only reviewer read the two small corrections that came after it, to the folder check of TCW-258 and to a phrase of TCW-164's warning, and accepts both. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 6. Met: `tests/test_closed_folders.py`, each with a folder closed (mode 000) and one that only lists its names (444).

## Records

None changed, as the spec says.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the changelog and the release note, and both are written.

## Findings

- **Accepted.** A closed checkout in an entry that a personal manifest or `TCW_PROJECT_<ID>` overrules stopped a rename, though it would not be used if it were open. Mended, with a test for each.
- **Accepted, though older than this change.** With the placed checkout closed and a fetched clone beside it, the clone answered and a rename passed over the checkout. Mended, with a test.
- **Accepted.** With a closed cache folder, a store that was never fetched was said to be unreadable, and stopped a rename. A test of TCW-208 says the same: it is `unresolved`. Mended, with a test.
- **Accepted, in a second round.** Four more cases, each mended with a test. Another project's manifest entry for a closed folder stopped a rename. A closed checkout was missed when the entry that decides names no repository. A store at its own path waited for a closed checkout it does not use. And `tcw validate` did not name a closed folder inside an open checkout that a clone answers for. The closed checkout is now looked for where the store would be found, with the same entries in the same order.
- **Accepted.** A clone behind a link whose target cannot be looked at is known to be there. A checkout that can be entered but not listed was called closed, though TCW can see that it has no store; it is passed over now. **Not changed:** a clone in a folder that only lists its names counts as not known.
