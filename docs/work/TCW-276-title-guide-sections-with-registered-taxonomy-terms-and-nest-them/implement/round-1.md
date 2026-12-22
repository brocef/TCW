# Implement round 1

## What was done

Every step of the plan, in two parts. The user read the restructured
`docs/guide/configuration.md` after Part A and accepted it as the model
("Looks great. Much, much better."); Part B followed it.

1. `tests/test_guide_contents.py` compares each guide's Contents list with its
   headings in text, order, level and link.
2. The title rule is in `docs/development/documentation.md`, "How guide sections
   are titled".
3. The ledgers: 24 terms are new (20 new ideas and four renamed), 24 changed;
   eight capabilities renamed, 65 changed. Each name matches its path.
4. The records gate is the ledger gate, in the code, its messages, the tests, the
   skills, the evals, the examples and the 4.5.0 changelog.
5. The ten guides are restructured, and every link to a renamed heading outside
   `docs/work/` and the published changelogs and notes is updated.
6. Building the web app's client moved to `CONTRIBUTING.md`; "viewer" became "web
   app" in what `tcw` prints and in the skills.
7. The release note and changelog are written straight into the 4.5.0 files, since
   that version is cut and not published.

## Tests

`python scripts/run_tests.py -j 14` at `397158047`: 11,659 passed, 202 skipped, none failed.

`tcw validate`: 0 errors, 0 warnings, 0 unresolved. The gate's tests were changed
first and failed (the new names could not be imported) before the code changed.

## Reviews during the work

Three independent read-only reviewers compared old and new text: one for the
configuration guide, two for the other nine. Every finding was checked. They found
two facts lost from the guides' other text (that `tcw work show` prints an empty
priority for a team-managed Jira project, and that TCW 4.0.0's link form of
`ticket:` is accepted) and one reason (why a stage gets ahead of its documents).
All three are back, and the wrong statements they named are corrected. Three of
those were already wrong in the old guides: the offline check of a parent kept in
a Jira item's file, the two `procedure` commands missing from the table of output,
and the commands that stop when a parent is missing.

## What the plan or spec got wrong

- **"Connected project"** was not declared, though the multi-repo audit asked for
  one word. With the term now "Related Projects", two more capabilities were
  renamed and the word changed in the others. `tcw`'s own messages and help still
  say "connected project": they fall under the spec's non-goal on messages.
- **Two renamed capabilities said "object" where work items are excluded.** They
  are now `keep-metadata-as-front-matter` and
  `convert-terms-and-capabilities-between-layouts`.
- **The records gate's name was also in a message split across two strings** and in
  two texts split across two lines, which a search by line does not find.
- **The multi-repo report expected nothing to move in;** `combined.md` had already
  corrected that.

## Departures from the audits' outlines

- `configuration.md`: "Turning stages on and off" for "Lifecycle Stages" (settled in
  `combined.md`); "Effective Configuration" before "Missing Parents", since the
  second refers to the first; three parts of the worked example are in sentence
  case, which the title rule now covers.
- `web-viewer.md`: "Terms and Capabilities" for "Taxonomy Entries and Capabilities",
  the words the other guides use.
- `cli.md`: "Git State" under Commands, and the marks on overrides and the names of
  people inside "Object Keys", as `combined.md` and the audits settled.

## Passages cut, and where each fact is now

| Cut from | Passage | Now in |
| --- | --- | --- |
| configuration | hook variables, exit codes, limits, folder and shell, Windows | `skills/configure/references/work.md`, "How hooks run" to "Hook limits" |
| configuration | the 3.x layout, its refusal, a root file with no `id` | `docs/upgrading/migration-guide-3.X-to-4.0.0.md` |
| configuration | the shape rules for documentation entries | `skills/configure/references/docs-sync.md` |
| work, jira | working on another project's items | `multi-repo.md`, "Changing another project's objects" |
| work | inherited tags and the refused `tags rm` sample | `configuration.md`, "Inherited Configuration" |
| work, jira, taxonomy | Git state, names of people, marks on overrides | `cli.md`, "Git State" and "Object Keys" |
| taxonomy | a parent not on this machine | `multi-repo.md`, "Missing Projects" |
| taxonomy | the `record-layout` key's default and who may set it | `skills/configure/references/stores.md` |
| taxonomy | the ledger gate's rules on inherited capabilities | `work.md`, "Ledger Gate" |
| taxonomy | the long sample of status by project | `cli.md`, "Listing Several Projects" |
| cli | the four 3.x commands and their replacements | `docs/upgrading/migration-guide-3.X-to-4.0.0.md` |
| cli | the source files that hold scope, lookup and exit codes | dropped: of no use to someone running `tcw` |
| linking | 3.x link forms | `docs/upgrading/migration-guide-3.X-to-4.0.0.md` |
| web app | building the client | `CONTRIBUTING.md` |
| web app | how many searches the board costs | `jira.md`, "Shared Jira Projects" |
| web app | a parent or blocker Jira cannot link | `jira.md`, "Parents and Blockers Jira Cannot Link" |

## Where "record" is left

In the guides, taxonomy and capabilities: the verb; the names `record-layout`,
`convert-records` and `extras-sync-records`; quoted output; and the migration's
progress record and record of what it moved, which are files and not objects.

## Follow-ups

- TCW-280: one file that may not be read stops `tcw validate`. Found while checking
  the linking guide, and there before this change.
- "Record" and "connected project" in `tcw`'s help and messages, and "record" in
  the skills: a non-goal here, and not filed.
