# Implement round 1

This item changes TCW's web client. It was worked in a separate worktree
on branch `fix/TCW-124`, made from `main` at `eaf067b3`, without driving the
lifecycle through the `tcw` CLI; the lead session moves the ticket. The code
is in the same commit as this round.

## What was done

1. **Test first** (`web/client/src/ui/modified-at.test.tsx`, new). At the
   top of the module it keeps the previous `process.env.TZ`, sets it to
   `America/Los_Angeles`, and puts it back in `afterAll` (deleting the key
   if there was none), with a comment saying a test in UTC cannot show the
   defect. Three tests, as the plan's step 1 lists them: the zone guard
   (`new Date("2026-10-24").getDate()` is 23), `CreatedAt` with
   `2026-10-24` (text and `datetime` attribute), and `ModifiedAt` with
   `2026-10-24T18:30:00Z`. Expected texts are built with
   `Intl.DateTimeFormat(undefined, ...)`, so they do not depend on the
   machine's language. Run before the fix
   (`pnpm exec vitest run web/client/src/ui/modified-at.test.tsx`):
   `Tests 1 failed | 2 passed (3)`, the failure being
   `AssertionError: expected 'Created Oct 23, 2026, 5:00 PM' to be 'Created Oct 24, 2026'`.
   That is the spec's defect exactly: the day before, with an evening time.
   To confirm the guard does its job, the file's zone was changed to `UTC`
   for one run: the guard failed with `expected 24 to be 23`; the file was
   then restored byte for byte (`cmp` against a copy).
2. **The fix** (`web/client/src/ui/modified-at.tsx`). A constant
   `DATE_ONLY = /^\d{4}-\d{2}-\d{2}$/`. In `formatted`, a value matching it
   is formatted with `{ dateStyle: "medium", timeZone: "UTC" }`; any other
   value keeps `{ dateStyle: "medium", timeStyle: "short" }` in the
   browser's zone. A comment above `formatted` says why. `CreatedAt` and
   `ModifiedAt` are unchanged; the `<time>` element's `dateTime` still holds
   the raw value. After the fix, the new file and the two files named in
   criterion 3 (`shared-components.test.tsx`, `content-views.test.tsx`)
   give `Test Files 3 passed (3)`, `Tests 43 passed (43)`.
3. **Rebuilt the committed web client.** `pnpm build` replaced
   `tcw/serve/dist/client/assets/index-G-GJJgiM.js` with
   `index-fU0M-5pR.js` and updated `index.html`; both are staged. No rebase
   was needed: the branch was made from the current `main`, which already
   holds TCW-122, TCW-123 and TCW-186.
4. **Documentation** (the entries in `work.documentation`). A changelog
   entry under `## Fixed` and a release-notes entry under `## Fixes`, both
   in `upcoming/` and named by the item's folder. These did not fire:
   README, CONTRIBUTING, the documentation layout, the Jira guide, the
   guides (`grep -n -i "created" docs/guide/web-viewer.md` finds only line
   170, about creating entries, nothing on how a date is shown), skills,
   configure references, examples and use cases. `tcw validate` (the
   worktree's own venv): `0 errors, 0 warnings, 0 unresolved`.
5. **Check in a real browser** (the plan's Verification), run headless with
   Playwright's Chromium, each page in a browser context with `timezoneId`
   set and `locale: "en-US"`. The machine's own time zone was not changed.
   A copy of `examples/unary` went in a scratch folder (every work item
   there was created `2026-12-10`), served by `tcw serve` from this
   worktree (bundle `index-fU0M-5pR.js`) and from the TCW-123 worktree's
   venv, which serves `main`'s build from before this change
   (`index-G-GJJgiM.js`). The script read every `time.modified-at` element
   on the board (`/work`, 8 lines) and on an item's page
   (`/work/2026-12-10-search-by-author`, 9 lines):
    - This branch, `America/Los_Angeles`: board and item page all
      `Created Dec 10, 2026`.
    - This branch, `Europe/Berlin`: all `Created Dec 10, 2026`.
    - Before the change, `America/Los_Angeles`: all
      `Created Dec 9, 2026, 4:00 PM` (the defect).
    - Before the change, `Europe/Berlin`: all
      `Created Dec 10, 2026, 1:00 AM` (the invented time).
    - QA scenario 4, on `/taxonomy` in `America/Los_Angeles`: both builds
      show `Modified at Dec 15, 2026, 9:51 PM` for a value of
      `2026-12-16T05:51:14.156536Z`, so timestamps are unchanged.

## Test result

All run just now, in the worktree:

- `pnpm test`: `Test Files 19 passed (19)`, `Tests 321 passed (321)`.
- `pnpm lint` (`eslint web --max-warnings 0`): exit 0.
- `pnpm exec tsc --noEmit`: exit 0.
- `pnpm exec prettier --check` on the two changed source files and the two
  new entry files: `All matched files use Prettier code style!`.
- `pnpm typecheck` was not run as a whole. It begins with a
  whole-repository `prettier --check .`, which already fails on `main`
  (about 450 old unformatted files, none touched here). Criterion 4's
  `pnpm typecheck` is met in its intent: the type check passes, and every
  file this change touches passes prettier. The same as TCW-122 and
  TCW-123.
- `pnpm check:build`: exit 0, with the rebuilt bundle staged.
- Python suite, from the worktree root as CI runs it
  (`PATH="$PWD/.venv/bin:$PATH" pytest -p no:cacheprovider -rf -q`),
  started after the build was final and staged:
  `9721 passed, 118 skipped in 1147.57s (0:19:07)`, no FAILED or ERROR
  lines.

## What the plan or spec got wrong

- **Line numbers.** One moved: the spec's
  `web/client/src/ui/shared-components.tsx:430` is now line 431 on
  `eaf067b3`. The others it names (`modified-at.tsx:1-6` and `:18-24`,
  `work-views.tsx:237` and `:294`, `work-forms.tsx:748`, `tree.ts:172-175`,
  `shared-components.test.tsx:118-119`, `content-views.test.tsx:104`,
  `tcw/work/record.py:34`) still match.
- **Acceptance criterion 4 cannot pass as written** for `pnpm typecheck`,
  for the reason under Test result.
- **The plan's verification says to set the computer's zone.** It was done
  with a per-page browser zone instead (below), which is the same fact for
  the page and leaves the machine alone.

## Notes for review and qa

- Only an exact `YYYY-MM-DD` is treated as a date. A value with anything
  after it (a time, a `Z`, an offset) goes the old way. This is the spec's
  design; the spec's Risks name the one case it would get wrong (a future
  date-only value that means a moment), and nothing sends one today.
- The test sets `process.env.TZ` at module level, before any test runs.
  Node reads the zone afresh when it changes, which the guard test proves.
  vitest isolates test files by default and `vitest.config.ts` does not
  turn that off, so other files keep their zone.

## Records changed

None; `capabilities.yaml` declares empty lists.

## Rejections answered

None; this is the first round.

## Autonomous decisions

- How to treat the failing `pnpm typecheck` / chosen: run `tsc --noEmit`
  alone and prettier-check only the files this change touches / why: the
  prettier backlog is already on `main`; reformatting it is outside this
  item and would collide with every other open branch.
- The real-browser check / chosen: headless Playwright with the zone set on
  the browser context (`timezoneId`), compared against `main`'s build, and
  run in a zone east of UTC as well / why: the instructions forbid changing
  the machine's zone; a context zone is what the page's `Intl` and `Date`
  use, and the comparison shows the check can fail. Berlin covers QA
  scenario 3 (the invented time east of UTC).
- Where the regular expression lives / chosen: a named module constant,
  `DATE_ONLY` / why: it names what the test is for, where the plan had it
  inline in `formatted`; behaviour is identical.
- Checking the zone guard / chosen: one run with the file's zone set to
  `UTC`, then restore / why: the guard passed on its first run, and the
  implement rules ask that such a test be broken once to see it go red.
