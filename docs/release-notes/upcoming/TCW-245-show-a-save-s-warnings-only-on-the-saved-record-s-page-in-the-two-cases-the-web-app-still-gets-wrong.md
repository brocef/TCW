## Fixes

- In the web app, creating a taxonomy entry or a capability now opens the new record's page, with the amber "Saved with validation issues" box above it when the create warns. Before, the form closed onto an empty page, and the box had no record beside it.

- In the web app, a save that is still running when you move to another page no longer puts its warnings on the page you moved to. When it succeeds, a short message still says so. A form you open there while it runs, or open again after cancelling the one that was saving, is no longer closed by it, and no longer loses its unsaved changes. The same goes for creating a work item, adopting a Jira ticket, and opening a stage document.

- In the web app, "+ Create" now asks before discarding unsaved changes, as every other way of leaving a page does, and waits while a create is still saving.
