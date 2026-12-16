---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`) that did not write the code, on fix/TCW-123 at 45469e58 (made from main at 3342200f, which has not moved since). Recorded by the coordinating session of the autonomous bug run on 2026-12-15. HEAD and `git status` were unchanged by the review.

## Checks run for this round

- `pnpm test`: 18 test files, 318 tests passed.
- `pnpm lint`: exit 0, no warnings. `pnpm exec tsc --noEmit`: exit 0.
- `pnpm check:build`: exit 0, tree still clean, so the committed bundle (`index-G-GJJgiM.js`) is what the source builds to.
- `prettier --check` on the two changed source files and the two entry files: pass.
- Before the fix, run (not reasoned): in a throwaway copy outside the repository, main's `shared-components.tsx` with the new test file gave `Tests 2 failed | 20 passed (22)`, both at "expected [ 38, 38 ] to deeply equal [ 29, 29 ]" (the caret at the end of the text); with the fix, 22 passed. The spec's base 90ce0fb3 and main differ in neither file.
- Python suite, not rerun (no Python changed): on this commit, bare `pytest` gave `9697 passed, 118 skipped`. An earlier run's four failures in `tests/serve/test_static.py` came from `pnpm build` replacing the bundle during that run; `tests/serve/` alone then passed (484).
- Documentation entries: changelog and release-notes `upcoming/` entries fire and are present and accurate; `docs/guide/web-viewer.md` and the capability record `web/pick-references-and-known-values-from-suggestions` describe what is offered and inserted, not the caret, so need no change; nothing else fires. `capabilities.yaml` declares no change, which is right.

## Acceptance criteria

1. Met — choosing a link by key leaves the text, the selection [29, 29] and the focus right, with animation frames blocked and no waiting; fails on main's code.
2. Met — the same by pointer.
3. Met — no `requestAnimationFrame` left in `shared-components.tsx`.
4. Met — the three older editor tests pass.
5. Met in its intent, as for TCW-122: test, lint, tsc and check:build pass and the rebuilt bundle is committed; `pnpm typecheck` as written fails on main itself because its first half, a whole-repository prettier check, reports about 452 older files. Every file this change touches passes prettier.

## Questions judged

- A pending caret move at the wrong time: a parent that refuses the text leaves the box unchanged and the text check stops the move (better than before, which moved the caret inside the old text a frame later); two quick insertions — the newest wins, and the first's effect has run before the next key or click is handled; typing straight after an insertion clears the pending move through the box's own change handler. The one remaining case, a parent that refused the text and later supplies exactly that text itself, is accepted by the spec's Risks.
- Recording the caret before `onChange` rather than after: same result inside React's batched event handling, and the right order for a parent that renders at once inside `onChange`.
- The tests prove the caret is placed in the same update; jsdom does not draw, so they cannot prove it is placed before the draw (with the layout effect mutated to a plain effect they still pass, as expected). The implement round's headless Playwright comparison of the first drawn frame (caret 4923 on this branch, 9822 on main) is the evidence for that part; the reviewer did not rerun it.

## Findings

Belongs to this change, none blocking:
- Optional: no test covers the text check (mutated to always pass, all 22 tests still pass). A test where the parent refuses the text would pin it; no criterion asks for it. Left as is.

Needs a separate change:
- The repository-wide prettier backlog that makes `pnpm typecheck` fail on main (second item, after TCW-122, whose criterion cannot pass as written).

## Autonomous decisions

- Accepted with criterion 5 judged on its intent, as for TCW-122; the optional test for the text check is not required by any criterion and is left out.
