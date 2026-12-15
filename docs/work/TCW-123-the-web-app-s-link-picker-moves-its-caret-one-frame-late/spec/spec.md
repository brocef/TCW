# Spec — The web app's link picker moves its caret one frame late

Written from the "Proposed request wording" comment on the ticket
(2026-12-15) and the correction comment after it (the TCW-77 folder reference
is dropped: no such item exists any more), which the requester authorised
working from.

## Capability changes

None. `tcw.capabilities/web/pick-references-and-known-values-from-suggestions`
says that typing `tcw://` offers the objects of all three axes and inserts the
chosen one's address; it says nothing about where the caret goes, and the fix
keeps everything it does say. No taxonomy term changes. `capabilities.yaml`
declares empty lists.

## Reproduction

Run on 2026-12-15 against the tree at `90ce0fb3`, as a vitest test in a
scratch folder that renders `MarkdownEditor` the way
`web/client/src/ui/shared-components.test.tsx:359-380` (`LinkEditor`) does,
with one offered link, `tcw://p.work/2026-10-01-x`:

1. Change the text to `See tcw://x and more` with the caret at 11, just after
   `tcw://x`. The link list opens.
2. Press Enter to choose the offered link.
3. Straight after the key press, with no frame allowed to pass, read the text
   box's value, its selection and the focused element.

**What happens:** the value is `See tcw://p.work/2026-10-01-x and more`, but
the caret is at 38, the end of the text, not at 29 (just after the inserted
link), and the text box is not the focused element.

**What should happen:** at that same moment, the caret is at 29 and the text
box has the focus.

In a browser, the text box is drawn once with the caret at the end before it
jumps back to just after the link.

## Problem

`MarkdownEditor` (`web/client/src/ui/shared-components.tsx:470`) is a
controlled text box: its text is the `value` its parent passes in, and a
change goes out through `onChange` for the parent to store. Choosing a link
calls `insert` (`shared-components.tsx:524-535`), which:

1. builds the new text and calls `onChange(next)`; the parent stores it, and
   React writes it into the text box when it next renders. Writing a text
   box's value puts its caret at the end;
2. asks for the caret to move to just after the link inside
   `window.requestAnimationFrame` (a callback the browser runs just before
   the next screen refresh), focusing the box first.

React renders the new text in the same event, but the caret move waits for
the next refresh. The browser can draw in between, which shows the caret at
the end of the text, and then the caret moves. That is the jump.

`insert` cannot simply set the caret straight away either: at the moment it
runs, the box still holds the old text, and React's later write would put the
caret back at the end.

**Sweep for the same defect.** `grep -rn "requestAnimationFrame\|setSelectionRange"
web/client/src` finds this call and nothing else: no other part of the
client moves a caret or defers a change to the next frame. The other deferred
calls in the client (`window.setTimeout` at `app.tsx:290`, for the toast, and
`reference-input.tsx:100`, to wait for typing to pause before asking for
suggestions) are deliberate delays, not caret moves.

## Goals

- After a link is chosen from the list, the caret sits just after the
  inserted link, and the text box has the focus, before the browser next
  draws.
- A test checks the caret's position and the focus straight after the
  choice, with no frame allowed to pass.

## Non-goals

- What the list offers, its order, how it opens and closes, and which keys or
  clicks choose from it.
- Any other input in the web app.

## Design

The caret is placed in the same update that puts the new text in the box,
after React has written it and before the browser draws.

`insert` stops scheduling a frame callback. It records the caret it wants
(the position just after the inserted link, and the full text it expects the
box to hold) in a ref, a value React keeps between renders without causing
one. A layout effect in `MarkdownEditor`, which React runs after it has
written to the page and before the browser draws, checks that ref after
every render: when a wanted caret is recorded and the box now holds the
expected text, it focuses the box, sets the selection to that position, and
clears the ref.

Checking the text guards against applying the caret to a box whose text the
parent did not take: until the expected text arrives, nothing moves. Every
current parent stores the text synchronously with a React state setter
(`work-forms.tsx:88-91`, `work-forms.tsx:643-650`, `declaration-form.tsx:322-328`,
`content-views.tsx:490-493`), so the expected text arrives in the render the
choice causes. A wanted caret still recorded when the person types again is
dropped, since `onChange` from the box means the text has moved on: the box's
own change handler clears the ref.

The alternative, forcing React to render at once inside `insert` with
`flushSync` and setting the caret straight after, would also work, but React
documents `flushSync` as a last resort that can hurt performance; a layout
effect is the documented place for reading and changing the page before it is
drawn.

## Abstraction litmus test

No operation is added or changed. The change is inside one React component
of the web client.

## Use cases

Page behaviour in the browser, the same in every setup. Checklist: (1)-(3)
looks for, touches and reads nothing beyond what the list already offers;
(4) the same in filesystem and Jira mode (S-3), since the editor edits stage
files in both; (5) assumes a person typing, as the editor does; (6) no
harness involvement (S-2); (7) nothing is written by the change itself;
(8) costs a UC-1 project nothing; (9) no file format or key changes (S-9);
(10) the test covers the editor, which is the one place the defect lives.

## Acceptance criteria

1. With the editor holding `See tcw://x and more`, the caret at 11 and the
   list open, pressing Enter leaves, synchronously after the key event (no
   `requestAnimationFrame` callback run and no timer advanced), the value
   `See tcw://p.work/2026-10-01-x and more`, `selectionStart` and
   `selectionEnd` both 29, and the text box as `document.activeElement`. A
   test in `web/client/src/ui/shared-components.test.tsx` checks this and
   fails on `90ce0fb3`.
2. Choosing the link with the mouse (the option's pointer-down) gives the
   same caret and focus, checked in the same test file.
3. `grep -n "requestAnimationFrame" web/client/src/ui/shared-components.tsx`
   finds nothing.
4. The existing editor tests (`typing tcw:// in the editor offers objects…`,
   `the link list closes when the caret leaves the link…`, `a link typed in
   full ends the line on the first Enter`) still pass.
5. `pnpm test`, `pnpm lint` and `pnpm typecheck` pass, and `pnpm check:build`
   passes with the rebuilt `tcw/serve/dist` committed.

## Risks

- jsdom, the simulated browser the tests run in, does not draw, so the test
  proves the caret is placed before the update ends, not that nothing is
  drawn in between. React's documented order (layout effects run before the
  browser paints) carries the rest; the plan's Verification checks it by eye
  in a real browser.
- A parent that stored the text later (after a request, say) would leave the
  caret where React's write puts it until the text arrived, then move it. No
  parent does that today.

## QA plan (to post)

QA plan

Product change: choosing a link from the editor's `tcw://` list leaves the
caret just after the inserted link, with no visible jump.

Scenario 1. Run `tcw serve` in a project with at least one work item. Open an
item, choose a stage tab and click Create or Edit on its document. Type a
line such as `See  and more`, put the caret between the two spaces and type
`tcw://`. Pick an entry from the list with the arrow keys and Enter. Expected:
the address is inserted where the caret was, the caret is just after it, the
text box still has the focus, and the caret does not flash at the end of the
text first. Typing a character next puts it straight after the address.

Scenario 2. Repeat scenario 1 but click the entry with the mouse. Expected:
the same.

Scenario 3 (unchanged behaviour). Type `tcw://` at the very end of the text
and pick an entry. Expected: the address is inserted and the caret is at the
end, as before.

Environment: any browser; a project kept in files or in Jira (stage files are
editable in both). No accounts needed. A slow machine or a long document
makes the old jump easier to see.

Not tested: what the list offers and its order (unchanged), and other inputs
in the app.
