# Spec — Show a save's warnings only on the saved record's page, in the two cases the web app still gets wrong

## Capability changes

None. [Edit in the web viewer](tcw://tcw.capabilities/web/editing) says a
save that succeeds with a problem "comes back with a warning", and says
nothing about which page shows it or where the app goes after a create.
Both fixes make the app do what that record already implies: the warning
is shown with the record it is about. `capabilities.yaml` declares no
change.

## Reproduction

Traced in the code at commit `960f2e7eb`, not tried in a browser. The plan's
first tests reproduce each case in the app's component tests, which render
the whole app over a faked server, and must fail before the fix.

**Case 1, a save still running when the user leaves.**

1. Open a capability, click Edit, change a field, click Save. The server is
   slow to answer, and will answer with a warning.
2. Before it answers, click another capability in the tree. The page asks
   "You have unsaved changes. Leave without saving?"; answer OK. The other
   capability's page is shown.
3. The save answers. **What happens:** the amber "Saved with validation
   issues" box, listing the first capability's warnings, appears on the
   second capability's page. **What should:** the second page shows no box.

The same happens for a work item's file, properties form, comment and
`capabilities.yaml` saves, and for the new-item form (see Problem).

**Case 2, creating a taxonomy entry or capability.**

1. On the Capabilities tab, click "+ Create Capabilities", fill in a path,
   set Status to Partial, and click Save. The server answers `201` with the
   new capability and the warning "Partial requires Gaps".
2. **What happens:** the form closes and the box shows the warning above an
   empty detail pane; no capability is selected. **What should:** the new
   capability's page is shown, with the box above it, as a new work item's
   page is after its create (TCW-125).

## Problem

**Where the box comes from.** `warnings` is state of the `App` component
(`web/client/src/ui/app.tsx:275`). `showSaveResult` sets it from a save's
answer and shows the toast (`:303-314`); the box is drawn above whatever page
is shown whenever `warnings` is not empty (`:1616-1628`). TCW-219 made the
box end with its page by clearing it in `navigateTo` (`:769-786`, at `:780`),
in the branch that adopts a path from the browser's history (`:544-556`, at
`:550`), and when a form opens (`enterCreate` `:987`, `enterCore` `:1036`,
`enterWorkMode` `:1222`).

**Case 1: an answer that arrives after the page was left is applied to the
page now shown.** Every request below awaits its answer and then changes
`App` state, with nothing recording which page it started on. The state
changes land on whatever page is shown by then; the values the code reads
(`editor`, `workMode`, `selected`, `scopeKey`, `data`) are those of the
render in which the request started.

- A taxonomy entry or capability save (`save`, `:1048`). After the create
  request (`:1097`) or the update request (`:1138-1142`) it calls
  `showSaveResult` (`:1104`, `:1153`), then closes the editor and clears
  every unsaved flag on the page (`setEditor(null)`, `setDirty(false)`,
  `:1155-1156`; `setDirty(false)` empties the whole set of unsaved parts,
  `:255-261`). On a refusal it sets `conflict` (`:1143-1146`) or `errors`
  (`:1147-1152`), which any open editor draws (`:1660-1662`). Its `finally`
  clears `saving` (`:1161`), the one flag that marks any editor as saving:
  while it is set, the editor is drawn faded and takes no clicks
  (`web/client/src/style.css:349-352`), whichever record it is for.
- A work item's file, properties, comment and declaration saves. Each form
  is its own component; after its request it calls the `onDirty` and
  `onSaved` it was given (`web/client/src/ui/work-forms.tsx:109-110`,
  `:222-223`, `:354-355`; `web/client/src/ui/declaration-form.tsx:79-83`,
  `:212`, `:307`), read from the render whose button was clicked. In `App`,
  `onDirty` is `setDirty`, `commentDirty` or `declarationDirty`
  (`app.tsx:255-270`), and `onSaved` is `workSaved` (`:1204-1215`), which
  calls `showSaveResult`, may clear the unsaved flags, closes any open work
  form (`setWorkMode(null)`) and reads the shown item again
  (`retryDetail()`).
- The new-item form's create (`work-forms.tsx:495-508`). `App`'s `onCreated`
  (`app.tsx:1685-1697`) closes the open work form, moves to the new item
  without asking about unsaved changes (`navigateTo(..., true)`), and shows
  the warnings there.
- Adopting a Jira ticket (`work-forms.tsx:685-702`). `App`'s `onAdopted`
  (`app.tsx:1699-1711`) closes the open work form, moves to the adopted item
  with `navigateTo("work", folder)`, which asks "Leave without saving?" if the
  page now shown has unsaved work, and sets the page's problem line.
- Opening a stage file (`openFile`, `:1226-1251`) and starting a new one
  (`newFile`, `:1253-1280`). After the read or the request, each opens a file
  form for the item it started on (`selected` as it was then) and sets
  `fileStage`, on whatever page is now shown.

So when the user leaves the page while one of these is running, its answer
shows its warnings on the page now shown, and can also close a form the user
has since opened there, mark that form's unsaved work as saved so that
leaving it later asks nothing and loses the draft, open a form for the wrong
item, or move the user away from wherever they went.

**Leaving a page** is more than `navigateTo` and the history branch, which
TCW-219 named. Three more places change the page shown, its axis, selection
or scope:

- `enterCreate` (`:966-988`) sets `selected` to null and opens the create
  form, from the "+ Create" button (`:1522-1531`), which is shown and
  enabled during a save. It does not ask about unsaved work: it replaces an
  open editor's draft without asking.
- The scope control (`:1316-1323`) asks, then closes the editor and any work
  form and changes the scope in the address. The selection stays.
- The work-detail effect that swaps a Jira key in the address for the item's
  folder changes `selected` while staying on the same item (TCW-219 review
  round 1).

**The sweep.** Repository-wide over `web/client/src`: every awaited request
whose continuation changes `App`'s page state, reads and writes alike. The
list above is its result. The two `/api/resolve` reads
(`shared-components.tsx:140`, `work-views.tsx:79`) change only their own
component's links. Detail and list reads already drop an answer for a page
or data no longer shown (`TAnswer`, `app.tsx:143-151`).

**Case 2: a record create leaves no record selected.** Opening the create
form sets `selected` to null (`enterCreate`, `app.tsx:981`), and after the
create the editor closes (`:1155`) with `selected` still null, so the box sits
above an empty detail pane. The server's answer names the new record:
`{"term": …}` for a taxonomy entry (`tcw/serve/records.py:228-233`) and
`{"capability": …}` for a capability (`records.py:294-300`, `:325-327`),
each carrying its `full-id` (`records.py:31-44`), from which `itemKey`
(`web/client/src/ui/route-utils.ts:23-28`) gives the key a page is selected
by. The new-item form already moves to the new item's page and shows the
warnings after moving (`app.tsx:1685-1697`, TCW-125 and TCW-219 D3).

## Goals

- A save's warnings box is shown only on the page the save was started on.
  If the page shown has changed by the time the save answers, the box is not
  shown anywhere.
- Any request in Problem's list that answers after the page shown has
  changed, or a record or new-item save that answers after its form was
  closed, changes nothing on the page now shown, apart from its toast and
  the lists: no box, no problem line, no editor errors or conflict, no form
  closed or opened, no unsaved work marked as saved, no move, and no "Leave
  without saving?" question.
- After creating a taxonomy entry or capability, the app shows the new
  record's page, with the create's warnings box above it when there are
  warnings, as it does for a new work item.
- "+ Create" does not throw away unsaved work without asking.

## Non-goals

- What the box or the toast says, or where the box sits.
- Stopping the user from leaving while a save runs, or rewording "Leave
  without saving?".
- Cancelling a request whose page was left. The save still happens on the
  server.
- Telling the user that a save they left has failed. The user answered OK
  to leaving without saving; a late failure shows nothing (see Risks).
- Opening the new record's tree row after a create when its parent row was
  already collapsed (see Risks).
- Any server change.

## Design

**D1. The app knows which visit of a page it is on.** A visit is a stretch
of time during which the page shown — its axis, its selection and its scope
— does not change. `App` keeps a visit number that goes up by one whenever
that page changes, whatever changed it: `navigateTo`, a move from history,
`enterCreate`, the scope control, or a future path nobody has listed.
Comparing the page each render shows with the one before, rather than
listing the places that change it, is the point: the review of this spec
found two such places missing from the first draft's list.

The number must be readable from three places: the render, so callbacks can
be bound to it (D3); an event handler, when a request starts; and the code
after an `await`, when its answer arrives. The project's lint rules refuse
writing a ref during render (`react-hooks/refs`, an error in the
`eslint-plugin-react-hooks` recommended set `pnpm lint` uses). So the number
is React state, updated during render by the same adopt-while-rendering
pattern the history branch uses (`:544-556`), and copied into a ref for the
code after an `await` in a layout effect (`useLayoutEffect`), which React
runs synchronously as it applies the render. An ordinary effect may run
later, after a network answer has already been handled, and would let a
late answer read the old number. The plan may choose another mechanism
that meets this paragraph and passes `pnpm lint`.

**D2. An answer is applied only while its visit is current.** Every request
in Problem's list takes the visit number when it starts. When its answer
arrives, it compares that number with the ref's current one (never with a
number read from the same closure, which would always match) **once**,
before changing any state, and everything it then does follows from that one
check. A record save also requires its editor to be the one still open
(D7). If the check fails, the answer does only this:

- its toast: the save's or create's message with its count of issues, as
  `showSaveResult` would word it; "Adopted <key>"; and the failure toasts of
  `openFile` ("Could not open …") and `newFile` ("Could not start a new …")
  as today;
- refreshing the lists that show the change (`loadRecords`, the board, and
  the full item list), but only when the scope is the one the request
  started under. A scope change reads the lists itself, and the loaders
  held by the old closure would write the old scope's lists over the new
  one's, the overwrite the test "a list read the scope has moved past does not
  replace the newer one" (`app.test.tsx:1064`) guards against.

It does nothing else: no warnings box, no `problem`, `errors` or `conflict`,
no editor or work form closed or opened, no `fileStage`, no unsaved flag
cleared, no move, and no change to another save's `saving` (D5). The one
`retryDetail` it does is for a work save whose page is still the one shown
with no form open over it (its own form closed, or a form opened over a page
part and closed again): it reads that item again so the saved change shows.
(Added at review round 2, which found a comment that answered after a form
was opened and closed missing from its own page.) If the
check passes, it does what it does today, and D4 for a record create.

For case 1, this is the request's first alternative: **drop the warnings of
a save whose page has been left.** Rejected: keeping them and saying which
record they belong to. It would show one record's warnings beside another,
which is what TCW-219 removed, with a label to explain it away. The warnings
are not lost: they are validation findings on the saved record, which
`tcw validate` reports and the record's next save shows again. The record's
own page does not list them; that is unchanged.

**D3. The callbacks `App` gives the forms are bound to the visit they were
rendered for.** The forms call `onSaved`, `onDirty`, `onCreated` and
`onAdopted` after their requests, through the callback they held when the
save started (checked in review for every form). `App` passes each form
these callbacks wrapped with the visit number of the render that creates
them. React applies no render whose page and visit number disagree: a state
update made while rendering makes it render again before applying. A call
made once that visit is over does only D2's list: for `onSaved`,
`onCreated` and `onAdopted`, its toast and the item lists. An `onDirty` call
is ignored. The forms do not change.

**D4. A record create opens the new record's page.** When a taxonomy or
capability create answers with success and D2's check passes, `save` moves
to the new record's page with `navigateTo(axis, key, true)`, where `key` is
`itemKey` of the answer's `term` or `capability`, and calls
`showSaveResult` after moving, in the order TCW-219 D3 set for the new-item
form, so the box set after the move is the one shown. The move closes the
editor and clears the unsaved flags itself. Because the check is taken once,
before the move, the move's own change of visit does not drop the box. An
answer whose record has no `full-id` leaves the page as today: the box above
the empty pane.

After any successful record save, the lists are read again (`loadRecords`),
as today, but **outside the save's own error handling**. A list read that
fails after the save succeeded is reported as a toast ("Saved, but the lists
could not be read again: …"). It never reaches the editor's `errors`, and
never makes a successful create look failed, which would leave the create
form open for a second Save that makes a second record.

**D5. `saving` belongs to the editor whose save is running.** Today one
`saving` flag serves every editor, so an editor the user opens on the next
page, or after Cancel on the same page, is drawn faded and takes no clicks
until the old save answers (`style.css:349-352`). Clearing the flag on a page
change is not enough: D7 makes a cancelled editor's answer a late one, and a
late answer that left the flag alone would leave it set for good, with every
later Save refused (`save` returns early while `saving`, `:1049`). So `App`
records which editor (D7's identity) has a save running, and an editor is
saving only while that is its own identity. Closing or replacing the editor
ends its saving state at once. An answer, late or not, clears the record only
if it is still its own editor's, so it never re-enables the Save button of a
second save already running.

**D6. "+ Create" asks before discarding, and waits for a running create.**
`enterCreate` asks "Leave without saving?" when the page has unsaved work,
like every other way of leaving. The "+ Create" button is disabled while a
create is saving, so a second create form cannot be opened under a running
one. It stays enabled while an existing record's save runs; clicking it then
is a page change (the selection goes to null), which D1 sees.

**D7. A record save's answer belongs to the editor it saved.** Leaving the
create form does not always change the page shown. Cancel stays clickable
while saving (`style.css:353-355`, `content-views.tsx:515-521`), and the
filter box or the current tab leave the selection null. Each of those asks,
and the user agrees to discard the form. Each record editor that
`enterCreate` or `enterCore` opens therefore gets an identity, kept while its
draft is edited, and the open editor's identity is copied to a ref as the
visit number is. `save` takes the identity when it starts, and D2's check
fails unless that editor is still the open one. This also stops a late
answer from closing an edit form that the user cancelled and opened again on
the same page. The new-item form gets the same rule: `onCreated` moves and
shows its box only while the new-item form that started the create is still
open. Otherwise it does D3's list.

The same holds for every work form that replaces the item page (a stage
document, the properties form, the new-item form and the Tickets view): the
visit number of D1 also goes up whenever such a form opens or closes. Each
opening is a new `workMode` object, so a form cancelled and opened again on
the same page is a new visit too. A form's late `onSaved`, `onDirty`,
`onCreated` or `onAdopted` then does D3's list, and a late `onDirty` is
ignored, so it cannot mark the new form's draft as saved. `openFile` and
`newFile` open no form once another form has opened or closed since they
started. (Widened at review round 1, which found a new-item create, answering
after its form was cancelled and reopened, clearing the new form's unsaved
flag.)

The work list's "+ New item" and "Tickets" buttons stay shown while their own
form is open. A click on the one whose form is already open does nothing: it
does not ask and does not open the form again. Opening it again would end the
running create's or adoption's visit while the user stays on its form, so
its answer would not move them, and a second Save would make a duplicate
item. (Added at review round 2.)

## Abstraction litmus test

No new operation, and no operation changed: this is page state in the
browser. The server and its answers do not change, and no backend is reached
that was not before.

## Use cases

- **UC-1 to UC-8**: the web app behaves the same in every setup. A record
  is created only in the served project, and its key comes from its
  `full-id` with the served project's id, as the tree's own keys do.
- **S-3 Which backend keeps the work**: work saves and creates answer the
  same way under either backend; adoption is Jira-only and is covered by D2
  and D3.
- **S-7 Several people at once**: not touched. Two writers' saves are still
  checked by revision on the server.
- **S-8 Partial failure**: a request that fails after its page was left shows
  nothing on the page now shown; before, its error could land in an editor
  the user had opened since.
- **S-12 Operating system**: browser-side, the same everywhere.
- **S-1, S-2, S-4 to S-6, S-9 to S-11**: not touched.

Checklist: 1 to 4 nothing located, written, read across projects or sent to
a backend that was not before; 5 a person is present, as in any web use; 6 no
harness feature; 7 a save still completes on the server when its page is
left, as today, and only the page's reaction is dropped; 8 no cost; 9 no file
or key; 10 tested in the app's component tests (`web/client/src/ui/app.test.tsx`),
which render the whole app over a faked server whose answers a test can hold
back, as the test at `:1078-1089` does.

## Acceptance criteria

Criteria 1 to 18 are tests in `web/client/src/ui/app.test.tsx` that render
the app over the faked server. "Held" means the test keeps the named
request's answer back until it lets it go. "Leave" means: click the named
row, and answer OK to "Leave without saving?", which the test checks was
asked.

1. **Record save, page left.** Open capability A, click Edit, change a
   field, click Save; while the save is held, leave to capability B. Let the
   save answer with a warning. B's page shows no "Saved with validation
   issues" box, and the toast "Saved with 1 validation issue" appears.
2. **Record save, page left, form opened there.** As 1, but before letting
   the save go, open B's edit form (its Save button enabled, D5) and change a
   field. After the answer: B's form is still open with the changed value,
   and clicking capability C asks "Leave without saving?".
3. **Record save refused, page left.** As 2, but the held save answers
   `409` with a stale revision. B's form shows no error and no conflict
   banner.
4. **Work item file save, page left.** Open work item X's stage file form,
   change it, click Save; while held, leave to item Y; let it answer with a
   warning. Y's page shows no box.
5. **New-item create, form left.** Fill in the new-item form and click
   Create; while held, leave to item Y; let the create answer with a folder
   and a warning. The address stays at Y's page, no box is shown, and the
   create's toast appears.
6. **File open, page left.** On item X, click to edit a stage file; while
   the file read is held, click item Y. When the read answers, Y's page is
   shown and no file form is open. The same for "new round" (`newFile`).
7. **"+ Create" during an edit save.** On capability A, edit a field and
   click Save; while held, click "+ Create" (enabled), and answer OK when
   asked. Let the save answer with a warning: the create form is still open,
   with no box.
8. **"+ Create" during a create.** Start a capability create and hold it:
   "+ Create" is disabled until the create answers.
9. **Create form cancelled while its create runs.** Start a taxonomy
   create, hold it, click Cancel and confirm. Let the create answer with a
   warning: no record page is opened, the address is unchanged, no box is
   shown, and the toast appears.
10. **Edit cancelled and reopened while its save runs.** On capability A,
    edit a field, click Save; while held, click Cancel, confirm, click Edit
    and change a field. Before the answer, the new form's Save button is
    enabled (D5). After the answer the edit form is still open with the new
    change, and its Save button is still enabled.
11. **Record save, page kept.** TCW-219's "AC 3: a save's warnings show on
    its page and go with a tab" still passes unchanged.
12. **Taxonomy create.** The faked `/api/taxonomy` list leaves the new entry
    out before the create and includes it after. Create the entry; the create
    answers with a warning. The new entry's page is shown (its name as the
    page's heading, and the address its path), with the box and the warning
    above it.
13. **Capability create.** As 12, for a capability. Then click another
    capability: the box is gone.
14. **Create with no warnings.** A taxonomy create that answers with no
    warnings shows the new entry's page and no box.
15. **List read fails after a create.** A taxonomy create succeeds and the
    list read after it fails. The new entry's page is shown with the
    create's box, a toast says the lists could not be read again, the create
    form is closed, and exactly one create request was sent.
16. **Scope changed while a save runs.** On capability A, edit and save;
    while held, change the scope and confirm; let the save answer. The lists
    shown are the new scope's, and no list read for the old scope is sent
    after the answer.
17. **"+ Create" asks.** With an edit form open and a field changed, click
    "+ Create": the page asks "Leave without saving?"; answering Cancel
    keeps the edit form and its change.
18. **Nothing else regresses.** TCW-125's "a new item's page shows the
    warnings its create answered with", TCW-219's four tests (`app.test.tsx`
    :636, :648, :657, :681), "AC 19: a new term's labels go in the create
    request" (:2186) and "a list read the scope has moved past does not
    replace the newer one" (:1064) pass unchanged.
19. **The end-to-end test.** `web/e2e/parity.spec.ts` creates a taxonomy
    entry and a capability and then finds each by its exact text
    (`:168`, `:178`, `:202`, `:220`). After D4 that text is both the new
    page's heading and its tree row, so the test is changed to name which
    one it means, and `pnpm test:e2e` passes.
20. The web checks pass: `pnpm test`, `pnpm typecheck`, `pnpm lint`, and
    `pnpm check:build` with the rebuilt `tcw/serve/dist` committed.

## Risks

- **A late failure is silent.** After D2, a save refused after its page was
  left shows nothing, while a late success shows a toast. The user had
  agreed to leave without saving, and the record, opened again, shows what
  was saved. Telling them the save failed would need every work form to
  report its failures to `App`, which they do not today; that is a separate
  change if it is wanted.
- **The Jira-key swap counts as a new visit.** When an item is opened by its
  Jira key, the work-detail effect replaces the key with the folder once
  the item is read, which D1 counts as a page change. A save started before
  that swap would have its answer dropped. No save can start before the item
  is read, since its page has nothing to edit until then; the plan confirms
  this or makes the swap keep the visit.
- **D4 moves before the lists are read again.** Until they are, the new
  record is not in the tree, and the pane may say "Select an entry." under
  the box for the length of one list read. `navigateTo` also works out
  which tree rows to open from the lists in the closure of the render where
  Save was clicked, which do not hold the new record (`pathTreeAncestors`,
  `web/client/src/model/tree.ts:86-97`). The new row's parent opens only by
  the rule that opens a parent the first time it gains a child
  (`app.tsx:915-934`), so a parent that already had children and was
  collapsed stays collapsed. Criteria 12 and 13 check the page once
  the lists are read, not the tree.
- **Case 2 changes what the page shows after every record create.** The
  end-to-end test is the one test known to depend on the old page
  (criterion 19). CI does not run `pnpm test:e2e`, so it must be run by hand
  for this change.
- **D3 relies on a form's save calling the callback it held when the save
  started.** True of every form today. Criteria 4 and 5 fail if it stops
  being true.
- **Editor identity.** D7 needs an identity that survives edits to the
  draft, since `updateDraft` replaces the editor object on every change
  (`app.tsx:955-962`). Comparing editor objects would wrongly drop an
  answer after any edit made while saving.

## Notes

Origin: TCW-219's review rounds. Case 1 was the first adversarial review's
note 2, and case 2 the second review's N2 (TCW-219 `review/round-1.md`,
N2).

Spec review round 1 (an `adversarial-spec-reviewer` agent, verdict NOT
DONE) changed this spec. Every finding was checked against the code before
it was applied:

- **Accepted.** B1: `enterCreate` and the scope control change the page.
  D1 now detects any change of the page shown. D6 covers the create-twice
  case and the existing discard without asking.
- **Accepted.** B2: writing a ref during render fails `pnpm lint`. D1 keeps
  the number in state and copies it to a ref in an effect.
- **Accepted.** B3: the toast lists in D2 and D3 now agree, and `openFile`
  joins the sweep. The sweep's test is now "awaited request whose
  continuation changes page state", not the HTTP method. `newFile` and
  `openFile` take D2's check themselves, not D3's wrapping.
- **Accepted as a Risk, not built.** S1: late failures stay silent.
- **Accepted.** S2: `saving` belongs to its visit (D5).
- **Accepted.** S3: the end-to-end test is part of this change (criterion
  14).
- **Accepted, narrowed.** S4: the collapsed-parent tree row is stated as a
  Risk and a non-goal. Round 1's answer, reading the lists before moving,
  was withdrawn in round 2 (below), and the brief "Select an entry." state
  is a Risk.
- **Accepted.** S5: criteria pinned (a changed field, a list that changes
  after the create, the toast).
- **Rejected.** The smaller version, a page key without a visit number.
  Moving away and back to the create form would give the same key, so a
  late create would still move the user. The visit number costs one state
  value and one effect more.

Spec review round 2 (a second `adversarial-spec-reviewer` agent, asked only
whether D1 to D6 held; verdict NOT DONE) found that the visit number itself
holds, and four defects in this change's own design, each confirmed in the
code:

- **Accepted.** Criterion 7 clicked "+ Create" while D6 disabled it. D6 now
  disables it only while a create is saving.
- **Accepted.** Leaving the create form by Cancel, the filter box or the
  current tab does not change the page shown (Cancel stays clickable while
  saving, `style.css:353-355`), so D4 would have moved a user who had
  discarded the form. D7 ties a record save's answer to the editor it saved,
  and the new-item form's create to that form. This also fixes the
  same-page cancel-and-reopen case the reviewer placed outside the change,
  since the same rule covers it at no extra cost.
- **Accepted.** D4's list read sat inside the save's error handling, so a
  failed read after a successful create reported the create as failed and
  invited a second create. D4 now moves on the create's own answer and
  reads the lists outside that handling.
- **Accepted.** A late answer refreshed the lists through loaders bound to
  the old scope. D2 now refreshes only under the scope the request started
  under.

Plan stage, first pass: writing the plan found that round 2's D5 ("leaving
a page clears `saving`, and a late answer does not touch it") left `saving`
set for good once D7 made a cancelled editor's answer late. The item went
back to spec, and D5 now ties `saving` to the editor whose save is running.
D2's toast list also names `newFile`'s failure toast, which it does today.

Implement round 1: D3 said a late `onSaved` does only the item lists, which
contradicted D2's rule that every late save shows its toast. D3 now agrees
with D2, as the code does.
