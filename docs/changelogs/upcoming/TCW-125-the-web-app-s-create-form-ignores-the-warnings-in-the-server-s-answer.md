## Fixed

- `NewItemForm` passes the create answer to `onCreated` as a third argument,
  and the app shows its `warnings` with `showSaveResult`, as every other save
  does, so they appear in the "Saved with validation issues" box on the new
  item's page and are counted in the toast (`web/client/src/ui/work-forms.tsx`,
  `web/client/src/ui/app.tsx`). Before, the create answer's warnings were
  dropped. The committed bundle in `tcw/serve/dist` is rebuilt to match.
