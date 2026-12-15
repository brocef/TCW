# Spec — The web app shows a date-only created value a day early in time zones west of UTC

Written from the "Proposed request wording" comment on the ticket
(2026-12-15), which the requester authorised working from.

## Capability changes

None. `tcw.capabilities/web` says the board sorts by creation date and an
item's page shows its properties; it does not describe how a date is
formatted, and the fix keeps every sentence true. No taxonomy term changes.
`capabilities.yaml` declares empty lists.

## Reproduction

Run on 2026-12-15 against the tree at `90ce0fb3`:

1. With Node in the `America/Los_Angeles` time zone, format `2026-10-24`
   exactly as `web/client/src/ui/modified-at.tsx:1-6` does:
   `TZ=America/Los_Angeles node -e 'console.log(new
   Intl.DateTimeFormat("en-US",{dateStyle:"medium",timeStyle:"short"}).format(new
   Date("2026-10-24")))'`.
2. The same, with the zone set from inside the process
   (`process.env.TZ = "America/Los_Angeles"`), and again inside a vitest test
   file running in jsdom, to confirm a test can set the zone this way.

**What happens:** all three print `Oct 23, 2026, 5:00 PM`. An item created on
24 October 2026 reads "Created Oct 23, 2026, 5:00 PM" to anyone in that zone.

**What should happen:** it reads as 24 October 2026 in every zone.

## Problem

Every work item's `created` is a date with no time. The model holds it as a
Python `date` (`tcw/work/fs_backend.py:187`, `fs_backend.py:361`; in Jira
mode `parse_created` reduces the ticket's timestamp to its UTC date,
`tcw/work/jira/mapping.py:143-160`), and the server sends it as
`item.created.isoformat()`, `YYYY-MM-DD` (`tcw/work/record.py:34`).

The web app shows it through `CreatedAt` (`web/client/src/ui/modified-at.tsx:18-24`),
on an item's row (`web/client/src/ui/shared-components.tsx:430`) and its page
(`web/client/src/ui/work-views.tsx:294`). `CreatedAt` and `ModifiedAt` share
`formatted` (`modified-at.tsx:1-6`), which passes the value to `new Date(value)`
and formats it with a date and a time in the browser's zone. JavaScript reads
a bare `YYYY-MM-DD` as midnight UTC, so:

- west of UTC, the date shown is the day before, with an evening time;
- east of UTC, the date is right but a time is invented, such as "1:00 AM"
  in London in summer.

`ModifiedAt`'s values always carry a time (`tcw/store/fs.py:147-154` writes a
UTC timestamp ending in `Z`), so they are right today and must stay so.

**Sweep for the same defect.** Every place `web/client/src` turns a string
into a date (`grep -rn "new Date(\|Date.parse\|Intl.DateTimeFormat\|toLocale"
web/client/src`, skipping the `toLocaleLowerCase` text calls):

- `modified-at.tsx:5`, the defect.
- `work-views.tsx:237`, `new Date(comment.at).toLocaleString()`: a comment's
  `at` is always a UTC timestamp with a time (`tcw/serve/work.py:184-185`,
  `_stamp`), so it is right.
- A Jira ticket's `created` in the Tickets view (`work-forms.tsx:748`) is
  shown as the raw string, never parsed, so it is not affected.
- The board's sort by creation date (`web/client/src/model/tree.ts:172-175`)
  compares the strings, never parsing them, so it is not affected.

## Goals

- A date-only value is shown as the date it holds, in every time zone.
- A test running in a zone west of UTC shows it.

## Non-goals

- How `created` is stored, sent or written by `tcw`.
- Any change to values that carry a time (`ModifiedAt`, comments).
- A fix on TCW 3.x: the request assumes only the current version is wanted.

## Design

`formatted` treats a value that is exactly a date, `YYYY-MM-DD` with nothing
after it, as a calendar date rather than a moment: it formats it with the
date alone (`dateStyle: "medium"`, no `timeStyle`) and with the time zone set
to UTC. A bare date is read as midnight UTC, so formatting it in UTC gives
back the same calendar day wherever the browser is, in the browser's own
language and date order.

Any other value (a full timestamp) is formatted as today, date and time in
the browser's zone.

The `<time>` element's `dateTime` attribute keeps the raw value, which is
already valid HTML for a date alone.

Showing no time for a date-only value is a visible change beyond the date
itself ("Created Oct 24, 2026" rather than "Created Oct 24, 2026, 1:00 AM"
east of UTC). The request asks for it, marked as an assumption, on the ground
that the value has no time to show; this spec accepts it, because any time
shown would be invented.

## Abstraction litmus test

No operation is added or changed. The change is to how the web client formats
a string it already receives.

## Use cases

Page behaviour in the browser, the same in every setup. Checklist: (1)-(3)
nothing is located, written or read across projects; (4) both backends send
a date-only `created` (S-3), the files backend from the folder name and Jira
from the ticket's UTC date, so the fix applies to both; (5) assumes a person
reading the page; (6) no harness involvement (S-2); (7) nothing is written;
(8) costs a UC-1 project nothing; (9) no file format or key changes (S-9);
(10) the test runs in a zone west of UTC, the only setting in which the
defect shows. S-7 (several people at once) is the case the defect hurts
most: two people in different zones see different dates for one item today,
and the same date after the fix.

## Acceptance criteria

1. With the process zone set to `America/Los_Angeles`, `<CreatedAt
   value="2026-10-24" />` renders text equal to `"Created "` followed by
   `new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeZone: "UTC"
   }).format(new Date(Date.UTC(2026, 9, 24)))` (in an English locale,
   `Created Oct 24, 2026`). A test in a new file
   `web/client/src/ui/modified-at.test.tsx` checks this and fails on
   `90ce0fb3`. The test first asserts that the zone took effect
   (`new Date("2026-10-24").getDate()` is 23), so it cannot pass in UTC.
2. In the same zone, `<ModifiedAt value="2026-10-24T18:30:00Z" />` renders
   `"Modified at "` followed by the date and time formatted as today
   (`dateStyle: "medium"`, `timeStyle: "short"`, browser zone): 11:30 AM on
   24 October in Los Angeles. Checked in the same file.
3. The existing tests that count `Created ` and `Modified at ` lines
   (`shared-components.test.tsx:118-119`, `content-views.test.tsx:104`) still
   pass.
4. `pnpm test`, `pnpm lint` and `pnpm typecheck` pass, and `pnpm check:build`
   passes with the rebuilt `tcw/serve/dist` committed.

## Risks

- Setting `process.env.TZ` inside a test file changes the zone for the rest
  of that file's process. vitest runs each test file in a fresh worker
  (its `isolate` setting, on by default and not turned off in `vitest.config.ts`), and the test restores the previous
  value after it, so other files are not affected.
- A future value that is date-only but means a moment would be shown without
  a time. Nothing sends one today.

## QA plan (to post)

QA plan

Product change: an item's created date is shown as the date it holds,
whatever time zone the browser is in, and without an invented time of day.

Scenario 1. Set the computer's time zone to one west of UTC (for example
Pacific Time). Run `tcw serve` in a project with work items and open the work
board. Expected: each item's "Created" line shows the date in its folder name
(for a filesystem-mode item, the `YYYY-MM-DD` at the start of its folder),
not the day before, and shows no time.

Scenario 2. Open one item's page. Expected: the "Created" line under its
title shows the same date, with no time.

Scenario 3. Set the zone to one east of UTC (for example Central European
Time) and reload. Expected: the same dates, still with no time (before the
fix an invented time such as "1:00 AM" was shown).

Scenario 4 (unchanged behaviour). Open a taxonomy entry or capability.
Expected: its "Modified at" line shows a date and a time in the computer's
own zone, as before.

Environment: any browser; a project kept in files is enough (a Jira-mode
project sends dates the same way). No accounts needed.

Not tested: TCW 3.x, which is not being fixed; comment times, which already
carry a time and are unchanged.
