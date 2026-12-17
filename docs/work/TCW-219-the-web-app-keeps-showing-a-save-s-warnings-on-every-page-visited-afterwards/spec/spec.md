# Spec — The web app keeps showing a save's warnings on every page visited afterwards

## Capability changes

None. [Edit in the web viewer](tcw://tcw.capabilities/web/editing) says a
save that succeeds with a problem "comes back with a warning"; it does not say
how long the warning is shown. The fix makes the warning belong to the page
that was saved, which is what the record already implies.

## Problem

After a save or a create in the web app that answers with warnings, the amber
"Saved with validation issues" box stays on every page the user visits
afterwards, until the next save or until a form is opened. TCW-125's review
round 1 confirmed it with a probe test (create with a warning, click another
item: the box is still there).

**Where the box comes from.** `warnings` is state of the `App` component
(`web/client/src/ui/app.tsx:275`). `showSaveResult` sets it from the save's
answer (`:303-314`), and the box is drawn whenever it is not empty
(`:1608-1622`), above whatever page is shown. Three save paths call
`showSaveResult`: creating a taxonomy entry or capability (`:1096`), saving
one (`:1145`), and saving a work item's file or form (`workSaved`, `:1197`);
the new-item form calls it through `onCreated` (`:1681`).

**What clears it.** Only `enterWorkMode` (`:1210-1217`), which opens a form,
and the next `showSaveResult`. Leaving the page does not:

- `navigateTo` (`:769-807`), which every in-app move goes through (a tree
  row, an axis tab, a link inside a page, the filter), clears the problem,
  the editor, the form, the dirty flag, the errors and the conflict
  (`:775-781`), but not the warnings.
- A move from browser history (back or forward), adopted while rendering
  (`:541-555`), clears the file stage, the problem, the editor, the form and
  the dirty flag, and not the warnings either. The same defect, by the
  other way of leaving a page; found by this spec's sweep.

**The constraint.** TCW-125 shows a new item's create warnings on that item's
page, which the app moves to right after the create: `onCreated` calls
`showSaveResult` and then `navigateTo("work", folder, true)` (`:1680-1686`),
relying on `navigateTo` leaving the warnings, as its comment says
(`:1678-1680`). The test "a new item's page shows the warnings its create
answered with" (`web/client/src/ui/app.test.tsx:547-592`) pins it.

**The sweep.** Every piece of page state that a save or action sets and that
should end with the page, checked against both ways of leaving: `problem` is
cleared by both; `errors` and `conflict` belong to the editor, which both
clear (`setEditor(null)`), so leftover values are never drawn; `toast` times
itself out (`:299-302`); `fileStage` is cleared by both. `warnings` is the
only one left. Changing the scope (`:1306-1316`) keeps the same page and is
not a move away from it, so it keeps the warnings, as it keeps the page.

## Goals

- The warnings box is shown on the page whose save produced it, and is gone
  as soon as the user moves to another page, whether by a link, the tree, a
  tab, the filter, or the browser's back and forward buttons.
- After creating a new work item, the box with the create's warnings is
  shown on the new item's page (TCW-125), and goes when the user moves on
  from it.

## Non-goals

- What the box says, or where on the page it sits.
- The toast, which already times itself out.
- Changing the scope, which stays on the same page.
- Any server change: the warnings come from the server unchanged.

## Design

**D1. A move clears the warnings.** `navigateTo` clears `warnings` with the
other page state it clears (`web/client/src/ui/app.tsx:775-781`).

**D2. A move from history clears them too.** The branch that adopts a path
from history (`:545-554`) clears `warnings` with the rest.

**D3. The move after a create sets them again, after moving.** `onCreated`
(`:1677-1687`) moves to the new item's page first and then calls
`showSaveResult`, so the warnings set after the move are the ones shown. Both
calls run in one event handler, whose state updates React applies together
in order, so the later `setWarnings(findings)` wins over the move's
`setWarnings([])`. This is the order the adopt-from-Jira path already uses to
show a problem on the page it moves to (`:1691-1700`). When the create
answers with no folder there is no move, and the warnings show where the user
is, as today. The comment at `:1678-1680` is rewritten to say this.

Rejected: a flag on `navigateTo` meaning "keep the warnings". It would make
one argument (`saved`, which means "do not ask about unsaved changes") carry
two meanings, or add a second one used by one caller, when calling in the
right order needs neither.

## Abstraction litmus test

No new operation, and no operation changed: this is browser-side page state.
No backend is reached.

## Use cases

- **UC-1 to UC-8**: the web app shows the same box in every setup; the fix
  changes only when it disappears.
- **S-3 Which backend keeps the work**: create warnings come from either
  backend (a Jira link not recorded, for example); handled alike.
- **S-12 Operating system**: browser-side, the same everywhere.
- **S-1, S-2, S-4 to S-11**: not touched.

Checklist: 1 to 4 nothing located, written, read across projects or sent to
a backend that was not before; 5 a person is present, as in any web use;
6 no harness feature; 7 nothing can stop halfway; 8 no cost; 9 no file or
key; 10 tested in the app's own component tests, which render the whole app
over a faked server.

## Acceptance criteria

1. Create a work item whose create answers with a warning: the box with that
   warning is shown on the new item's page (the existing TCW-125 test still
   passes unchanged).
2. Then click another item in the tree: the box is not shown on that item's
   page.
3. Save an existing taxonomy entry, capability or work item file whose save
   answers with a warning: the box is shown on the same page; then move to
   another page with an axis tab: the box is gone.
4. Show the box after a save, then use the browser's back button: the box is
   not shown on the page gone back to.
5. A save that answers with no warnings shows no box, before or after a move
   (the existing test "a saved new item opens its page without asking about
   unsaved changes" still passes).
6. The web tests, type check and lint pass (`pnpm test`, `pnpm typecheck`,
   `pnpm lint`).

### Coverage

| #   | D1                         | D2                     | D3                          |
| --- | -------------------------- | ---------------------- | --------------------------- |
| 1   | n/a: no move after it      | n/a: no history move   | existing TCW-125 test       |
| 2   | create-then-tree test      | n/a: in-app move       | create-then-tree test       |
| 3   | save-then-tab test         | n/a: in-app move       | n/a: not a create (`:1145`) |
| 4   | n/a: history move          | back-button test       | n/a: not the create path    |
| 5   | existing test              | n/a                    | existing test               |

## Risks

- **Order of state updates.** D3 relies on two `setWarnings` calls in one
  handler being applied in order; React guarantees that for updates queued
  in the same event. Criterion 1's test would fail if it did not hold.
- **The new-item form's async handler.** `onCreated` runs after an awaited
  request, outside React's own event, where React 18 and later still batch
  and apply updates in order. Same test.
