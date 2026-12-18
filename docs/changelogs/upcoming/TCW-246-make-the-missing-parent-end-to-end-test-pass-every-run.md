## Fixed

- Web app: each read `App` (`web/client/src/ui/app.tsx`) rests on keeps its own failure (TCW-246). `failures`, one message per read, replaces the single `loadProblem`, which any list read's success cleared, so whether an error showed depended on the order of the answers.
- Web app: failures are drawn in a notice above the page, not in its place, so an open form or editor stays mounted and keeps its draft.
- Web app: `readAxis` settles an axis's list and its suggestions apart, where `readRecords` awaited all four reads with one `Promise.all`. With a parent missing, the `scope=up` reads answer 503 and no longer discard the two lists, on load or after a save. Without a `scope=up` answer, forms suggest the served project's own list, read for that when another scope is shown.
- Web app: `loadRecords` returns the first list failure instead of throwing, so "Saved, but the lists could not be read again" is shown only when a list failed, and loading the current version after a conflict no longer leaves a rejected promise unhandled.
- Web app: the failure of a listed taxonomy entry or capability is kept in that page's answer, as a work item's is, and shown on that page alone (this replaces the rule of TCW-186). A page's own failure has a Retry that reads that page again.
- Web app: a page already shown stays when a later read of it fails, with the reason in the notice (`failedAnswer`). An item's failed re-read used to drop the item, and with it the properties form or a comment being typed. This changes what a test of TCW-185 recorded.
- Web app: Retry and `reloadBoard` raise a number the reading effects depend on, in place of `load` and a second board read of their own, so an older answer that arrives last is dropped. The lists' reads are numbered (`newestRecords`), so one that a save started no longer replaces a newer scope's lists. A board failure is cleared when the project no longer keeps work.
- Web app: the properties form compares its draft, on saving, with the item it opened with (`PropertiesForm`, `opened`). It compared with the item as last read, so after a reread under the open form another writer's change was sent back as the form's own, with the new value as `expected`, and the server's stale check let it through.

## Internal

- `web/e2e/missing-parent.spec.ts` passes every run. It failed about one run in three, when the suggestions' 503 answered after the board. It also checks that a form survives that answer arriving late, and that the project's own capability is listed.
