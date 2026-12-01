## Fixed

- `tcw taxonomy move`, `tcw capabilities move` and `tcw work move` with a
  destination equal to the object's place (`--top` on an object already at
  the top, or `--into` the folder it is already in) are refused, still with
  exit 3, as `<full id> is already at the top of the store; nothing was
  changed` or `<full id> is already in <id-path>; nothing was changed`. They
  used to print check c's rename wording, `<full id> already has that name`.
  The test is in `_moved_to` (`tcw/move.py`), so it runs only for a move and
  before `_check_free`; a rename to the same name keeps `already has that
  name`. An override of an inherited term or capability already in place gets
  the same message, since the test runs before the override check.
