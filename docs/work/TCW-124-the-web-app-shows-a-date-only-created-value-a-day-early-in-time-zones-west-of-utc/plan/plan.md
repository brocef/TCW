# Plan — The web app shows a date-only created value a day early in time zones west of UTC

Follows `spec/spec.md`. The web client is TypeScript and React under
`web/client/src`, tested with vitest and Testing Library in a simulated
browser (jsdom) (`pnpm test`, config in `vitest.config.ts`). `tcw serve`
serves the committed build in `tcw/serve/dist`, which `pnpm build` writes and
`pnpm check:build` compares against a fresh build. CI runs only
`pnpm check:build` for the web client (`.github/workflows/test.yml`,
`web-build` job), so the vitest, lint and type checks below are run locally.

## Steps

### 1. The failing test

Create `web/client/src/ui/modified-at.test.tsx`:

- At the top of the module, keep the previous `process.env.TZ` and set it to
  `America/Los_Angeles`; restore the previous value (deleting the key if
  there was none) in `afterAll`. A comment says why the zone is set: a test
  in UTC cannot show the defect.
- `test("the zone west of UTC is in effect")`: `new
  Date("2026-10-24").getDate()` is 23. This guards the other tests: if the
  zone ever stops taking effect, this fails instead of the others passing for
  the wrong reason.
- `test("a date-only created value is shown as that date, with no time")`:
  render `<CreatedAt value="2026-10-24" />`; expect the `<time>` element's
  text to be `"Created " + new Intl.DateTimeFormat(undefined, { dateStyle:
  "medium", timeZone: "UTC" }).format(new Date(Date.UTC(2026, 9, 24)))`, and
  its `dateTime` attribute to be `2026-10-24`. Building the expected text with
  the same locale keeps the test independent of the machine's language.
- `test("a value with a time is still shown in the local zone")`: render
  `<ModifiedAt value="2026-10-24T18:30:00Z" />`; expect `"Modified at " + new
  Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short"
  }).format(new Date("2026-10-24T18:30:00Z"))`.

Done when: `pnpm test web/client/src/ui/modified-at.test.tsx` runs the zone
test and the `ModifiedAt` test green and the `CreatedAt` test red (it reads
`Created Oct 23, 2026, 5:00 PM` in an English locale).

### 2. Format a date-only value as a calendar date

File: `web/client/src/ui/modified-at.tsx`.

- In `formatted`, when the value matches `/^\d{4}-\d{2}-\d{2}$/`, format
  `new Date(value)` with `{ dateStyle: "medium", timeZone: "UTC" }`;
  otherwise keep today's `{ dateStyle: "medium", timeStyle: "short" }` in the
  browser's zone.
- A comment above `formatted` says why: a bare date is read as midnight UTC,
  so it is formatted in UTC to give back its own calendar day, and with no
  time because it has none.

Done when: every test in step 1 passes; `shared-components.test.tsx` and
`content-views.test.tsx` still pass; `pnpm test`, `pnpm lint` and
`pnpm typecheck` pass.

### 3. Rebuild the committed web client

Run `pnpm build`, then `pnpm check:build`.

Done when: `pnpm check:build` exits 0 with the rebuilt `tcw/serve/dist`
staged with the change. If TCW-122, TCW-123, TCW-125 or TCW-186 has landed
on `main` first, rebase onto it before building, since each build renames the
bundle file.

### 4. Documentation Sync

Evaluated with the `documentation-sync` skill. Entries whose trigger fires:

- `docs/changelogs/upcoming/TCW-124-the-web-app-shows-a-date-only-created-value-a-day-early-in-time-zones-west-of-utc.md`
  (Any-Code-Change): under `## Fixed`, "`CreatedAt` and `ModifiedAt` format a
  date-only value (`YYYY-MM-DD`) as a calendar date in UTC, with no time, so
  it no longer shows as the previous evening west of UTC
  (`web/client/src/ui/modified-at.tsx`)."
- `docs/release-notes/upcoming/TCW-124-the-web-app-shows-a-date-only-created-value-a-day-early-in-time-zones-west-of-utc.md`
  (Public-API, a fix a user sees): under `## Fixes`, one plain sentence: the
  web app shows a work item's creation date as the date it was created, in
  every time zone, with no time of day (it showed the previous evening in the
  Americas).

Not firing: `README.md`, `CONTRIBUTING.md`, `docs/development/documentation.md`,
`docs/guide/jira.md`, `docs/guide/<topic>.md` (`grep -n -i "created"
docs/guide/web-viewer.md` finds only creating objects, nothing on how the date
is shown), `examples/<setup>/README.md`, `skills/<component>/SKILL.md`,
`skills/configure/references/*`, `docs/development/use-cases.md`.

Done when: both files exist and `tcw validate` passes.

## Verification

Anything the tests cannot check:

- In a real browser with the computer's zone set west of UTC, run
  `tcw serve` in this repository and follow the QA plan's scenarios 1 and 2:
  each item's "Created" line shows the date at the start of its folder name.
  jsdom's `Intl` is Node's, so this confirms a real browser formats the same
  way.
