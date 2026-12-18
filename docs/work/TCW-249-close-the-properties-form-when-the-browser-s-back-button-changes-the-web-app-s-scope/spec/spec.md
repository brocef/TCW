# Spec — Close the properties form when the browser's Back button changes the web app's scope

## Capability changes

None. `tcw.capabilities/web` already promises "deep links and browser history"; this makes it hold for the scope.

## Reproduction

Reproduced on 2026-12-18 on main (`dfff08322`), in Chromium driven by a script, against `tcw serve` on a file-based project `app` with one parent `core` beside it.

1. Open an item, choose the scope `down`, and click **Edit**.
2. Press Back. The address loses `?scope=down`, and the form stays open.
3. Type in the form's title under `down` and press Back. Nothing is asked, the address changes, and the form stays with the typed text.

The scope control, for the same change of scope, asks about unsaved work and closes the form.

## Problem

Two places in `web/client/src/ui/app.tsx` compare only the path of an address, and the scope is in its query string:

- `blocker` (line 606) holds a Back or Forward with unsaved work only when the path differs.
- `shownPath` (line 632) closes the open form or editor only when the path differs.

So a save that is running when Back is pressed finds its form open on a page read again under another scope, and the next save is refused with "Changed since this form loaded it".

## Goals

- Back and Forward across a change of scope or project filter do what the scope control does: ask about unsaved work, then close an open form or editor.

## Non-goals

- What the scope control does is not changed.
- A save's warnings and an adoption's problem stay across a change of scope, as they do with the scope control.

## Design

**D1.** The blocker also holds a move whose scope differs. Two addresses have the same scope when `scopeSearch(scopeParams(search))` is equal, the form the page itself uses, so an unknown parameter or another order of parameters is no change.

**D2.** The code that adopts an address from history remembers the scope beside the path. When only the scope changed, it closes the form and the editor and drops the unsaved mark, which is what the scope control does. Text typed in an item's comment box or declaration form goes with the mark, for the scope control too (added at review): until now it stayed on the page without counting as unsaved, so leaving the page next lost it without a question. When the page changed too, it does what it does today.

The scope control and `navigateTo` close forms before they move, so for them D2 finds nothing open.

**D3** (added while implementing: the test of criterion 4 showed it). A save that answers after the scope changed refreshes what is now shown: the item or entry on the page, when it is the one saved and no form is open over it, and the lists, under the scope now shown. The new scope's own reads may have been answered before the save was, so without this the page keeps the value from before the save. The scope control has the same defect today and is fixed by the same change.

**D4** (added at QA, which met it). When a taxonomy entry, a capability or a work item's properties are saved, the page takes the saved record, and an entry's revision, from the save's answer at once. Until now it kept the old ones until it had read it again, so an editor opened in that moment held the old values, and its save was refused as stale though nobody else had changed anything. This was so before this item, and is the same refusal this item is about.

A save also drops a read of the same record that is still under way, and reads the record again (added at review): an older read that answers after a second save would otherwise put the first save's text back.

D3 replaces the rule of TCW-245 D2 that the lists are read again only under the scope the save started in. Its reason was that the old read would put the old scope's lists back. The lists are now read for the scope shown.

## Abstraction litmus test

No new operation, and no change to one. The change is in one browser component; no store or backend is involved.

## Use cases

- **UC-3, UC-4:** the scope control exists only for a project with parents or children, so only these setups meet the defect.
- **UC-1:** not affected; there is no scope to change.
- The checklist finds nothing else: nothing is located, written or fetched.

## Acceptance criteria

1. With a form open and nothing typed, Back to the same path under another scope closes the form and asks nothing.
2. With something typed, Back across a scope asks once. Refused: the address, the form and the text stay. Accepted: the address changes and the form is closed.
3. The same holds for Forward, for a move that changes only `project=`, and for the editor of a capability.
4. A save that answers after such a Back leaves no form open, and the item's page shows the saved value.
5. Back between two addresses that differ only in an unknown parameter asks nothing and keeps the form.
6. Every existing web test passes unchanged.
7. After a late save under another scope, reached by Back or by the scope control, the board or the two lists are read once more, under the scope now shown and never under the old one.
8. Pressing Edit on an entry or an item right after saving it, before the page has read it again, opens the saved values, and the second save is accepted.

## Risks

- Someone who presses Back with typed text is now asked a question that was not asked before. That is the intent: the same question is asked for every other way of leaving.
