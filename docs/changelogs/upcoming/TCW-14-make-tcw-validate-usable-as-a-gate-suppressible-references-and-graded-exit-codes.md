## Added

- `<!-- tcw: known-missing -->` directly after a `tcw://` link marks it as known to lead nowhere: `tcw validate` gives no error for it when the lookup's outcome is `MISSING`, and counts it. A mark that is no longer true, follows no checked link, or is misspelled is a warning with its line (TCW-14, `known_missing_marks` in `tcw/validate.py`).
- `tcw validate --allow dangling-links` exits 0 when every error is a link to something that does not exist (TCW-14).
- `tcw validate` prints one line for each check on standard error, before the count: `pass`, `fail`, or `skip` with the reason (TCW-14, `Run` in `tcw/findings.py`). A check that could not cover all it should is `skip`, with the errors it found counted. Standard output does not change.

## Changed

- A reference to an object behind a folder that cannot be read is an error that says so, and no longer `no <kind> <address>`: `tcw/locate.py` answers `ERROR` and not `MISSING` there, since it is not known whether the object exists (TCW-14).

## Internal

- `Finding` has two more fields, `check` and `missing_link`, which take no part in comparison. `closed_stores` also gives the component (TCW-14).
