# Spec — The web app's browser back and forward buttons leave the file stage selection in place

Written from the "Proposed request wording" comment on the ticket
(2026-12-15), which the requester authorised working from.

## Capability changes

None. `tcw.capabilities/web` already promises "deep links and browser
history"; nothing in it or its children describes which stage tab an item's
page opens on. The fix makes Back and Forward match the in-app links, which
is what a reader of that record already expects. No taxonomy term changes.
`capabilities.yaml` declares empty lists.

## Reproduction

Run on 2026-12-15 against the tree at `90ce0fb3`, as a vitest test in a
scratch folder using the helpers of `web/client/src/ui/app.test.tsx`
(`fakeFetch`, `workDetail`, a memory router with entries `/work` and
`/work/2026-10-01-a`, starting on the item), plus a "Browser forward" button
that calls `navigate(1)`:

1. On item `2026-10-01-a` (its stage is `ask`), choose the **Lessons** tab,
   click **Create**, then **Cancel** in the editor. The page comes back on the
   Lessons tab, as intended (TCW-110, commit `f6243835`).
2. Click the browser's Back: the page moves to `/work`.
3. Click the browser's Forward: the page moves back to `/work/2026-10-01-a`.

**What happens:** the item's page opens with the **Lessons** tab selected
(`aria-selected="true"`) and the **Ask** tab not selected.

**What should happen:** it opens on the **Ask** tab, the item's own stage, as
it does when the item is reached by clicking its row or a link in the app.

## Problem

The page remembers the stage of the file last opened in the editor, in
`fileStage` (`web/client/src/ui/app.tsx:735-738`), set when a file is opened
or started (`app.tsx:1215`, `app.tsx:1247`). The item's page is told to open
on that stage when it is the same item's (`app.tsx:1709-1712`); otherwise it
opens on the item's stage (`web/client/src/ui/work-views.tsx:372`).

There are two ways off a page, and only one forgets the remembered stage:

- `navigateTo`, used by every in-app link and row, calls `setFileStage(null)`
  first (`app.tsx:750`).
- A move from browser history (Back, Forward, or a held move let through) is
  adopted while rendering (`app.tsx:520-536`). It clears the problem line, the
  open editor, the work mode and the unsaved flag, and sets the new axis and
  key, but never clears `fileStage`.

So after Back or Forward leaves an item whose file was edited, the memory
survives; when history later returns to that same item, the page opens on the
edited file's tab rather than the item's own stage.

The request's original wording ("the page reached can show a stage that
belongs to the item left") overstates it: the memory is tied to its item's
folder (`app.tsx:1710`), so a different item's page is never affected. The
case that is wrong is returning to the same item. The proposed request
wording already says this.

**Sweep for the same defect.** The other state `navigateTo` clears and the
history path does not is `errors` and `conflict` (`app.tsx:755-756`). The
request puts every other piece of state out of scope; this spec leaves them
alone and records them under Notes. No other place in `web/client/src` keeps
state per page and is cleared on only one of the two paths
(`grep -n "setFileStage\|navigateTo\|shownPath" web/client/src/ui/*.tsx`).

## Goals

- A move from browser history to a different page forgets the remembered
  stage, exactly as `navigateTo` does.
- A test shows an item's page opening on its own stage after Back and Forward
  that follow an edit of another stage's file.

## Non-goals

- Changing which tab the page opens on straight after closing the editor
  (`coming back from a stage file's editor shows that stage's tab`,
  `app.test.tsx:343`, keeps passing).
- Keeping the chosen tab in the address so that history restores it.
- Clearing `errors`, `conflict` or anything else on a history move.

## Design

In the block that adopts a path from history (`app.tsx:520-536`), the branch
that runs when the route names a different page (`route.axis !== axis ||
route.key !== selected`) also clears the remembered stage, beside the state
it already clears.

That branch runs during rendering, near the top of `App`, while `fileStage`
is declared about two hundred lines further down (`app.tsx:735`). A `const`
used before its declaration line throws, so the `fileStage` state
declaration moves up to sit before the adopting block. Moving a `useState`
call keeps the hooks' order fixed from render to render, which is all React
requires; it changes no behaviour by itself.

A history move that stays on the same page (the branch's condition is
false) keeps the memory, as it keeps everything else today.

## Abstraction litmus test

No operation is added or changed. The change is to page state in the web
client; no backend, store or server operation is touched.

## Use cases

The web app serves one project, whatever its setup, and this is page state in
the browser, so the setups behave the same. Checklist: (1) looks for nothing;
(2) touches nothing on disk; (3) reads no other project; (4) the same in
filesystem and Jira mode (S-3), since the remembered stage is a stage-file
tab, editable in both; (5) assumes a person at a browser, as the whole web app
does; (6) no harness involvement (S-2); (7) nothing is written, so nothing can
stop halfway; (8) costs a UC-1 project nothing; (9) no file format or key
changes (S-9); (10) the test covers the one setup that matters, a browser
history with the item in it.

## Acceptance criteria

1. With history `/work` then `/work/<item>` and the page on the item: after
   opening another stage's file in the editor and cancelling, then Back to
   `/work` and Forward to `/work/<item>`, the item's own stage tab has
   `aria-selected="true"` and the edited stage's tab does not. A test in
   `web/client/src/ui/app.test.tsx` checks this, and fails on `90ce0fb3`.
2. The existing test `coming back from a stage file's editor shows that
   stage's tab` still passes.
3. `pnpm test`, `pnpm lint` and `pnpm typecheck` pass.
4. `pnpm check:build` passes: the committed build under `tcw/serve/dist` is
   the build of the changed source.

## Risks

- Moving the state declaration could break a reference that relied on its
  old position. Every use of `fileStage` and `setFileStage` is after line 735
  except the new one, so moving it earlier only widens where it is visible.
- TCW-186 edits `app.tsx` at the same time (its plan cites lines 589-700 and
  1597-1611). This change touches lines 520-536 and 735-738; the two do not
  overlap, but whichever lands second rebuilds `tcw/serve/dist`, whose bundle
  name changes with every build.

## Notes

- `errors` and `conflict` are cleared by `navigateTo` and not by a history
  move. Neither is shown on a page that a history move leads to today in any
  way the request names, and the request rules them out; a separate item can
  take them up if they prove visible.

## QA plan (to post)

QA plan

Product change: moving between pages with the browser's Back and Forward
buttons opens an item's page on the item's own stage tab, as the app's own
links do.

Scenario 1. Run `tcw serve` in a filesystem-mode project with at least one
work item. Open the work board, then click an item. On its page, choose a
stage tab other than the item's current stage and click Create (or Edit on an
existing document), then Cancel. Expected: the page returns on the tab just
used (unchanged behaviour). Press the browser's Back button, then Forward.
Expected: the item's page opens on the tab of its own current stage, not on
the tab of the file just edited.

Scenario 2 (unchanged behaviour). Repeat the edit and Cancel from scenario 1,
then click another item's row and click the first item's row again. Expected:
the first item opens on its own stage's tab, as before.

Environment: any browser, a project kept in files (Jira mode behaves the same
for stage files and needs no separate run). No accounts needed.

Not tested: which tab history restores when the page never left the item
(nothing changes there), and the browser's Back while the editor holds unsaved
text (the existing "leave without saving?" question is unchanged).
