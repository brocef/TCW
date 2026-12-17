## Fixed

- Web app: an answer that arrives after its page was left no longer changes the page now shown (TCW-245). `App` (`web/client/src/ui/app.tsx`) keeps a visit number, raised whenever the page shown (axis, selection, scope) changes, adopted while rendering and copied into a ref by a layout effect. A taxonomy or capability save (`save`), the work forms' `onSaved`, `onDirty`, `onCreated` and `onAdopted`, `openFile` and `newFile` check it once when their answer arrives. A late answer shows only its toast and reads the lists again, and only under the scope it started in. It sets no warnings, problem, errors or conflict, closes or opens no form, and clears no unsaved flag.
- Web app: creating a taxonomy entry or capability moves to the new record's page (`navigateTo(axis, itemKey(...), true)`) and shows the create's warnings there, after the move, as the new-item form does (TCW-125, TCW-219). The lists are read again outside the save's error handling, so a failed list read shows a toast ("Saved, but the lists could not be read again") and no longer reports a successful create as failed.
- Web app: the `saving` flag belongs to the editor whose save is running (`savingEditor`), so an editor opened on another page, or after Cancel, is no longer drawn as saving. Each opening of the record editor has an `id` (`TEditorSession`), and a save's answer changes the page only while that editor is still open. A new-item create moves only while the form that started it is still open.
- Web app: "+ Create" asks before discarding unsaved work (`enterCreate` calls `confirmLeave`), and is disabled while a create saves.

## Internal

- The Playwright tests (`web/e2e/parity.spec.ts`, `web/e2e/missing-parent.spec.ts`) make their project with `tcw project new`. They still called `tcw init`, removed in 4.0, so the suite failed in setup. CI does not run it. `parity.spec.ts` finds a new record by its heading and tree row, since the record's page now opens after a create.
