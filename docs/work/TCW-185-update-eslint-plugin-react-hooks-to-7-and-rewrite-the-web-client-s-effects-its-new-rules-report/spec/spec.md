# Spec — Update eslint-plugin-react-hooks to 7 and rewrite the web client's effects its new rules report

## Capability changes

None. Every capability the web viewer offers (browsing, reading and editing
items, terms and capabilities) keeps its behavior; what changes is when the
viewer's own state is reset, which no capability record describes.
`capabilities.yaml` declares nothing.

## Problem

With `eslint-plugin-react-hooks` 7.1.1 installed and `eslint.config.mjs`
unchanged (it spreads `reactHooks.configs.recommended.rules`), `pnpm lint`
reports 13 errors from two rules version 7 adds to its recommended set.

### `react-hooks/refs` — reading a ref while rendering (2)

- `web/client/src/ui/app.tsx:140` holds the route the page first loaded with in
  `useRef(parsePath(location.pathname)).current`, and lines 145-146 read it
  while rendering to seed `axis` and `selected`. A ref's `.current` is not
  something React tracks, so reading it during render is what the rule forbids.

### `react-hooks/set-state-in-effect` — state set synchronously in an effect (11)

The rule reports any call, in an effect's own body, to a state setter or to a
component function that calls one anywhere inside it. It does not model
`await`, so a setter after an `await` still counts (verified in the plugin's
`validateNoSetStateInEffects` and `getSetStateCall`, which scan every block of
the called function).

| #   | Place                                               | What the effect does today                                                                                                                                                                                                                                                                                                     |
| --- | --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| E1  | `app.tsx:384-386`                                   | `void load()`; `load` (`app.tsx:362-370`) awaits the project and the records, then sets them. No stale guard: a scope change during a read lets the older answer overwrite the newer one.                                                                                                                                      |
| E2  | `app.tsx:387-389`                                   | `void reloadBoard()`; `reloadBoard` (`app.tsx:374-382`) awaits the board, then sets it. Same missing stale guard.                                                                                                                                                                                                              |
| E3  | `app.tsx:406-422`                                   | Syncs `axis` and `selected` from `location.pathname` after a browser back or forward. When there is unsaved work it calls `confirmLeave()` and, on refusal, `navigate(..., { replace: true })`, which overwrites the history entry the user went back to instead of undoing the move. Otherwise it resets the page's state.    |
| E4  | `app.tsx:427-476`                                   | Reads the selected work item. Clears `workDetail` and `detailError` when there is no selection, and sets `loadingDetail` and clears `detailError` before each read.                                                                                                                                                            |
| E5  | `app.tsx:502-540`                                   | Reads the selected term or capability. Clears `detail` (and `detailError`) when the axis is `work` or the list no longer holds the selection, and sets `loadingDetail` and clears `detailError` before each read.                                                                                                              |
| E6  | `app.tsx:752-772`                                   | Expands every parent row of the tree the first time it appears, recording it in `seenPaths` so a later collapse sticks. The rows are drawn collapsed for one frame before the effect expands them.                                                                                                                             |
| E7  | `declaration-form.tsx:54-63` (`DeclarationSection`) | Clears `error` before reading the declaration. The section is not remounted when `folder` changes, so the previous item's declaration stays on screen until the new one arrives.                                                                                                                                               |
| E8  | `reference-input.tsx:94-113`                        | Clears the remote suggestions when the field stops searching.                                                                                                                                                                                                                                                                  |
| E9  | `work-document-tabs.tsx:43`                         | Resets the selected tab when `detail.folder` changes. Dead code: the only render site, `work-views.tsx:368-369`, already keys `WorkDocumentTabs` on `detail.folder`, so a new folder remounts it with the right tab. **This corrects the request**, which said the tabs draw the previous item's tab for a frame; they do not. |
| E10 | `work-document-tabs.tsx:335-353` (`FileView`)       | Clears `loaded` before reading a file. `FileView` is not remounted when its `file` changes (`work-document-tabs.tsx:311` shows a different round's file in the same element), so the previous file's text is drawn for a frame.                                                                                                |
| E11 | `work-forms.tsx:669-678` (`TicketsView`)            | Clears `error` before reading the tickets. Only Retry (`work-forms.tsx:712`) changes `attempt`.                                                                                                                                                                                                                                |

## Goals

1. `eslint-plugin-react-hooks` at 7.1.1, its recommended rules on as shipped,
   and `pnpm lint` clean, with no disable comment for either new rule.
2. Each of the 13 places rewritten to a pattern the React documentation
   recommends, keeping today's visible behavior except where the table above
   names a defect, and fixing those defects: E1 and E2's missing stale guard,
   E3's overwritten history entry, E6's collapsed frame, E7's and E10's
   previous content.
3. The committed bundle in `tcw/serve/dist` rebuilt to match.

## Non-goals

- TCW-122 (back and forward leave the file stage selection in place), TCW-123,
  and the other filed web app bugs, even where they touch the same lines.
- TCW-42 (`pnpm prettify:check` fails on main).
- Turning on the React Compiler, or any rule outside these two.
- Restructuring `app.tsx` beyond the 13 places, such as making the URL the only
  source of `axis` and `selected`.

## Design

One pattern carries most of the change: **an answer is stored with the key of
the page or request it belongs to, and what is shown is worked out during
render by comparing that key with the current one.** State is set only in a
fetch's callbacks or in event handlers, which the rule allows, and an answer
for a page no longer shown can never be drawn.

**D1 (refs).** Drop the `initialRoute` ref. Seed `axis` and `selected` with
lazy initializers: `useState(() => parsePath(location.pathname).axis)` and
likewise for `key`.

**D2 (E1, E2).** Split each loader into a part that reads and returns data
without setting state (`readProject`, `readRecords`, `readBoard`) and a part
that applies an answer (`applyProject`, `applyRecords`, `applyBoard`). The two
effects call the readers and apply the answers in `.then` and `.catch`
callbacks, guarded by a `stale` flag that the cleanup sets, so a superseded
read is dropped. `load` and `reloadBoard` stay as the composition of the two
halves for their event-handler callers (`app.tsx:986, 1005, 1043, 1323, 1470,
1471, 1521, 1533`), unchanged in behavior. The project is still applied before
the records are read, as today.

**D3 (E3).** Two parts:

1. _Refusing a back or forward with unsaved work_ moves to react-router's
   `useBlocker`, which blocks a navigation before it happens. The blocker
   blocks only when there is unsaved work, the navigation is a `POP` (the
   browser's back or forward; `navigateTo` already asks before its own
   pushes), and the path changes. An effect on `blocker.state === "blocked"`
   asks `confirmLeave()` and calls `blocker.proceed()` or `blocker.reset()`;
   neither is a state setter. A refusal now leaves history as it was.
2. _Adopting a new path_ moves into render: a `shownPath` state remembers the
   path last adopted; when `location.pathname` differs, render sets
   `shownPath` and, when the route differs from `axis` and `selected`, makes
   the same resets the effect makes today. A path `navigateTo` itself pushed
   already matches `axis` and `selected`, so only `shownPath` moves.

`useBlocker` needs a data router. `main.tsx:8` already uses
`createBrowserRouter`; the tests in `app.test.tsx` that render `MemoryRouter`
(`renderApp` at line 41, and the test at line 1167) move to
`createMemoryRouter` with `RouterProvider`, keeping their entries.

**D4 (E4, E5).** Replace `workDetail`, `detail`, `detailError` and
`loadingDetail` as stored state with keyed answers:

- `detailPage` is the key of the page being read, worked out during render:
  for `work`, `selected` when it is set; for the other axes, `axis` and
  `selected` when the list holds the selection or it is another project's
  (`listed || elsewhere`, as today); otherwise none.
- `workAnswer` and `recordAnswer` hold `{ page, detail }`; `workDetail` and
  `detail` are the stored detail when its `page` equals `detailPage`, and
  `null` otherwise.
- `detailFailure` holds `{ page, message }`; `detailError` is its message when
  its `page` equals `detailPage`, and `""` otherwise.
- `loadingDetail` is `detailPage` set, with no detail and no error shown.

The effects read only when `detailPage` is set, and set the answer or the
failure in their callbacks, keeping the stale guard. A work item's answer is
stored under the key `selected` takes after it (`app.tsx:455-462` replaces a
Jira key with the folder), so the page does not reread. The explicit
`setDetail(null)` and `setWorkDetail(null)` calls in `navigateTo`
(`app.tsx:619-622`) and in the path adoption go, since the comparison does
their job. One visible difference: rereading the same page after a save keeps
an earlier error shown until the new answer arrives, rather than clearing it
first.

**D5 (E6).** Work out the parent paths not yet seen during render (memoized
on the tree), and when there are any, set `seenPaths` and `expanded` during
render, conditionally, so the tree is never drawn with them collapsed. The
condition is false on the next render, so it settles.

**D6 (E7).** `DeclarationSection` stores `{ url, found }` and
`{ url, attempt, message }`. `found` is shown only when its `url` is the
current one, so another item's declaration is never shown; the error only when
both its `url` and `attempt` are current, so Retry hides it as today. A reread
after a save keeps the found declaration on screen, as today.

**D7 (E8).** The effect stops clearing; the field shows the remote suggestions
only while it is searching, and none otherwise. When a search resumes, options
from an earlier search can show, filtered against the new text as today's
results already are between keystrokes, until the new answer arrives.

**D8 (E9).** Delete the effect.

**D9 (E10).** `FileView` stores its answer with the key `path`, `revision` and
`attempt`, and shows it only when the key is current; otherwise it shows
`Loading <path>...`, as it does today on a first read and on Retry.

**D10 (E11).** `TicketsView` stores its error with the `attempt` it came from,
and shows it only for the current one. The ticket list is kept across Retry,
as today.

## Abstraction litmus test

No new operation, and no change to an existing one. The change is inside the
browser client; the server's API and every backend are untouched.

## Use cases

None changes. The web viewer behaves the same whatever the setup (UC-1 to
UC-8), whatever backend keeps the work (S-3), and whatever harness (S-2); none
of the checklist's ten questions reaches code in the browser's state handling.
No file format or key changes (S-9).

## Acceptance criteria

1. `package.json` pins `eslint-plugin-react-hooks` at `7.1.1`, and
   `eslint.config.mjs` still spreads `reactHooks.configs.recommended.rules`
   with no override of `react-hooks/set-state-in-effect`,
   `react-hooks/refs` or `react-hooks/set-state-in-render`.
2. `pnpm lint` exits 0.
3. `git grep -nE "eslint-disable.*react-hooks/(set-state-in-effect|refs|set-state-in-render)" web`
   prints nothing.
4. `pnpm exec tsc --noEmit` exits 0, and `pnpm test` passes every existing test.
5. New vitest tests, each failing before the change and passing after:
    1. `FileView` given a new `file`: the first render after the change shows
       `Loading <new path>...`, never the previous file's text.
    2. `DeclarationSection` given a new `folder`, with the new read pending:
       the previous folder's declaration is not shown.
    3. App with an unsaved comment, Browser back, confirm refused: the path is
       unchanged, the comment text kept, and a second Browser back asks again.
    4. App with an unsaved comment, Browser back, confirm accepted: the path is
       the previous entry's.
    5. App, a scope change while the first records read is pending, the first
       read answering last: the lists show the second read's answer.
6. `pnpm check:build` exits 0 on the committed tree.
7. CI's `pytest` and `web-build` jobs pass on the pull request.

### Coverage

| Design | Criteria                                                                                                            |
| ------ | ------------------------------------------------------------------------------------------------------------------- |
| D1     | 2, 3 (lint); 4 (existing route tests, e.g. `app.test.tsx` "a capability's error does not follow back to the board") |
| D2     | 2, 3; 5.5                                                                                                           |
| D3     | 2, 3; 5.3, 5.4                                                                                                      |
| D4     | 2, 3; 4 (existing detail and error tests in `app.test.tsx`)                                                         |
| D5     | 2, 3; 4 (existing tree tests)                                                                                       |
| D6     | 2, 3; 5.2                                                                                                           |
| D7     | 2, 3; 4 (`reference-input.test.tsx`)                                                                                |
| D8     | 2, 3; 4 (`work-document-tabs.test.tsx`)                                                                             |
| D9     | 2, 3; 5.1                                                                                                           |
| D10    | 2, 3; 4 (`work-forms.test.tsx`)                                                                                     |

## Risks

- **D3 is the largest change in behavior.** `useBlocker` on a `POP` holds the
  navigation while the confirm is open; if the test harness's memory router
  and the browser router differ there, the vitest tests can pass while the
  browser misbehaves. Check by hand in the built viewer: unsaved comment,
  browser back, refuse and accept.
- **D4 touches every path that shows a detail pane.** A wrong key shows
  "Loading..." forever or an empty pane. The existing app tests exercise
  selection, Jira-key replacement, errors and back navigation; they must all
  pass unchanged.
- **D5 sets state during render.** It must be conditional and settle in one
  extra render, or React reports too many re-renders.
- The rule's treatment of `await` (above) means a later edit that calls a
  state-setting async function from an effect body is reported again; D2's
  split into reader and applier is the shape to follow.
