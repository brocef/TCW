### Fixed

- `web/client/src/ui/app.tsx`: `enterCreate` keeps `selected`, so a form for a new entry has the page it was opened on behind it, as the work forms have. Cancel and a change of scope show that page, and a move in history to the list is a change of page, which closes the form (TCW-253).
- A work item's save that answers while a form is open over the item is kept in `lateSave`, and applied by `leaveWorkMode`, with a new read of the item. It is dropped when the page or the scope changes, or when that form saves.
- `save`: an answer that comes after its page or editor was left reads the project's lists again through `setProjectReads`, under the scope now shown. Under an unchanged scope nothing was read: the branch returned before the `loadRecords` it set `saved` for (since TCW-245).
