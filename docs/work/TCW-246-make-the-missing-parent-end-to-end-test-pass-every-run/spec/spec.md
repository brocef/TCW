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
stored. After a save the same happens: `loadRecords` throws (`:1261`), so the
lists are not refreshed and the page says "Saved, but the lists could not be
read again". `refreshConflict` (`:1280`) does not catch it at all.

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
message and no other; its failure sets its own.

**D2. The four record reads are settled one by one.** Each that succeeded is
stored; each that failed leaves what was there before and sets its message.
`data` is still replaced once per round, so an entry's page is read again
once and not twice.

**D3. Suggestions fall back to the project's own entries.** When a suggestion
read fails and its list succeeded, the entries of that list the served
project owns are offered. This is what the list of every item already does
when its read fails.

**D4. Failures are shown above the page, not in place of it.** A notice at the
top of the right-hand pane lists each failure on its own line, with one Retry
that reads everything again, as now. A list's, the board's or the project's
line keeps its text, "Failed to load: <reason>". A suggestion read's line says
"Only this project's own entries are suggested: <reason>", and is shown only
when its list was read: without the list there are no such entries to suggest.
The same reason is shown once. The notice is red when a list, the board or the project failed,
and amber when only suggestions did.

"Select an entry." is not shown when the project or the list of the axis
shown failed, since there is nothing to select from.

**D5. A listed entry's failure is kept with its page**, as an unlisted entry's
and a work item's already are, with its text unchanged ("Failed to load: …").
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

## Abstraction litmus test

No new operation, and none changed. The browser code alone changes; it reads
the same addresses, which both backends serve.

## Use cases

- **UC-6** (a related project not on this machine): the reason for the change.
  The web app meets its first requirement for lists. The page of a single
  entry still answers 503; a separate item is filed, and recorded here as a
  known gap.
- **UC-1**: no change unless a read fails. Nothing to configure.
- **UC-3, UC-4**: a scope that covers a missing project is already answered
  with `unavailable` in the list itself, which is unchanged.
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

## Risks

- A project whose parent is missing shows the amber notice on every page.
  Today it shows a blocking error or nothing, by chance. The notice names what
  is missing and how to add it.
- The notice can appear after the page has been drawn and push it down.
- Tests of TCW-186 and TCW-185 assert the rule D5 replaces; three are changed
  on purpose: a failed entry's error on another entry's page, an entry's and
  the board's failures together, and an entry's error wiped by the board's
  answer (found in implement; the page then said "Select an entry." for an
  entry that was selected and had failed).
