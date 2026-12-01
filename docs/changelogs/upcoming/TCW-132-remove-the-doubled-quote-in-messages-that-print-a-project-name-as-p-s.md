## Fixed

- Eight messages no longer put a possessive straight after a quoted project
  name, which printed two quotes in a row, as in `'cc''s`: `not_its_project`
  in `tcw/scope.py`, `own_only_line` in `tcw/output.py`, the B9 refusal and
  the D3 report in `tcw/migrate/overrides.py`, the three B7 blockers in
  `tcw/migrate/stores.py`, and `clash_warning` in `tcw/store/base.py`. Each
  now names the project as `the <thing> of project '<P>'`, or names the
  project alone where nothing followed the possessive. The two B7 blockers
  that also print a store's path now put that path in parentheses, as
  `tcw validate` already does.

## Internal

- `tests/test_possessive_wording.py` fails if the pattern (`''s`, `'s`
  after a `!r` value, or a possessive split across two string literals on
  neighbouring lines) comes back in the text files under `tcw/` (not the
  built client in `tcw/serve/dist/`), `web/client/src/`, `docs/guide/`,
  `docs/capabilities/`, `skills/` or `README.md`. `docs/work/` and released
  changelogs and release notes are not scanned, since they keep the wording
  they were written with.
