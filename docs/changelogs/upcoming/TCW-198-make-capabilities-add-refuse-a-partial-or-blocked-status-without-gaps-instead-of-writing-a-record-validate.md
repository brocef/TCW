## Added

- `tcw capabilities add --field K=V`, repeatable, built by the same `_fields`
  helper as `set`: the same meaning and errors, including `field 'Status'
  given more than once` when `--status` and `--field Status=` are both given.
  `add --status` no longer has an argparse default; the store's own default of
  `Missing` applies.

## Changed

- `FsCapabilitiesStore.add` refuses, with `UsageError` (exit 2) and before
  writing anything, a record whose merged fields have `Status: Partial`
  without `Gaps` or `Status: Blocked` without `Blocked by`. The message is
  the validation finding followed by `: give it with --field '<field>=<value>';
  nothing was written`. The check runs after every earlier refusal, so a
  dangling `Blocked by` is still reported as a dangling reference. It is on by
  default; the new keyword-only argument `allow_incomplete=True` skips it.
  Outside tests, only the web app's `POST /api/capabilities` route passes it,
  since its create form has no input for either field and the route reports
  the finding as a warning with the save.

## Internal

- `CAP_STATUS_REQUIRES` and `status_requirement_problems` in
  `tcw/store/base.py` hold the rule once; `FsCapabilitiesStore._field_findings`
  and `add` both use it, so validation's findings are unchanged word for word.
