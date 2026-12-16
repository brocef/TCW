# Implement round 1

This item changes TCW's web client. It was worked in a separate worktree
on branch `fix/TCW-123`, made from `main` at `3342200f`, without driving the
lifecycle through the `tcw` CLI; the lead session moves the ticket. The code
is in the same commit as this round.

## What was done

1. **Tests first** (`web/client/src/ui/shared-components.test.tsx`). Two
   tests come after `a link typed in full ends the line on the first Enter`:
   `choosing a link puts the caret after it in the same update, by key` and
   `... by pointer`. Both call one assertion helper,
   `assertCaretPlacedWithTheText(choose)`. The helper replaces
   `window.requestAnimationFrame` with a stub that never runs its callback,
   and puts the original back in a `finally`, so a caret placed a frame late
   is never placed at all. It renders `LinkEditor` and changes the text to
   `See tcw://x and more` with the caret at 11, then runs the choice (Enter,
   or pointer-down on the option named `The X item`). With no `waitFor`, it
   expects the value `See tcw://p.work/2026-10-01-x and more`, the selection
   `[29, 29]` and the text box as `document.activeElement`. Run before the
   fix (`pnpm exec vitest run web/client/src/ui/shared-components.test.tsx`)
   it gave `Tests 2 failed | 20 passed (22)`, with both failing at the caret
   assertion: `AssertionError: expected [ 38, 38 ] to deeply equal [ 29, 29 ]`.
   That is the spec's defect: the caret was at the end of the text, not just
   after the link.
2. **Place the caret in a layout effect**
   (`web/client/src/ui/shared-components.tsx`). `useLayoutEffect` is
   imported. `MarkdownEditor` has a ref,
   `pendingCaret: { text, caret } | null` (line 484). `insert` no longer
   calls `window.requestAnimationFrame`. It records
   `{ text: next, caret: start + uri.length }` in the ref, then calls
   `onChange(next)` and `setTyping(null)` as before. A layout effect with no
   dependency list (lines 535-546, with a comment saying why it is a layout
   effect) focuses the box and sets the selection once the box holds the
   wanted text, then clears the ref. The box's `onChange` handler clears the
   ref first. After the fix, the same test file gives `Tests 22 passed (22)`,
   including the three older editor tests the spec names in criterion 4.
   `grep -n "requestAnimationFrame" web/client/src/ui/shared-components.tsx`
   prints nothing.
3. **Rebuilt the committed web client.** `pnpm build` replaced
   `tcw/serve/dist/client/assets/index-TeFH747w.js` with
   `index-G-GJJgiM.js` and updated `index.html`. With the build staged,
   `pnpm check:build` exits 0. No rebase was needed: `3342200f` already
   holds TCW-122's merge, and TCW-124, TCW-125 and TCW-186 had not landed on
   `main`.
4. **Documentation** (the entries in `work.documentation`). A changelog
   entry under `## Fixed` and a release-notes entry under `## Fixes`, both
   in `upcoming/` and named by the item's folder. These did not fire:
   README, CONTRIBUTING, the documentation layout, the Jira guide, skills,
   configure references, examples and use cases.
   `docs/guide/web-viewer.md:259-261` says what typing `tcw://` offers and
   inserts, which does not change. `tcw validate` (worktree's own venv):
   `0 errors, 0 warnings, 0 unresolved`.
5. **Check in a real browser** (the plan's Verification), run headless with
   Playwright. A copy of `examples/unary` went in a scratch folder, served by
   `tcw serve` from this worktree, and by `main`'s build (`3342200f`, in a
   throwaway detached checkout, since removed) for comparison. The script
   opens a work item's Plan file in the editor and fills it with 200 lines
   above and below `See  and more`. It types `tcw://` between the two
   spaces, then chooses the first entry (`tcw://bookshelf.taxonomy/book`).
   Just before the choice, a capturing listener asks for an animation frame
   and records the caret there. An animation frame runs just before the
   browser's next draw, so this is the caret the first drawn frame shows.
    - This branch, by Enter and by pointer: first frame `caret 4923` (just
      after the link) out of `length 9822`, focused; a `Z` typed next lands
      right after the link.
    - `main`'s build, by Enter and by pointer: first frame `caret 9822`, the
      end of the text. It reached 4923 only afterwards. That is the visible
      jump, so the check tells the two builds apart.

## Test result

All run just now, in the worktree:

- `pnpm test`: `Test Files 18 passed (18)`, `Tests 318 passed (318)`.
- `pnpm lint` (`eslint web --max-warnings 0`): exit 0. The react-hooks 7
  rules report nothing for the new ref and effect.
- `pnpm exec tsc --noEmit`: exit 0.
- `pnpm exec prettier --check` on the two changed source files and the two
  new entry files: `All matched files use Prettier code style!`.
- `pnpm typecheck` was not run as a whole. It begins with a
  whole-repository `prettier --check .`, which already fails on `main`
  (about 452 old unformatted files, none touched here). Criterion 5's
  `pnpm typecheck` is met in its intent: the type check passes, and every
  file this change touches passes prettier.
- `pnpm check:build`: exit 0.
- Python suite, from the worktree root as CI runs it
  (`PATH="$PWD/.venv/bin:$PATH" pytest -p no:cacheprovider -rf -q`):
  `9697 passed, 118 skipped in 1148.79s (0:19:08)`, with no FAILED or ERROR
  lines. An earlier run gave `4 failed, 9691 passed, 118 skipped`, all four
  `tests/serve/test_static.py::test_app_routes_load_index_html` cases. That
  run had started before step 3's `pnpm build`, and the build replaced the
  bundle part-way through. Once the build was final, `tests/serve/` on its
  own gave `484 passed`, and the full rerun above is clean.

## What the plan or spec got wrong

- **Line numbers.** None wrong: the spec's `shared-components.tsx:470` and
  `524-535` still match `3342200f`.
- **Acceptance criterion 5 cannot pass as written** for `pnpm typecheck`,
  for the reason under Test result. This is the same as TCW-122 round 1.
- **The plan's step 1 stubs `requestAnimationFrame` with `vi.fn()`.** The
  tests use `vi.spyOn(window, "requestAnimationFrame").mockImplementation(...)`
  with `mockRestore()` instead, which is the same thing and puts the
  original back without saving it by hand.

## Notes for review and qa

- `insert` records the wanted caret _before_ calling `onChange`, where the
  plan lists it as a replacement for the frame callback after `onChange`.
  Inside a React event handler the order makes no difference, because
  updates are batched. Recording it first also covers a parent that renders
  at once inside `onChange` (with `flushSync`, for example), where the
  effect would otherwise run before the ref was set.
- The layout effect has no dependency list, so it runs after every render
  of the editor. Its work when no caret is wanted is one ref read.
- jsdom does not draw. The browser check in step 5 is the evidence that the
  first drawn frame shows the right caret.

## Records changed

None; `capabilities.yaml` declares empty lists.

## Rejections answered

None; this is the first round.

## Autonomous decisions

- How to treat the failing `pnpm typecheck` / chosen: run `tsc --noEmit`
  alone and prettier-check only the files this change touches / why: the
  prettier backlog is already on `main`, and reformatting it is outside this
  item and would collide with every other open branch.
- Order of recording the caret in `insert` / chosen: before `onChange` /
  why: it gives the same result under batching, and stays correct if a
  parent ever renders at once.
- The real-browser check / chosen: run headless with Playwright, against
  this branch and against `main`'s build in a throwaway checkout, and record
  the caret at the first animation frame / why: the plan asks for a check by
  eye, which a headless run cannot do. The caret at the first frame is the
  same fact, read as a number, and comparing with `main` shows the check
  can fail.
- The first suite run's four failures / chosen: treat them as caused by
  rebuilding the bundle mid-run, confirm with `tests/serve/` alone, and
  rerun the full suite once / why: the failing tests read
  `tcw/serve/dist/client/index.html` and its bundle, which `pnpm build`
  replaced while the run was going.
