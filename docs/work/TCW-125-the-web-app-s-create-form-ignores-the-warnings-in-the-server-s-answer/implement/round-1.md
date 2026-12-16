# Implement round 1

This item changes TCW's web client. It was worked in a separate worktree
on branch `fix/TCW-125`, made from `main` at `5da2d42b`, without driving the
lifecycle through the `tcw` CLI; the lead session moves the ticket. The code
is in the same commit as this round.

## What was done

1. **Tests first.**
    - `web/client/src/ui/app.test.tsx`: a new test, `a new item's page shows
the warnings its create answered with`, placed after `a saved new item
opens its page without asking about unsaved changes`. The fake server
      answers `POST /api/work` with 201, `"full-id": "p.work/2026-10-02-new"`
      and `warnings` holding the string `the parent is not checked` and the
      finding `{severity: "warning", where: "parent", message:
"q.work/2026-01-01-x: Jira shows no link"}`. The test clicks
      **+ New item**, types the title `New`, clicks **Save**, waits for the
      address to read `/work/2026-10-02-new` and then for the item's tabs, so
      the check happens on the new item's page. It then finds the alert
      holding `Saved with validation issues` and expects its list items to be
      exactly `the parent is not checked` and
      `warning: parent: q.work/2026-01-01-x: Jira shows no link`.
    - The existing test `a saved new item opens its page without asking about
unsaved changes` now also waits for the tabs and expects no
      `Saved with validation issues` text.
    - `web/client/src/ui/work-forms.test.tsx`: in `in this project, unticking
the first stage leaves it in the inbox stage`, the `onCreated`
      assertion expects a third argument, `{ "full-id":
"p.work/2026-10-15-new" }`.
    - Run before the fix
      (`pnpm exec vitest run web/client/src/ui/app.test.tsx
web/client/src/ui/work-forms.test.tsx`): `Tests 2 failed | 103 passed
(105)`. The app test failed with `TestingLibraryElementError: Unable to
find an accessible element with the role "alert"`, reached after the
      move and the tabs had appeared: the spec's defect, no warning on the new
      item's page. The form test failed with `AssertionError: expected
"vi.fn()" to be called with arguments: [ '2026-10-15-new', …(2) ]`,
      the received call having only the folder and the message.
2. **Pass the answer from the form** (`web/client/src/ui/work-forms.tsx`).
   `onCreated`'s type gains a third parameter, `response: unknown`, and its
   doc comment says the page shows that answer's warnings. The success call
   passes `result.data`.
3. **Show the answer's warnings** (`web/client/src/ui/app.tsx`). The
   `NewItemForm` handler takes `response` and calls
   `showSaveResult(message, response)` in place of `showToast(message)`,
   still first, before `navigateTo`, with a comment that `navigateTo` does
   not clear the warnings. After steps 2 and 3 the same two files give
   `Tests 105 passed (105)`.
4. **Mutation check of the risk the spec names.** With `setWarnings([])`
   added to `navigateTo`, the new app test failed again with `Unable to find
an accessible element with the role "alert"`; the file was then restored
   from a copy (`git diff --stat` showed only the intended change).
5. **Rebuilt the committed web client.** `pnpm build` replaced
   `tcw/serve/dist/client/assets/index-fU0M-5pR.js` with
   `index-UsT1jaDV.js` and updated `index.html`; both are staged. No rebase
   was needed: the branch was made from the current `main`, which already
   holds TCW-122, TCW-123, TCW-124 and TCW-186.
6. **Documentation** (the entries in `work.documentation`):
    - `docs/guide/web-viewer.md` (Guide-Topic-Change): the paragraph on a
      parent or blocker in another project in Jira mode now ends "Once the
      item is made, its page says so, in the box of warnings shown after a
      save." The Parent and blocked-by entry in the field list adds that the
      same warning is shown again on the new item's page once it is created.
    - A changelog entry under `## Fixed` and a release-notes entry under
      `## Fixes`, both in `upcoming/` and named by the item's folder.
    - Not firing, as the plan says: README, CONTRIBUTING, the documentation
      layout, the Jira guide, examples, skills, configure references, use
      cases.
    - `tcw validate` (the worktree's own venv): `0 errors, 0 warnings, 0
unresolved`.
7. **Check in a real browser** (the plan's Verification, QA scenarios 1 and
   3), run headless with Playwright's Chromium. A copy of
   `examples/simple-inheritance` (parent `recipes`, child `recipes-mobile`)
   was put in a scratch folder and made a git repository. `recipes-mobile`
   was served by `tcw serve --no-open` from this worktree's venv (bundle
   `index-UsT1jaDV.js`), and a second copy by the TCW-123 worktree's venv,
   which serves an older `main` build, from before TCW-124 (bundle
   `index-G-GJJgiM.js`, which already had this defect). The script clicked
   **+ New item**, typed a title, entered
   `recipes.work/2026-12-10-print-a-recipe` in **Parent**, and clicked
   **Save**:
    - This branch: the page moved to `/work/2026-12-16-qa-item`; the toast
      read `Created recipes-mobile.work/2026-12-16-qa-item with 2 validation
issues`; the amber box `Saved with validation issues` listed
      `warning: parent: recipes.work/2026-12-10-print-a-recipe is in project
'recipes', which this page does not check; make sure it exists` and
      `warning: parent: not nested: recipes.work/2026-12-10-print-a-recipe
belongs to project 'recipes', so the item's folder is made at the top
of this project's work folder`. That is the real `/api/work` handler's
      finding reaching the box in the `warning: parent: …` form.
    - Older build: the page moved to the new item; the toast read
      `Created recipes-mobile.work/2026-12-16-qa-item`; no alert on the page
      (the defect).
    - Scenario 3 on this branch (no parent, title `Plain item`): toast
      `Created recipes-mobile.work/2026-12-16-plain-item`, no alert.
      Both servers were stopped afterwards. Scenario 2 (Jira mode) was not run:
      it needs Jira credentials and a second project or site; the test in
      step 1 covers its shape with a faked answer.

## Test result

All run just now, in the worktree:

- `pnpm test`: `Test Files 19 passed (19)`, `Tests 322 passed (322)`.
- `pnpm lint` (`eslint web --max-warnings 0`): exit 0.
- `pnpm exec tsc --noEmit`: exit 0.
- `pnpm exec prettier --check` on the four changed source and test files,
  the guide and the two new entry files: `All matched files use Prettier
code style!`.
- `pnpm typecheck` was not run as a whole. It begins with a
  whole-repository prettier check, which already fails on `main` (about 450
  old unformatted files, none touched here). Criterion 4's `pnpm typecheck`
  is met in its intent: the type check passes, and every file this change
  touches passes prettier. The same as TCW-122, TCW-123 and TCW-124.
- `pnpm check:build`: exit 0, with the rebuilt bundle staged.
- Python suite, from the worktree root as CI runs it
  (`PATH="$PWD/.venv/bin:$PATH" pytest -p no:cacheprovider -rf -q`),
  started after the build was final and staged:
  `9723 passed, 118 skipped in 1178.18s (0:19:38)`, no FAILED or ERROR
  lines.

## What the plan or spec got wrong

- **Line numbers in `app.tsx` and `app.test.tsx` moved** after TCW-122,
  TCW-123 and TCW-124 landed. On `5da2d42b`: the `NewItemForm` handler is
  at `app.tsx:1677-1684` (plan and spec: 1652-1659); `showSaveResult` at
  `app.tsx:303-314` (spec: 292-302); the warnings box at `app.tsx:1608-1622`
  (spec: 1583-1596); `navigateTo` at `app.tsx:769` (spec: 744-760);
  `enterWorkMode`'s `setWarnings([])` at `app.tsx:1214` (spec: 1189); the
  test `a saved new item opens its page…` at `app.test.tsx:519` (plan: 466).
  The `work-forms.tsx` lines (440-442, 504) and `work-forms.test.tsx` lines
  (262, 277-280) still match. The code at each place is as described.
- **The QA plan's scenario 1 expects "1 validation issue".** A real server,
  for a parent in a parent project, answers with two warnings: the "not
  checked" one and a "not nested" one saying the folder is made at the top
  of this project's work folder. Both are shown, so the toast reads "with 2
  validation issues". The QA plan's expectation should allow for both lines.
- **Acceptance criterion 4 cannot pass as written** for `pnpm typecheck`,
  for the reason under Test result.

## Notes for review and qa

- The box's heading stays "Saved with validation issues", as the spec
  decides (Non-goals).
- The warnings survive the move only because `navigateTo` does not clear
  them; the new test checks after the move, and the mutation in step 4
  shows it fails if that changes.
- Any later action that calls `enterWorkMode` or `showSaveResult` replaces
  the list, as after every other save.

## Records changed

None; `capabilities.yaml` declares empty lists.

## Rejections answered

None; this is the first round.

## Autonomous decisions

- How to treat the failing `pnpm typecheck` / chosen: run `tsc --noEmit`
  alone and prettier-check only the files this change touches / why: the
  prettier backlog is already on `main`; reformatting it is outside this
  item.
- How the new test finds the box / chosen: the alert whose text holds
  "Saved with validation issues", then exact list items in order / why: the
  page can show other alerts; an exact list also shows no line is lost or
  added.
- The existing no-warnings test / chosen: wait for the item's tabs before
  checking the box is absent / why: a check made before the new page has
  rendered could pass by being too early.
- Mutation check / chosen: break `navigateTo` once / why: it is the risk the
  spec names, and it confirms the test checks the page after the move.
- Real-browser check / chosen: headless Playwright against
  `examples/simple-inheritance` copied to a scratch folder, compared with an
  older `main` build / why: the example has a parent and a child kept in
  files, which scenario 1 needs, and the comparison shows the check can
  fail.
