# Implement round 3

Answers `review/round-2.md` (rejected). All changes are in `ceef2d8f`.

## What was done

1. **Row 34** (`examples/unary/README.md`) now names each check by what it
   is. It says the records check and the completion check refuse nothing in
   the example as checked in, and that what a reader sees in place is the
   check that comes before both, for a stage whose verdict is missing. The
   three in-place commands are unchanged. Two recipes for a copy follow:
   - **The completion check:** an accepted `qa/round-1.md` on "Renew a loan
     online", with its `review/round-1.md` deleted. Tried in a copy: the
     first command gives "completion gate: review: the current verdict is
     none; …", exit 3.
   - **The records check:** a `capabilities.yaml` on "Reserve a book" naming
     a missing capability by its full identifier. Tried in a copy: "records
     gate: bookshelf.capabilities/catalogue/no-such-thing: declared new but
     not in the ledger", exit 3.
2. **Row 8** says the library system's `docs/changelog.md` is in the example
   and only its `README.md` is left out.
3. **`test_25`** asserts that `validate` exits 0 before reading its report.

## Tests

- Bare `pytest -q` from the repository root at `ceef2d8f`, run just now:
  **9094 passed, 115 skipped**. `git status --short examples/` afterwards
  was empty.
- The suite at `058bc06a`, the commit review round 2 judged, was 9094
  passed and 115 skipped as well.

## What the plan or spec got wrong

Nothing new.

## Records changed

None.

## Rejections answered

`review/round-2.md`: items 1, 2 and 3 under "What implement must do".
