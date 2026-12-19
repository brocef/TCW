# Spec — In the web app, keep the page and its address in step when a form closes or a save answers late

Line numbers are those of `web/client/src/ui/app.tsx` on `main` at `ef8fd5ed0`.

## Capability changes

None. The records say what the web app shows and changes, and none of them describes this defect.

## Reproduction

In `tcw serve`, with a taxonomy entry `till` open at `/taxonomy/till`:

1. Click "+ Create Taxonomy", type a name, press Back to the list at `/taxonomy`, and agree to leave. The form stays open.
2. Click "+ Create Taxonomy", then Cancel. The page says "Select an entry." and the address is still `/taxonomy/till`. A change of scope while the form is open gives the same page.
3. On a work item, save its properties, open the form again while the save is running, and cancel after it has answered. The page shows the title from before the save until it is read again.

1 and 2 were read in the code at spec time, below. The plan's first step turns all three into failing tests.

## Problem

`enterCreate` sets the selected entry to none (`setSelected(null)`, `:1191`) and leaves the address. The page and its address disagree from then on:

- The code that adopts an address from history compares the address with the selected entry (`:697`). Back to the list names no entry, and none is selected, so it sees no change and keeps the form (1).
- Nothing selects the entry again when the form closes, through Cancel (`cancelEditor`, `:1250`) or through a change of scope (`:688`) (2).

The forms for work items do not do this. `enterWorkMode` keeps the item selected behind the form, so closing the form shows it.

For 3: a save that answers after its form was left reads the item again only when no form is open over it (`lateWorkAnswer`, `:1516`). Nothing makes up for that when the open form is closed.

## Goals

1. A form for a new entry closes to the page that the address names.
2. Back leaves such a form whenever it changes the address.
3. A work item's page shows a save that has answered, once the form over it closes.

## Non-goals

- An address for the form itself, such as `/taxonomy/new`. A reload would then open an empty form, and an entry could have that name.
- What Back asks, and when. TCW-249 settled it.
- The other things a late save does, which TCW-245 settled, except where the code did not do them (D2).

## Design

**D1. A form for a new entry has the address of the page it was opened on, and that page's entry stays selected behind it.** `enterCreate` no longer clears the selection. Cancel, a change of scope and a closed form then show the entry again, as they do for a work item. Back to the list is now a change of the page, so it closes the form.

The other answer is to move the address to the list when the form opens. It would add an entry to the browser's history for a form, so Back from the form would go to the entry and Cancel would leave the user at the list, having lost their place.

In the list, the entry stays marked as the selected one while the form is open. It is the one Cancel goes back to, and a work item is marked in the same way.

**D2. The save of an entry that answers while a form for a new entry is open over it** reads the entry again, as it does when no form is open: the form for a new entry does not use what the page holds.

Added while implementing, when the test of criterion 6 showed it: such a save read nothing again under an unchanged scope. The branch for a late answer set `saved` for the list read at the end of `save`, and then returned before it. So the list kept the old name or status after a save whose page was left, though TCW-245 D2 says that the lists are read again. Now the lists of taxonomy and capabilities are read again, and the entry shown with them. The board is not, under an unchanged scope: such a save does not change it, and a Jira project would read it from Jira.

**D3. A work item's late save is remembered when it finds a form open over its item.** When that form closes without a save of its own, whatever closes it (Cancel, the item's own row in the list, "Load the item again"), the page takes the saved record at once and reads the item again. It is forgotten when the page or the scope changes. It is not done while the form is open, since the form was filled from the page, and an item that changes under it would change what the form compares with.

## Abstraction litmus test

No operation is added or changed. This is the web app's page.

## Use cases

- **UC-1:** Cancel and Back, the first two cases, meet every project with a taxonomy or capabilities.
- **UC-3, UC-4:** the change of scope exists only in a project with parents or children.
- The checklist finds nothing else: nothing is located, written or fetched.

## Acceptance criteria

1. Case 1 of the reproduction: the form closes, and the list is shown at `/taxonomy`. Refusing to leave keeps the form, its text and the address.
2. Cancel of a form for a new entry shows the entry that the address names. Opened from the list, it shows "Select an entry." at the address of the list.
3. A change of scope, with the control and with Back, shows the entry that the address names.
4. Saving the form goes to the new entry's page, as before, and Back from there goes to the page the form was opened on.
5. Case 3 of the reproduction: the page shows the new title as soon as the form is cancelled, or closed by a click on the item's row.
6. An entry's save that answers while a form for a new entry is open over it: Cancel shows the saved text. One that answers on another entry's page reads the lists again.
7. The same for capabilities as for taxonomy in 1 to 3.

## Risks

- The selected entry and an open form now exist at the same time for taxonomy and capabilities. Code that took "nothing selected" to mean "a form is open" would be wrong. There is none in the render path: the form is shown whenever `editor` is set (`:2023`).
- Tests that expect "Select an entry." after Cancel have to change where the form was opened on an entry. That is the defect.
