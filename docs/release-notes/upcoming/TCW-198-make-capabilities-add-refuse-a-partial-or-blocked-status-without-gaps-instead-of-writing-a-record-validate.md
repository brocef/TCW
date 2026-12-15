## Improvements

- `tcw capabilities add` now takes `--field K=V`, as `tcw capabilities set`
  does, so any field can be given when a capability is created. A `Partial`
  capability can be made valid in one command:
  `tcw capabilities add billing/refund --status Partial --field "Gaps=No partial refunds"`,
  and a `Blocked` one with `--field "Blocked by=<capability>"`.
- `tcw capabilities add` refuses a `Partial` status without `Gaps`, and a
  `Blocked` status without `Blocked by`, instead of writing a capability that
  `tcw validate` then reports as an error. Nothing is written, the command
  exits with status 2, and the message says which field is missing and how to
  give it. A script that added such a capability and then set the field with
  `tcw capabilities set` should give the field to `add` with `--field`
  instead. The web app's create page is unchanged: it still saves the
  capability and shows the missing field as a warning.
