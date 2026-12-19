---
verdict: accepted
judges: 1
---

# Review round 1 — Check tcw:// links written in Markdown's other forms

**Who reviewed.** A read-only reviewer that did not write the code, in two rounds, together with TCW-14. It accepted this item in the second. The session that wrote the code wrote this round.

## Acceptance criteria

1, 3 and 4. Met: `tests/test_link_forms.py`, for 25 forms.
2 and 8. Met: the tests that were there pass, and `tcw validate` gives no error on this repository.
5. Met: `tests/migrate/test_migrate_legacy.py` and the tests of references.
6. Met: `tests/test_known_missing_links.py`.
7. Met with another limit: a megabyte of each of 28 such texts is read in under 5 seconds, the limit the test allows for a slow machine.

## Records

Changed, as declared: `cli/reference-a-tcw-object`, `cli/validate-a-project` and `cli/mark-a-link-as-known-to-be-missing`.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The whole suite, split by file, on the merged code: 11,026 tests passed, none failed and 201 were skipped, on Python 3.12.13 and on 3.14.6. CI on what was merged: run 50453359493 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

- **Accepted.** A link or definition broken across the lines of a quote was not read. It is.
- **Accepted.** `](tcw://x` repeated took a time that grows with the square of its length. Fixed, with a test.
- **Accepted.** `tcw migrate` could read a link that exists only once code is left out of the text. It reads none there now.
- **Accepted.** Windows line ends, an empty line within a title and an address split by code had no test. Each has one.
- **Checked against the web app's own library.** On 20,000 generated texts the two differ on 19. Those looked at are all a definition followed by more text on its line, which the library itself reads wrongly.
- **Not changed.** `\\<tcw://…>` and a definition inside a task list's entry are not read. Both are rare.
- **Accepted, though both are older than this change.** A rename changed the Windows line ends of a description without front matter, and the reading of 3.x files missed the end of a `~~~` fence in such a file. Both are fixed, with tests.
