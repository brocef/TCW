---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed.** A separate read-only `adversarial-code-reviewer` agent
reviewed the combined change of TCW-206, TCW-219 and TCW-220
(`4d0d4ca54..2fd9f4c97`). Its verdict: DONE, with one note on this item. The
session that wrote the code checked each criterion again below.

## Checks run

Run just now, from the worktree with its virtual environment active, at
commit `256c2c605` (the whole change, the review fixes included):

- `pytest` (bare, as CI runs it): 10003 passed, 139 skipped, exit 0, in 20
  minutes 6 seconds.
- `pnpm test`: 19 files, 328 tests passed; `pnpm typecheck` exit 0;
  `pnpm lint` exit 0; `pnpm check:build` exit 0.

`documentation-sync` was invoked over the whole change: `docs/guide/web-viewer.md`,
`docs/changelogs/upcoming/<folder>.md` and
`docs/release-notes/upcoming/<folder>.md` fire and are written; the others
do not fire.

## Acceptance criteria

1. **Met.** TCW-125's "a new item's page shows the warnings its create
   answered with" passes unchanged; it went red when `showSaveResult` was
   put back before `navigateTo` in `onCreated`.
2. **Met.** "TCW-219 AC 2: a create's warnings are gone once another item is
   clicked"; red before the fix.
3. **Met.** "TCW-219 AC 3: a save's warnings show on its page and go with a
   tab"; red before the fix.
4. **Met.** "TCW-219 AC 4: … after the browser's back button"; red before
   the fix, and red with only D2's line removed.
5. **Met.** "a saved new item opens its page without asking about unsaved
   changes" passes unchanged.
6. **Met.** `pnpm test`, `pnpm typecheck`, `pnpm lint` (above), and
   `pnpm check:build` exit 0 with the rebuilt `tcw/serve/dist` committed.

## Reviewer findings and their disposition

- **Every way of changing the page.** The reviewer traced each place that
  changes the address or the selected record; all go through `navigateTo`
  or the history branch, except the scope change, which keeps the page and
  the warnings as the spec intends, and the work-detail effect that swaps a
  Jira key for a folder, which stays on the same item. Agreed.
- **N2, narrowed.** Opening a taxonomy or capability form (`enterCreate`,
  `enterCore`) did not clear the warnings, while opening a work form
  (`enterWorkMode`) does. It predates this change and the spec's sweep
  missed it (it checked only the work forms). The small half is folded in
  here: both now clear the warnings, tested by "TCW-219: opening a record's
  form again drops the last save's warnings", red before (box still shown),
  green after. Commit `256c2c605`. The other half, that creating a
  taxonomy entry or capability leaves no record selected, so its warnings
  show on an empty detail pane rather than on the new record's page, is a
  separate behavior change (opening the new record after a create), not
  this defect; reported for a follow-up item rather than built here.

## Records

`capabilities.yaml` declares no change; [Edit in the web viewer](tcw://tcw.capabilities/web/editing)
still describes the app.

## Verdict

Accepted. The qa verdict belongs to the session that started this work.
