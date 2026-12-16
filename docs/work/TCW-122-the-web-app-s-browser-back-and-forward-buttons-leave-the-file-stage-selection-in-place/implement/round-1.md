# Implement round 1

This item changes TCW's web client, so it was worked in a separate worktree
on branch `fix/TCW-122`, made from `main` at `ebb88db1`, without driving the
lifecycle through the `tcw` CLI; the lead session moves the ticket. The code
is in the same commit as this round.

## What was done

1. **Test first** (`web/client/src/ui/app.test.tsx`). `Where` gained a
   **Browser forward** button that calls `navigate(1)`, beside **Browser
   back**. A new test, `browser back and forward bring an item back on its own
   stage, not the file last edited`, placed after `coming back from a stage
   file's editor shows that stage's tab`, follows the plan's step 1: history
   `/work` then `/work/2026-10-01-a`, open the Lessons tab, Create, Cancel,
   check the Lessons tab is selected, Back to `/work`, Forward to the item,
   then expect Ask selected and Lessons not. Run before the fix
   (`pnpm exec vitest run web/client/src/ui/app.test.tsx`): `1 failed | 80
   passed (81)`, the failure at the Ask assertion, `Expected the element to
   have attribute: aria-selected="true"`, `Received: aria-selected="false"`.
   That is the spec's defect: after Forward the item's page did not open on
   its own stage.
2. **Forget the remembered stage on a history move**
   (`web/client/src/ui/app.tsx`). The `fileStage` state declaration, with its
   two-line comment, moved up to sit just before the block that adopts a path
   from history; `setFileStage(null)` is now the first line of that block's
   branch for a different page, matching `navigateTo`'s order; the block's
   comment says the remembered file stage is among what is dropped, as
   `navigateTo` drops it. Nothing else moved.
3. **Rebuilt the committed web client.** `pnpm build` replaced
   `tcw/serve/dist/client/assets/index-L91ByS4O.js` with
   `index-TeFH747w.js` and updated `index.html`; `pnpm check:build` then
   exits 0 (it compares against what git has staged, so the build has to be
   staged first).
4. **Documentation** (entries in `work.documentation`): changelog entry
   under `## Fixed` and release-notes entry under `## Fixes`, both in
   `upcoming/` named by the item's folder. Not fired: README, CONTRIBUTING,
   the documentation layout (no new kind of Markdown file), the Jira guide,
   skills, configure references, examples, use cases. `docs/guide/web-viewer.md`
   says Back and Forward work but not which tab an item's page opens on, so
   it needs no change.

## Test result

All run just now, in the worktree:

- `pnpm test`: `Test Files 18 passed (18)`, `Tests 316 passed (316)`.
- `pnpm lint`: exit 0, no warnings.
- `pnpm typecheck`: fails, in its first half, `prettier --check .`:
  `Code style issues found in 451 files`. The same 451 files are reported
  with this change stashed, all Markdown, JSON and Python test data that this
  change does not touch, so the failure is already on `main`. The two
  changed source files and the two new entry files pass `prettier --check`,
  and the second half, `tsc --noEmit`, run alone, exits 0.
- `pnpm check:build`: exit 0.
- Python suite, once from the worktree root as CI runs it
  (`PATH="$PWD/.venv/bin:$PATH" pytest -p no:cacheprovider -rf -q`):
  `9695 passed, 118 skipped in 1970.14s (0:32:50)`, no FAILED or ERROR lines.

## What the plan or spec got wrong

- **Line numbers.** The spec and plan cite `app.tsx` lines from `90ce0fb3`
  (520-536 for the adopting block, 735-738 for `fileStage`); on `ebb88db1`
  they are 521-547 and 756-761. The design held unchanged.
- **Acceptance criterion 3 cannot pass as written.** It asks for
  `pnpm typecheck` to pass, but that script begins with a repository-wide
  `prettier --check .` that already fails on `main` (451 files). Nothing in
  this item's scope can fix that; the type check proper passes.
- **`pnpm check:build` needs the build staged.** The plan says the check
  passes "with the rebuilt `tcw/serve/dist` staged"; it is worth saying it
  fails until then, since it runs `git diff` against the index.

## Notes for review and qa

- The test uses React Router's memory history; it does not exercise the real
  browser `popstate` path. The plan's Verification step (a real browser) was
  not run here, by instruction; the QA plan's scenario 1 covers it.
- `errors` and `conflict` are still not cleared by a history move, as the
  spec's Notes record.

## Records changed

None; `capabilities.yaml` declares empty lists.

## Rejections answered

None; this is the first round.

## Autonomous decisions

- How to treat the failing `pnpm typecheck` / chosen: record it as already
  on `main`, run `tsc --noEmit` alone, and prettier-check only the files this
  change touches / why: reformatting 451 unrelated files is outside the item
  and would collide with every other open branch.
