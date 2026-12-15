# Spec — The web app keeps a listed entry's load error on screen after a later read of it succeeds

Written from the newest "Proposed request wording" comment on the ticket
(2026-12-15), which the requester authorised working from.

## Capability changes

None. `tcw.capabilities/web` and its children describe browsing, editing,
themes, suggestions and Jira-owned work; none describes how a failed read is
reported, and the fix restores what a reader already expects (a loaded page
is shown). No taxonomy term changes. `capabilities.yaml` declares empty
lists.

## Reproduction

Run on 2026-12-15 against the tree at `90ce0fb3`, as a vitest test in a
scratch copy of `web/` (`git archive HEAD web package.json vitest.config.ts
tsconfig.json`, this checkout's `node_modules` linked in), using the helpers
of `web/client/src/ui/app.test.tsx` (`serve`, `renderApp`, `term`):

1. The served project's taxonomy list holds two terms, `thing` and `other`;
   both pages answer when read, except that the first read of `thing` made
   after the board has answered fails with HTTP 500, `{"error": "broke"}`.
2. Open `/taxonomy/thing`. The detail pane shows
   `Failed to load: HttpError: broke` and a Retry button.
3. Click the `Other` row; its page is read (successfully). The pane still
   shows `Failed to load: HttpError: broke`.
4. Click the `Thing` row; its page is read again and the read succeeds.

**What happens:** the pane still shows `Failed to load: HttpError: broke`, in
place of Thing's page, which has loaded. The test's assertion that the
"Failed to load" line is gone after step 4 fails.

**What should happen:** after step 4 the line is gone and Thing's page is
shown.

## Problem

The detail pane draws one error line, `loadError`
(`web/client/src/ui/app.tsx:286`), **instead of** the page whenever it is set
(`app.tsx:1597-1611`: `{loadError ? (<>Failed to load: … Retry</>) : editor ? …`).
Two kinds of read write that one value:

- **List reads**, which both set and clear it: `load()` (`app.tsx:428-436`),
  `reloadBoard()` (`app.tsx:440-448`), the project-and-lists effect
  (`app.tsx:450-469`) and the board effect (`app.tsx:470-485`). Each clears
  it on success (`setLoadError("")`, lines 432, 444, 460, 477) and sets it on
  failure (lines 434, 446, 464, 480).
- **The read of one term or capability the list holds**, in the record effect
  (`app.tsx:641-684`), which only ever **sets** it: on failure, when the list
  holds the entry, it stores an empty answer for the page and calls
  `setLoadError(String(error))` (`app.tsx:664-671`). On success it stores the
  page's answer (`app.tsx:651-653`) and leaves `loadError` as it is.

The record effect runs again when `selected` changes (its dependencies,
`app.tsx:684`), so going to another entry and back reads the entry again. If
that read succeeds, the page's answer is stored and would be shown, but the
error line from the earlier failure is still set and is drawn instead. Only a
list read's success clears it: the Retry button (`load()` and `reloadBoard()`,
`app.tsx:1604-1607`), a board reload, or a scope change.

`loadError` is a plain string, so the code cannot tell which read set it. A
successful entry read cannot simply clear it: when a list or board read failed,
that would hide the list's failure, which is the risk the request names.

**The sweep.** Every other place in `web/client/src` that keeps an error from
a read was checked (`grep -rn "\.catch(\|catch (" web/client/src`, tests
excluded): the work item page's answer (`app.tsx:541-587`) and another
project's entry the list does not hold (`app.tsx:672-677`) store the error in the page's own answer
slot, which the next answer replaces (TCW-185 D4); `FileView`
(`work-document-tabs.tsx:337-358`) replaces its one `loaded` value on every
answer; the declaration section (`declaration-form.tsx:56-68`) and the tickets
view (`work-forms.tsx:669-713`) read again only through their Retry, which
clears the error first; the list of every item (`app.tsx:696-713`) keeps no
error. The record effect is the only place with this defect.

## Goals

1. When a term or capability the list holds is read successfully, an error
   line that an earlier failed read **of that same entry** set is cleared,
   and the entry's page is shown.
2. An error line set by a list, board or project read is never cleared by an
   entry's read, successful or not.
3. An error line set by a failed read of one entry is not cleared by a
   successful read of a different entry.

## Non-goals

- Work items' pages, which report failures in their own answer slot.
- Pages of entries the list does not hold (another project's entry shown by
  its full identifier), which report on the page itself.
- The error line's wording, its place, and the Retry button. In particular the
  entry failure's text stays `String(error)` (which reads
  `HttpError: broke`) where the list failures use `errorText(error)` (which
  reads `broke`); evening that out is a wording change.
- Whether an entry's error line should stay on screen while another entry, or
  another axis, is shown. Today it does (step 3 of the Reproduction), and
  Goal 3 keeps that.
- The "stored empty" answer TCW-185 gave a failed listed entry
  (`app.tsx:657-671`) and what the pane shows once a list read clears the
  line; unchanged.

## Design

**D1. The error line remembers which read set it.** `loadError` becomes one
state value holding the message and where it came from:
`{ message, page } | null`, where `page` is the page key (`pageKey(axis,
selected)`, `app.tsx:154`) of the entry whose failed read set it, or `null`
for a list, board or project read. `null` as the whole value means no error.
What is drawn is unchanged: the line shows the message whenever there is one
(`app.tsx:1597-1611` reads `loadError` as a string, which is derived from the
new value).

One value rather than a second "set by" value beside the string, so that the
message and its source always change together, and an update can look at the
current value and decide (a "functional update", which React runs against the
latest state, not the state the callback was created with).

**D2. List reads keep their behavior.** Every list, board and project read
that clears the line today clears the whole value; every one that sets it
sets `{ message, page: null }`. So a list success still clears an entry's
error (as the existing test "a listed term whose read failed is not left
loading once the board answers" requires), and a list failure replaces
whatever was there.

**D3. An entry's successful read clears only its own error.** On success
the record effect, after storing the page's answer, clears the value only if
its `page` equals the page just read; otherwise it leaves it. (Goals 1, 2, 3.)

**D4. An entry's failed read does not replace a list's error.** On failure of
a listed entry the record effect sets `{ message, page }`, unless the value
already holds a list, board or project error (`page` is `null` and a message
is set), which it leaves as it is. A failed entry replaces another entry's
error, as today.

Without D4, an entry that failed while a list error was showing would
overwrite the list's message with its own, and that entry's later success
would then clear the line while the list was still failing, which is the case
the request's constraint forbids. With D4 the list's message stays until a
list read clears or replaces it, and Retry, which reads the lists again,
clears it as today. This is the one change in what is shown beyond the fix:
in that case the line now names the list's failure, not the entry's.

**D5. The stale guard stays.** The success path keeps its `stale` check
(`app.tsx:652`), now guarding both updates, so an answer for a page the
reader has left changes nothing.

No server or API change; the change is in `web/client/src/ui/app.tsx` only,
and the bundle built from it (`tcw/serve/dist`), which CI's `web-build` job
requires to match the source (`.github/workflows/test.yml:85-104`).

## Abstraction litmus test

No operation is added or changed. The change is how the web client keeps one
piece of screen state; it reads the same server endpoints as today, and the
server, the stores and both work backends are untouched.

## Use cases

The change touches one dimension: what the web app shows after a read fails.

- **UC-1 A single project in its own repository**: the served project's terms
  and capabilities, which the list holds, are the main case (the
  Reproduction). The fix costs nothing: no configuration, no extra request.
- **UC-2, UC-3, UC-4, UC-7 (projects with parents or children)**: under a
  scope (`up`, `down`, `all`), the list can hold another project's entries
  (`listed && elsewhere`, `app.tsx:603-611`). Their failure takes the same
  path (`app.tsx:664-671`), and the same rule applies: that entry's later
  success clears its own error. Their effect does not depend on the list data
  (`app.tsx:684`), so such an entry is read again only when it is chosen
  again or the scope changes, as today.
- **UC-6 A related project that is not on this machine**: its entries are not
  listed (a project that cannot be read is named in a notice and "its objects are not listed", `app.tsx:589-595`), so
  this path does not run for them.
- **S-3 Which backend**: taxonomy and capabilities are files in both modes;
  the change behaves the same in a Jira-mode project.
- **S-8 Partial failure**: this is the case being fixed: one read fails, a
  later one succeeds, and the screen now says so.
- **UC-5, UC-8, S-1, S-2, S-4, S-5, S-6, S-7, S-9, S-10, S-11**: not touched.
  The web app is run by a person in a browser; nothing here locates
  projects, reads configuration, changes a file format or involves an agent
  harness.

Checklist: 1 nothing new is located; 2 nothing is written; 3 another
project's listed entry follows the same rule (above); 4 no operation, same in
both backends; 5 a person is present by the nature of the web app; 6 no
harness involved; 7 a stop is what this fixes; 8 no cost to a single
project; 9 no format change; 10 the tests run the served project's case,
which is where the defect was found; the other-project case shares the code
path and is covered by the reasoning above, not a separate test.

## Acceptance criteria

All in `web/client/src/ui/app.test.tsx`, run with `pnpm test`. Each new test
holds the entry's failing read until the board's read has answered, so the
board's success cannot clear the line first and the test does not depend on
timing.

1. **The defect.** The Reproduction as a test: after Thing's second read
   succeeds, no text matching `/Failed to load/` is shown, and Thing's page is
   (its `Edit` button is present). This test fails on `90ce0fb3` at the
   assertion that the line is gone (confirmed in the scratch copy) and passes
   after the fix.
2. **Another entry's success leaves the error.** In the same test, after
   Other's read has answered (step 3), the line `Failed to load: … broke` is
   still shown.
3. **An entry's success leaves the board's error.** The board's read fails
   (`/api/work` answers 500 with `{"error": "board broke"}`) and a listed
   term's read, held until then, succeeds: the line
   `Failed to load: board broke` is still shown afterwards.
4. **An entry's failure leaves the board's error.** The board's read fails,
   then a listed term's read fails with `term broke`: the line shown is
   `Failed to load: board broke`, and no text matching `/term broke/` is
   shown. This test fails on `90ce0fb3` (the term's message replaces the
   board's).
5. **Nothing else changes.** Every existing test in `web/` passes unchanged,
   including "a listed term whose read failed is not left loading once the
   board answers" and "a listed term read again after it failed shows
   loading, not unselected".
6. `pnpm lint` and `pnpm typecheck` exit 0.
7. `pnpm check:build` exits 0 on the committed tree (the bundle in
   `tcw/serve/dist` is rebuilt and committed).
8. The full Python suite passes as CI runs it (bare `pytest`), since
   `tcw/serve/dist` is part of the package.

## Risks

- **Clearing a list's error.** The risk the request names. D3 clears only an
  error whose `page` is the page just read, and D2 and D4 make every list
  error carry `page: null`, so no entry read can clear one. Criteria 3 and 4
  test both directions.
- **A missed call site.** If any list write is left setting a bare string,
  TypeScript rejects it once the state's type changes; the typecheck in
  criterion 6 catches it.
- **The bundle not rebuilt.** CI's `web-build` job fails if `tcw/serve/dist`
  does not match the source; criterion 7.
- **Timing in the tests.** The board and the entry reads race in the app; the
  tests hold the entry's read until the board has answered (Acceptance
  criteria, opening note), which was needed in the scratch reproduction: an
  entry read made before the board answers is made stale by the board's
  answer, and its failure is never shown.

## Notes

- Found by Codex reviewing TCW-185 (the confirmation round on `6b246b13`).
- A prototype of D1-D4 was tried in the scratch copy: the Reproduction test
  and criterion 4's test failed before it and passed after it, every other
  test in `app.test.tsx` passed, and ESLint reported nothing on `app.tsx`.
  It was not applied to this checkout.
