# Spec — Make the missing-parent end-to-end test pass every run

The test is right and the app is wrong. One failed read hides work that other
reads loaded, and which of them wins depends on the order the answers arrive.

## Capability changes

Changed: `tcw.capabilities/web`. Its description gains what the page does when
one of its reads fails. No new or removed capability, and no taxonomy change.

## Reproduction

Run on 2026-12-18 against `1d975b50e` (`main`) and its own built app.

1. **The reported failure.** `web/e2e/missing-parent.spec.ts`, run 10 times:
   3 runs failed, all at line 81. The page snapshot of a failed run shows, in
   the right-hand pane, `Failed to load: 'app' inherits its capabilities from
   project 'core', which is not on this machine…` and Retry, with no form.
   The click on "+ New item" had been made.
2. **A draft is lost.** In a browser, with the two `?scope=up` reads held back:
   open `/work`, click "+ New item", type a title, let the two reads answer.
   The form is gone, replaced by the same error. The title typed is lost.
3. **The project's own entries are not shown.** With a capability `own-cap` in
   `app`, `/capabilities` shows "0 capabilities" and "No capabilities
   entries.". When the board's answer came last, no error was shown either.
   `GET /api/capabilities` answers 200 with `own-cap` in it, and
   `tcw capabilities list` prints it.

## Problem

All lines are in `web/client/src/ui/app.tsx`.

**P1. One slot for every read's failure.** `loadProblem` (`:314`) is set and
cleared by the read of the project and the records (`load`, `:452-460`, and
the effect at `:475-493`), by the board's (`reloadBoard`, `:464-472`, and the
effect at `:494-510`), and set by the read of one listed entry (`:758`). A
success of any list read clears it whole (`:456`, `:468`, `:484`, `:501`). So
when the records' read fails and the board's succeeds, the failure is on
screen only if it answered last. Both start once the project summary has
arrived, so the order varies from run to run: this is the one in three.

**P2. The failure replaces the page.** The right-hand pane draws
`loadError ? (Failed to load…) : editor ? … : workMode …` (`:1801`). Any
failure takes the place of the open form, editor or page, whatever the
failed read was for. A form taken away loses its draft, since the draft is
the form's own state.

**P3. One failed read discards three good ones.** `readRecords` (`:390-427`)
awaits four reads with one `Promise.all`: the taxonomy and capability lists
shown, and the same two with `scope=up` for the suggestions in forms. When a
parent is missing, the `scope=up` reads answer 503
(`tcw/serve/server.py:97`), so the two lists, which answered 200, are never
stored. After a save `loadRecords` throws in the same way (`:1261`), so the
lists would not be refreshed and the page would say "Saved, but the lists could
not be read again". With a missing parent the server refuses such a save
itself, so this needs the suggestions to fail for another reason. `refreshConflict` (`:1280`) does not catch it at all.

The setup is UC-6 of `docs/development/use-cases.md`, whose first requirement
is that "listing, reading and moving its own items, and reading its own
taxonomy and capabilities, still work".

**The sweep.** Every place in `web/client/src` that keeps a read's failure was
looked at (`grep -rn "\.catch(\|catch (\|Promise.all"`, tests left out). A
work item's page (`:640-700`) and an entry the list does not hold (`:762`)
keep their failure in that page's own answer. `FileView`, the declaration
form and the tickets view each keep their own. The list of every item
(`:770-790`) falls back to the rows already shown. The failure of one
**listed** entry goes to the shared slot and has P2's effect on other pages:
TCW-186 left that as it was and named it a non-goal.

## Goals

1. What a read loaded is shown, whatever other reads fail and in whatever
   order they answer.
2. A failed read never removes an open form, editor or page, or its draft.
3. Every failure stays visible, with Retry, until that same read succeeds.
4. `web/e2e/missing-parent.spec.ts` passes every run, with no retry and no
   longer wait.

## Non-goals

- The server's 503 for `scope=up`, and for the page of one entry whose
  inherited content cannot be read. The command line shows such an entry
  marked `partial`; the web answer was chosen in TCW-112 (Design 4.5).
  Changing it is a separate item.
- The end-to-end tests accepting any server on their port (TCW-129).
- Running the end-to-end tests in CI.
- The empty tree's text ("No work entries.") and the header's counts when a
  list failed. The notice above says the list could not be read.
- What is shown while a read is still running.

## Design

**D1. A failure belongs to the read it came from.** The slot becomes one
message for each of six reads: `project`, `board`, `taxonomy`,
`capabilities`, and the two suggestion reads. A read's success clears its own
message and no other; its failure sets its own. A project that keeps no work
has no board read, so its board message is cleared. Retry, and every re-read of
the board, starts the same effect that made the first read, which drops an
answer once a newer read has started. The lists' reads are numbered, the one a
save starts included, and one that a newer read has overtaken is dropped. So an
older answer cannot bring back a failure, or an older scope's lists.

**D2. The four record reads are settled one by one.** Each that succeeded is
stored; each that failed leaves what was there before and sets its message.
`data` is still replaced once per round, so an entry's page is read again
once and not twice.

**D3. Suggestions fall back to the project's own entries.** When a suggestion
read fails, the project's own list (`/api/taxonomy` or `/api/capabilities` with
no scope) is offered instead. It is the list shown when the scope is `own`;
under any other scope it is read for this, since the list shown may hold none
of the project's own entries (a project filter) or may have failed.

**D4. Failures are shown above the page, not in place of it.** A notice at the
top of the right-hand pane lists each failure on its own line, with one Retry
that reads everything again, as now. A list's, the board's or the project's
line keeps its text, "Failed to load: <reason>", and a reason several of them
share is shown once. An axis whose suggestion read failed says "Only this
project's own taxonomy entries are suggested: <reason>", or "own capabilities".
When the project's own list, read in its place, fails too, the line is "Failed
to load: <reason>" instead. The notice is red when anything is unread, and
amber when suggestions are only limited.

"Select an entry." is not shown when the project or the list of the axis
shown failed, since there is nothing to select from.

**D5. A listed entry's failure is kept with its page**, as an unlisted entry's
and a work item's already are, as "Failed to load: <reason>".
It is shown on that entry's page and nowhere else, and is gone once the entry
is read again. This replaces TCW-186's rule that the line stays while another
entry is shown: that rule came from the shared slot, and under D4 it would put
an error that names no entry above a page that loaded. TCW-186's other goals
hold by construction: an entry's read can no longer touch a list's failure.
The entry's failure and a list's are both shown when both happened. A page's
own failure has a Retry beside it that reads that page again.

**D6. After a save**, the message "Saved, but the lists could not be read
again" is shown only when a list failed, not when only suggestions did. The
notice shows either.

**D7. A page already shown stays when a later read of it fails.** The notice
says "This page could not be read again, and shows what was read before:
<reason>", since the page may be out of date, or its item gone. Its Retry then
reads the page again too. A form over an
item's page is drawn only while the item is known, so dropping the item closed
the form. TCW-185 recorded the old behavior in a test while rewriting this
code; it was not chosen there for a reason of its own.

**D8. The properties form saves against the item it opened with.** D7 lets an
item be read again under its open form. The form took its draft once, but
compared it on saving with the item as last read, and sent that reading's
values as the expected ones. Another writer's change then went back as the
form's own, and the server's check for a changed property could not see it. The
form keeps the item it opened with for both. The same could happen before this
change, when the reread after a comment succeeded under an open form.

## Abstraction litmus test

No new operation, and none changed. The browser code alone changes; it reads
the same addresses, which both backends serve.

## Use cases

- **UC-6** (a related project not on this machine): the reason for the change.
  The web app meets its first requirement for lists. The page of a single
  entry still answers 503; a separate item is filed, and recorded here as a
  known gap.
- **UC-1**: no change unless a read fails. Nothing to configure.
- **UC-3, UC-4**: a scope that covers a missing project is answered with
  `unavailable` in the list itself, which is unchanged, unless the missing
  project is the served project's own parent: the server then answers 503 for
  the taxonomy and capability lists under every scope but `own`, and the page
  says so. Work items are listed under every scope. That is a separate item (TCW-248),
  and a known gap of UC-6.
- **UC-5, S-3**: in Jira mode the board read can fail while the records
  succeed (Jira unreachable and no fallback). The Taxonomy and Capabilities
  pages now stay usable under the notice.
- **S-8**: retry repeats reads only.
- Checklist: 1, 2, 5, 6, 9 do not apply (nothing is located, written, or
  stored). 3, 4, 7 and 8 are answered above. 10: the end-to-end test uses a
  real project with a missing parent.

## Acceptance criteria

Component tests (`web/client/src/ui/app.test.tsx`) unless said otherwise.
"Missing parent" means both `scope=up` reads answer 503 and everything else
answers.

1. Missing parent, the suggestion reads answering **after** "+ New item" was
   clicked and a title typed: the form is open and holds the title, and the
   notice is shown.
2. Missing parent, whichever of the board and the suggestion reads answers
   last: the notice is shown.
3. Missing parent: the project's own capability is in the tree on
   `/capabilities`, and its own term on `/taxonomy`.
4. The taxonomy list fails and the capability list succeeds: the capability
   list is shown, with "Failed to load: <the taxonomy's reason>".
5. Missing parent: a form that suggests capabilities offers the project's own.
6. Missing parent, after a successful save of a capability: the tree shows the
   new name, and no "lists could not be read again" message appears.
7. The board fails on `/taxonomy/thing`: Thing's page and "Failed to load:
   board broke" are both shown.
8. Retry, when the reads now succeed, removes the notice and keeps an open
   form and its draft.
9. A listed entry whose read failed shows its failure on its own page; another
   entry's page does not show it; going back reads it again. With the board
   failing too, both failures are shown.
10. `web/e2e/missing-parent.spec.ts`, with a capability of the project's own
    added to its fixture and a test that the tree shows it, passes 20 runs out
    of 20. A test there also holds the suggestion reads until a title is
    typed, so that the order that failed is always tried.
11. `pnpm test`, `pnpm lint`, `pnpm typecheck`, `pnpm check:build` and CI's
    `pytest` pass.
12. An item's page, and a form over it with what was typed, stay when a later
    read of the item fails, with a line above saying that the page shows what
    was read before, and why; Retry reads the item again. A term's page stays likewise.
13. After the board failed and the project stops keeping work, Retry removes
    the board's failure.
14. With two Retries, an older failure that answers last is not shown.
15. Criterion 5 holds when the list shown has none of the project's own
    entries.
16. A properties form whose item was read again since it opened sends only what
    its user changed, with the values it opened with as the expected ones
    (`work-forms.test.tsx`).
17. A list read that a save started, and a scope change has overtaken, changes
    nothing when it answers: no failure, no list, no message.
18. The notice speaks only of the axis whose suggestions are limited, is amber
    when nothing is unread and red otherwise, and says "Failed to load" when
    the project's own list cannot be read either.

## Risks

- A project whose parent is missing shows the amber notice on every page.
  Today it shows a blocking error or nothing, by chance. The notice names what
  is missing and how to add it.
- The notice can appear after the page has been drawn and push it down.
- Tests of TCW-186 and TCW-185 assert the rules D5 and D7 replace; four are
  changed on purpose: a failed reread replacing an item's page, a failed entry's error on another entry's page, an entry's and
  the board's failures together, and an entry's error wiped by the board's
  answer (found in implement; the page then said "Select an entry." for an
  entry that was selected and had failed).

## Notes

Two reviewers read the change on 2026-12-18, before the first implement round
was written, and each recommended a rejection. From the first come D7, the read
of the own list in D3, the UC-3 and UC-4 line, and criteria 12 to 15; from the
second D8, the numbering in D1, the wording of D4 and D7, and criteria 16 to
18.
