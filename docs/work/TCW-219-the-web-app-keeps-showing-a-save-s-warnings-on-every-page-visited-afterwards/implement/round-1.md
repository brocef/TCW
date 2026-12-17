# Implement round 1

Worked on branch `fix/TCW-206` in the worktree `TCW-wt-bugs`, with TCW-206
and TCW-220.

## What was done, step by step

**Step 1 — tests written first (AC 2, 3, 4).** In
`web/client/src/ui/app.test.tsx`, after the TCW-125 tests, a helper
`warningBox()` and `createWithAWarning()` (create a new item whose create
answers with one warning, land on its page, see the box), then:

- "TCW-219 AC 2: a create's warnings are gone once another item is clicked";
- "TCW-219 AC 4: a create's warnings are gone after the browser's back
  button";
- "TCW-219 AC 3: a save's warnings show on its page and go with a tab"
  (a taxonomy entry saved with a `PATCH` answering one warning; the box
  shows on its page; the Capabilities tab is clicked).

Before the fix all three failed at their last assertion, `expected <div …>
to be null`: the box was still on the page moved to.

**Step 2 — the fix.** In `web/client/src/ui/app.tsx`: `navigateTo` clears
`warnings` with the other page state (D1); the branch that adopts a path
from browser history clears it too (D2); the new-item form's `onCreated`
calls `navigateTo("work", folder, true)` first and `showSaveResult` after it,
with its comment rewritten (D3). All 85 tests in the file pass, TCW-125's
"a new item's page shows the warnings its create answered with" and "a saved
new item opens its page without asking about unsaved changes" (AC 1, AC 5)
unchanged. Two checks that each part is needed:

- With `showSaveResult` put back before `navigateTo` in `onCreated`, TCW-125's
  test and AC 2 and AC 4 went red (the box never showed on the new page).
- With D2's `setWarnings([])` removed, AC 4 alone went red.

Commit `f8683ca32`. The committed web build under `tcw/serve/dist` was
rebuilt (`pnpm check:build` rebuilt it and showed the difference), commit `8867e069c`.

**Step 3 — documentation entries.**

- `docs/guide/<topic>.md`: fires. `docs/guide/web-viewer.md` said the
  new-item page shows its warnings "in the box of warnings shown after a
  save"; it now adds that the box goes as soon as the user moves to another
  page.
- `docs/changelogs/upcoming/<folder>.md` and
  `docs/release-notes/upcoming/<folder>.md`: fire; written.
- The rest do not fire.

## Test results

Run just now, from the worktree with its virtual environment active:

- `pytest` (bare, as CI runs it): 10002 passed, 139 skipped, exit 0, in 23
  minutes 35 seconds. It started at commit `8867e069c`; the one later code
  commit (`95d437970`) only dropped an unused key from one test's fixture,
  and that file was run again after it: 3 passed.
- `pnpm test`: 19 files, 327 tests passed. `pnpm typecheck` exit 0,
  `pnpm lint` exit 0, `pnpm check:build` exit 0 after the rebuild.

## What the plan or spec got wrong

- The plan did not name the committed web build. CI's `web-build` job runs
  `pnpm check:build`, which fails when `tcw/serve/dist` differs from a fresh
  build, so a change to `app.tsx` needs the rebuilt files committed with it.
- Otherwise none: the three steps went as planned.

## Records changed

None, as `capabilities.yaml` declares.

## Rejections answered

None; this is the first round.
