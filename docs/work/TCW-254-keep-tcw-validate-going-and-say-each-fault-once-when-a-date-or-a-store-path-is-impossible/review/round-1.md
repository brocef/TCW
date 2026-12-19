---
verdict: accepted
judges: 1
---

# Review round 1 — Keep tcw validate going, and say each fault once, when a date or a store path is impossible

**Who reviewed.** A separate read-only agent that did not write the code read `cd9f2478d..ff7b7d58e` and `c3a9c0431` against the specs, ran the affected tests on Python 3.12 and 3.14, broke the code in copies of its own, and tried the commands. It recommended rejecting this item for the first four findings. After the fixes a second agent, which had seen neither, read `c3a9c0431..a537489c1`: it recommended rejecting too, for the two findings marked "second review". A third agent read the fixes for those (`a537489c1..de6d5623a`) and recommended accepting. The session that wrote the code wrote this round.

## Acceptance criteria

1, 2, 4. Met: `tests/test_impossible_values.py`, and by hand.
3. Met: `test_the_board_treats_a_date_as_it_treats_a_syntax_error`, now beside a sound item.
5, 6, 7. Met: `test_a_wrong_taxonomy_is_said_once_beside_a_capability_that_names_it` for five wrong paths, `test_a_path_that_names_a_file_is_one_error`, and `test_a_check_of_one_capability_still_says_the_taxonomy_is_wrong`.
8. Met: `test_tcw254_project_new_does_not_advise_a_fetch_that_would_be_refused`.
9. Met: `test_yaml_is_read_through_one_module`.

## Records

`tcw.capabilities/cli/validate-a-project` says what is checked when the taxonomy cannot be opened.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10347 passed, 199 skipped, 1 failed` at `de6d5623a`, on Python 3.14, the files split over eight `pytest` commands run at the same time. The one failure was `tests/test_no_node.py`, whose list of functions that may say "node" lacked a new one; it was added in `277e57ac8`, which changes that test file alone, and the file passes. The fixes after it (`dfa4b1b4c`) were tested with the 126 test files that use the changed code or read TCW's source, all passing. CI ran the whole suite on what was merged, `5a51bec77`, on Python 3.11 and 3.14: passed, both jobs and the web build (run 50423220824).
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the linking guide, the changelog and the release note, and all are updated.

## Findings

- **Accepted, mended.** With a capability that names a Subject, why the taxonomy cannot be opened was still said twice.
- **Accepted, mended.** A save of one capability in the web app no longer said that the taxonomy is wrong.
- **Accepted, mended.** The record said that the capabilities are not checked at all, which was true for one kind of path only.
- **Accepted, mended.** The release note said that `tcw work list` goes on past a mistyped date. It stops, and now names the file.
- **Accepted, mended.** Every item in the test's project was unreadable, so the board test showed nothing beside a sound item.
- **Accepted, mended (second review).** With a path in a refused form and a wrong `repository` beside it, what is wrong with the repository was dropped.
- **Accepted, mended (second review).** With `taxonomy.path` in a project that is not on this machine, the capabilities were not checked at all, and nothing said so.
- **Accepted, mended here though small and separate:** a value tagged as a type it is not, such as `!!bool x`, ended in a plain Python error.
- **Accepted as a limit.** A character YAML forbids is refused before the text has a name, so its error names no file, as before.
