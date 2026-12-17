# Implement round 2

Answers review round 1 (`review/round-1.md`), by hand on `fix/windows-442`.

## What was done

1. **Finding 1, accepted.** `CONTRIBUTING.md`'s "On Windows" now ends with a paragraph naming the one test that can fail under heavy parallel load:
   - the test, `tests/serve/test_security.py::test_a_write_with_no_content_length_is_refused_and_writes_nothing`;
   - its error, `ConnectionAbortedError` (WinError 10053);
   - its item, TCW-241, and the workaround: run it again on its own.

## Tests

Run just now, on Windows 11, at e2a1db47: `pytest -n 10 -q -p no:cacheprovider` gave **10022 passed, 196 skipped, 0 failed**. The Mac session's macOS run at c52207cc, the round before: 10014 passed, 188 skipped, 0 failed. `npx prettier@3.10.2 --check CONTRIBUTING.md`: clean.

## What the plan or spec got wrong

- **The note said the suite passes on Windows** without the one known race, which a run with `-n auto` can hit.

## Records changed

None.

## Rejections answered

`review/round-1.md`: finding 1 is fixed.
