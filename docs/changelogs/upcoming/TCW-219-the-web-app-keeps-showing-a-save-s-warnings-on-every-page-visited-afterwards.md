## Fixed

- Web app: the "Saved with validation issues" box no longer follows the user to every page visited after a save (TCW-219). `navigateTo` and the branch that adopts a path from browser history (`web/client/src/ui/app.tsx`) clear `warnings` with the other page state; the new-item form's `onCreated` moves to the new item's page first and calls `showSaveResult` after it, so a create's warnings still show there (TCW-125). Opening a taxonomy or capability form (`enterCreate`, `enterCore`) clears them too, as opening a work form (`enterWorkMode`) already did.
