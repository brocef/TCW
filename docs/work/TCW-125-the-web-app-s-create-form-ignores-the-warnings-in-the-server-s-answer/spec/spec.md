# Spec — The web app's create form ignores the warnings in the server's answer

Written from the "Proposed request wording" comment on the ticket
(2026-12-15), which the requester authorised working from.

## Capability changes

None. `tcw.capabilities/web/editing` already says "Its blocked-by field may
name an item of any project, and a value the backend records rather than
links comes back with a warning." The create form breaks that promise today;
the fix makes the record true again rather than changing it. No taxonomy term
changes. `capabilities.yaml` declares empty lists.

## Reproduction

Run on 2026-12-15 against the tree at `90ce0fb3`, as a vitest test in a
scratch folder using the helpers of `web/client/src/ui/app.test.tsx`
(`fakeFetch`, `project`, `workItem`, `workDetail`, a memory router at
`/work`):

1. The server's answer to `POST /api/work` is HTTP 201 with
   `{"full-id": "p.work/2026-10-02-new", "warnings": ["parent q.work/X: Jira
   shows no link"]}`.
2. Click **+ New item**, type the title `New`, click **Save**.
3. Wait for the page to move to `/work/2026-10-02-new` and the item's stage
   tabs to appear.

**What happens:** no text from the warning appears anywhere on the page; only
the toast "Created p.work/2026-10-02-new" is shown.

**What should happen:** the warning is shown on the new item's page.

## Problem

The server's create handler (`tcw/serve/work.py:651-699`) gathers two kinds
of warning and returns them as the answer's `warnings` when there are any
(`work.py:696-699`):

- a parent or blocker named by another project's full identifier, which the
  page cannot check (`checked_reference`, `work.py:528-541`, called from
  `references`, `work.py:544-561`). This happens in both filesystem and Jira
  mode;
- lines the backend reports while making the item that name a parent or a
  blocker, such as Jira recording a cross-site parent in the item's state file
  and showing no link for it (`reported`, `work.py:564-589`; TCW-114
  acceptance criterion 7).

Each is either a plain string or a finding,
`{"severity", "where", "message"}`.

The new-item form (`web/client/src/ui/work-forms.tsx:488-505`) declares
`warnings` in the answer's type but never reads it: on success it calls
`onCreated(folder, "Created <full id>")` and nothing else. `onCreated`'s type
(`work-forms.tsx:442`) has no place for warnings. The app's handler
(`web/client/src/ui/app.tsx:1652-1659`) shows the message as a toast and
moves to the new item.

The app already shows an answer's warnings after every other save:
`showSaveResult` (`app.tsx:292-302`) turns them into lines with `findingLines`
(`web/client/src/model/api.ts:111-121`, which handles both strings and
findings), stores them in `warnings`, and adds their count to the toast; the
amber "Saved with validation issues" box above the page lists them
(`app.tsx:1583-1596`). Editing an item's properties sends the same kind of
cross-project note through that path (`work.py:631`, shown by `workSaved`,
`app.tsx:1171-1183`). Only the create path bypasses it.

Moving to the new item does not clear `warnings`: `navigateTo`
(`app.tsx:744-760`) clears the problem line, editor, errors and conflict but
not `warnings`, which only `showSaveResult` and `enterWorkMode`
(`app.tsx:1189`) set. So warnings set before the move are still shown on
the new item's page.

**Sweep for the same defect.** Every write the client makes
(`grep -n "requestJson" web/client/src/ui/*.tsx`) and what it does with the
answer:

- file save (`work-forms.tsx:97`), properties save (`work-forms.tsx:209`),
  comment (`work-forms.tsx:345`), declaration save (`declaration-form.tsx:200`,
  `declaration-form.tsx:294`), taxonomy and capability create and save
  (`app.tsx:1064`, `app.tsx:1105`): all pass the whole answer to
  `showSaveResult`, so their warnings are shown;
- new stage file (`app.tsx:1222`): its answer carries no `warnings`
  (it returns a path and a template);
- ticket adopt (`work-forms.tsx:681`): its answer carries no `warnings`
  (`work.py:719` returns `full-id`, `code` and `problem`), and its `problem`
  is shown (`app.tsx:1665-1674`);
- `/api/resolve` calls (`shared-components.tsx:131`, `work-views.tsx:79`) are
  reads, not saves.

The create form is the only write whose warnings are dropped.

## Goals

- After a successful create, every warning in the answer is shown, in the
  same box and with the same toast count as after any other save, on the new
  item's page.
- A create whose answer has no warnings looks as it does today.

## Non-goals

- Which warnings the server produces, or their wording.
- The notes the Parent and Blocked by fields show while the form is filled in.
- The properties form, which already shows its warnings (see Problem).
- The box's heading, "Saved with validation issues", which every save shares.

## Design

The form hands the server's answer to the app along with the folder and the
message: `onCreated` gains a third parameter, the answer's data. The app's
handler for it passes the message and the answer to `showSaveResult` in place
of `showToast`, before it moves to the new item. `showSaveResult` already
turns the answer's `warnings` into lines, stores them, and puts their count
in the toast; since the move to the item does not clear them, they are shown
on the new item's page.

With no warnings, `showSaveResult` shows exactly the message, as `showToast`
does today, and stores an empty list, which hides the box.

Showing the warnings as the other saves do means the toast reads, for one
warning, "Created p.work/<folder> with 1 validation issue", and the box is
headed "Saved with validation issues", as after a properties save carrying
the same note today. The request asks for the existing display, marked as an
assumption; a heading of its own for create would be a new kind of message
and is out of scope.

## Abstraction litmus test

No operation is added or changed. The server already returns the warnings;
the change is in how the web client passes and shows them.

## Use cases

- **S-3 (which backend keeps the work):** in Jira mode, a parent or blocker
  in another project that Jira cannot link is recorded in the item's folder,
  and S-3 requires that "the command says that Jira shows no link for it".
  The web app's create breaks that requirement today; the fix meets it. In
  filesystem mode, the warning that another project's item is not checked is
  shown the same way.
- **UC-3, UC-4, UC-5 (several projects):** the warnings arise only when a
  parent or blocker names another project's item, which these setups do;
  they now see the warning.

Checklist: (1) looks for nothing new; (2) writes nothing new, and the create
itself is unchanged; (3) reads no other project; (4) passes the abstraction
test and behaves the same in both backends (S-3); (5) assumes a person at the
page, as the form does; (6) no harness involvement (S-2); (7) if the create
fails nothing changes, and a create that succeeds with warnings now says so,
which is the half-finished case S-8 asks to be reported; (8) costs a UC-1
project nothing (it has no other project to name); (9) no file format or key
changes (S-9); (10) the test uses an answer carrying both shapes of warning,
which is what a multi-project setup sends.

## Acceptance criteria

1. In `web/client/src/ui/app.test.tsx`: when `POST /api/work` answers 201
   with `"full-id": "p.work/2026-10-02-new"` and `warnings` holding one
   string and one finding (`{"severity": "warning", "where": "parent",
   "message": "…"}`), after **+ New item**, a title and **Save**, the page
   moves to `/work/2026-10-02-new` and an alert containing "Saved with
   validation issues" lists both lines (the finding as `warning: parent: …`).
   The test fails on `90ce0fb3`.
2. In the same file, the existing test `a saved new item opens its page
   without asking about unsaved changes` still passes, and with no
   `warnings` in the answer no "Saved with validation issues" alert is shown.
3. In `web/client/src/ui/work-forms.test.tsx`, `onCreated` is called with the
   folder, `Created <full id>` and the answer's data (the existing assertion
   at `work-forms.test.tsx:277-280` is updated to expect the third argument).
4. `pnpm test`, `pnpm lint` and `pnpm typecheck` pass, and `pnpm check:build`
   passes with the rebuilt `tcw/serve/dist` committed.

## Risks

- A later change that made `navigateTo` clear `warnings` would hide them
  again. The acceptance test checks them on the new item's page, after the
  move, so it would catch that.
- TCW-186 edits `app.tsx` at the same time, near the error line beside the
  warnings box (its plan cites `app.tsx:1597-1611`) and the record effects
  (`app.tsx:589-700`). This change touches `app.tsx:1652-1659` only, plus the
  test file; whichever lands second rebuilds `tcw/serve/dist`.

## QA plan (to post)

QA plan

Product change: after creating a work item in the web app, any warning the
server returned is shown on the new item's page.

Scenario 1 (filesystem mode). In a project kept in files that has a parent or
child project on this machine, run `tcw serve`, click **+ New item**, give a
title, and in **Parent** enter the full identifier of an item in the other
project (for example `other.work/2026-01-01-x`). Click **Save**. Expected: the
app opens the new item's page; a toast says "Created <id> with 2 validation
issues"; an amber box headed "Saved with validation issues" lists a line
saying the parent is in another project, which this page does not check, and
a "not nested" line (the new item's folder is not under the parent's).

Scenario 2 (Jira mode). In a Jira-mode project, create an item whose parent
or blocker is in a project kept in files, or a ticket on another Jira site.
Expected: as scenario 1, with the box's line saying that Jira shows no link
for it.

Scenario 3 (unchanged behaviour). Create an item with no parent or blocker.
Expected: the toast reads "Created <id>" and no amber box appears.

Environment: scenario 1 needs two filesystem-mode projects related as parent
and child on one machine. Scenario 2 needs a Jira-mode project with working
credentials and either a filesystem project to name or a second Jira site.

Not tested: the notes shown beside the Parent and Blocked by fields while the
form is filled in (unchanged), and the properties form (it already shows these
warnings).
