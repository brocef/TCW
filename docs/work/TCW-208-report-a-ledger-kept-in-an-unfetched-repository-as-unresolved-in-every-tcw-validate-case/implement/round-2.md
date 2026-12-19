# Implement round 2 — Report a ledger kept in an unfetched repository as unresolved in every tcw validate case

Reopened after the merge: CI failed on Python 3.11, in eleven of this item's tests.

## What was done

1. `Path.is_dir()`, `exists()` and `is_file()` raise `PermissionError` for a path inside a folder that cannot be searched on Python 3.11 and 3.12, and answer False on 3.14. So on the older ones `tcw validate` stopped with "Permission denied" for a store path that round 1 says is one error.
2. The checks on a store's own location, in `tcw/store/fs.py`, `tcw/ownership.py` and `tcw/validate.py`, use `_is_dir`, `_exists` and `_is_file` of `tcw/store/project.py`, which answer False on every Python.
3. So that this hides nothing, `tcw validate` reports a default `docs/<component>` that may not be read, and `tcw project convert-records` refuses one. On Python 3.14 both acted as if the project had no such store: the first said nothing, the second recorded a conversion of records it had not seen.
4. The tests of an unreadable path also run with the older answers imitated, so that 3.14 alone notices the fault.
5. The changelog and the release note. The released 4.4.2 has the same fault on Python 3.12.

## Checks

- The old code: 11 of the 41 tests fail on 3.14 (those with the older answers), 22 on 3.12. The new code: all 41 pass on both.
- By hand on Python 3.12, twelve ways of naming an unreadable folder: the old code stopped in ten, the new one reports each once.
- A closed `docs/`, and a `checkout` inside a closed folder, by hand on 3.12 and 3.14: the same answer on both.
- CI on the first part of the change (`e976ecbfc`), with Python 3.11 and 3.14: passed, both jobs and the web build (run 50418843609).
- Bare `pytest` on all of it: `10347 passed, 199 skipped, 1 failed` at `de6d5623a`, on Python 3.14, the files split over eight `pytest` commands run at the same time. The one failure was `tests/test_no_node.py`, whose list of functions that may say "node" lacked a new one; it was added in `277e57ac8`, which changes that test file alone, and the file passes. The fixes after it (`dfa4b1b4c`) were tested with the 126 test files that use the changed code or read TCW's source, all passing. CI ran the whole suite on what was merged, `5a51bec77`, on Python 3.11 and 3.14: passed, both jobs and the web build (run 50423220824).

## What round 1 got wrong

- It was accepted on a full run with Python 3.14 alone. CI also runs 3.11, and how a path that cannot be read is answered differs between them.

## Autonomous decisions

- **Pushed in two parts.** The first part made `main` pass again and was pushed before its review; the second answers that review.
- **The same answer on every Python, in one place,** over catching the error where validate runs a check: opening a store asks the same question for every command.
