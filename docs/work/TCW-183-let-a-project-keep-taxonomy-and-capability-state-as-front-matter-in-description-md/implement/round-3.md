# Implement round 3

Answers a last adversarial code review of the whole item, asked for before the
release, while the item was at qa. Its reviewer answered NOT DONE. The fixes
below were tested by their author and have not been reviewed again.

## Must be fixed before release

Both broke projects that never set `record-layout`.

- **Python 3.11 and 3.12.** `Path.read_text(newline=...)` exists only from
  Python 3.13, so a move or rename crashed. `front_matter.read_exact` replaces
  it. The earlier suites ran on Python 3.14 only, which is why they passed.
- **An impossible date** (`2024-02-30`) in any `description.md`'s front matter
  stopped the whole store from listing. `is_record_text` now looks only at the
  keys and builds no value.

## Fixed here too

- `convert-records` stops at a file edited since it was read, instead of
  replacing the edit.
- It refuses a record file that is a symbolic link or is spelled in other
  letter case, and a `description.md` at any depth that would become a record.
- `update_term` leaves the description's bytes alone when it is given none.
- Spec 3.2 said `rm` of a record in the other layout exits 1. It removes the
  record, as it does one whose version cannot be read; the spec is corrected.

Before this review, four messages found at qa were corrected (`506d29b6`).

## Tests

Each code fix has a test that failed before it. The affected test files pass on
Python 3.12 and 3.14.
