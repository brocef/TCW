## Fixed

- `CreatedAt` and `ModifiedAt` format a date-only value (`YYYY-MM-DD`) as a
  calendar date in UTC, with no time, so a work item's `created` no longer
  shows as the previous evening west of UTC, or with an invented time east of
  it (`web/client/src/ui/modified-at.tsx`). Values that carry a time are
  formatted as before, date and time in the browser's zone. The committed
  bundle in `tcw/serve/dist` is rebuilt to match.
