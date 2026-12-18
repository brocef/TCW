## Fixed

- Web app: each read `App` (`web/client/src/ui/app.tsx`) rests on keeps its own failure (TCW-246). `failures`, one message per read (`project`, `board`, `taxonomy`, `capabilities`, `taxonomyUp`, `capabilitiesUp`), replaces the single `loadProblem`, which any list read's success cleared, so whether an error showed depended on the order of the answers.
- Web app: failures are drawn in a notice above the page, not in its place, so an open form or editor stays mounted and keeps its draft.
- Web app: `readRecords` settles its four reads one by one instead of with one `Promise.all`. With a parent missing, the `scope=up` reads answer 503 and no longer discard the two lists, on load or after a save. Without a `scope=up` answer, forms suggest the listed entries the served project owns.
- Web app: `loadRecords` returns the first list failure instead of throwing, so "Saved, but the lists could not be read again" is shown only when a list failed, and loading the current version after a conflict no longer leaves a rejected promise unhandled.
- Web app: the failure of a listed taxonomy entry or capability is kept in that page's answer, as a work item's is, and shown on that page alone (this replaces the rule of TCW-186). A page's own failure has a Retry that reads that page again.

## Internal

- `web/e2e/missing-parent.spec.ts` passes every run. It failed about one run in three, when the suggestions' 503 answered after the board. It also checks that a form survives that answer arriving late, and that the project's own capability is listed.
