# Spec — Remove the doubled quote in messages that print a project name as '<P>''s

_Written in an autonomous run approved by the user. Nobody was present to
answer questions, so every choice that would normally go to the requester is
made here and marked **Decision**, with its reason. Checked against `main` at
`83b64925` on 2026-12-01._

## Capability changes

None. The change is to the wording of eight messages that go to standard
error (or, for one, back to the web page as an error). No capability gains,
loses or changes a behavior. The capability records that describe these
situations paraphrase the warning ("a warning on standard error says only my
project's own declarations are shown", in
`docs/capabilities/capabilities/browse-capabilities-by-status/description.md:3`,
`docs/capabilities/capabilities/read-a-capability/description.md:5`,
`docs/capabilities/taxonomy/browse-the-term-forest/description.md:3` and
`docs/capabilities/taxonomy/read-a-term/description.md:5`) rather than
quoting it, and stay true after the change. `capabilities.yaml` therefore
declares nothing.

## Problem

Eight messages put a project name in single quotes and then add the
possessive `'s` straight after the closing quote, so the output shows two
quotes in a row, as in `'cc''s`. It reads like a typing mistake. The pattern
came from TCW-112's spec, which wrote it into its message templates
(`docs/work/TCW-112-*/spec/spec.md:448` and `:584`), and the tests copied it,
so the suite pins the doubled quote.

Reproduction, from the existing tests (each passes today with the doubled
quote in its expected text):

- `tests/test_combine.py:205-209` calls `clash_warning("capabilities", "X",
  "cc", "dd", "ee")` and expects `... and nothing from 'cc''s; to choose for
  yourself ...`.
- `tests/test_tree_parent_missing.py:26` expects `showing only 'app''s own
  declarations` on standard error when a parent is not on this machine.
- `tests/migrate/test_migrate_locations.py:172` expects `B7 ../docs/work: the
  work store is 'ws''s work store` from `tcw migrate`.

### Every place, found by a repository-wide sweep

The sweep searched `tcw/` (all files, not only Python) for `''s`, for
`}'s` after any quoted or `repr` value (`!r}'s`, `%r's`, `repr(...)}'s`),
and for a string line starting with `'s`, which is how the pattern would look
if an f-string were split across lines between the quote and the `'s`. It
found exactly these eight places, in five files. Every other `}'s` in `tcw/`
follows an unquoted value (`tcw/object_folders.py:354`, `tcw/move.py:500`,
`:502`, `:510`, `tcw/migrate/config.py:671`, `tcw/work/jira/backend.py:885`,
`:1300`, `:1304`, `:1361`, `:1364`, `:1368`, `:1412`, `tcw/store/fs.py:3228`)
and reads correctly already.

| #   | Where                                                         | What prints it                                                                                    | Text today (as the tests or guides show it)                                                          |
| --- | ------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| 1   | `tcw/scope.py:196-197`, `not_its_project`                     | `tcw work show <item of another project> --project <p>` (`tcw/work/cli.py:389`), the same refusal from `tcw serve` (`tcw/serve/work.py:391`), and `show` on the taxonomy and capabilities axes (`tcw/tree_scope.py:332`) | `'<text>' names an item of project 'a', and --project keeps only project 'b''s; give one of them`     |
| 2   | `tcw/output.py:65`, `own_only_line`                           | listing or showing a project's own taxonomy or capabilities when a parent is not on this machine (`tcw/tree_scope.py:151`, `:383`) | `warning: <error>; showing only 'app''s own declarations`                                            |
| 3   | `tcw/migrate/overrides.py:154-155`, B9 refusal                | `tcw migrate`, an override whose original the source project's migration record says is gone      | `overrides: <pointer>: 'core''s .tcw/tcw-migration.yaml gives auth/gone, which 'core' no longer has` |
| 4   | `tcw/migrate/overrides.py:238-241`, D3 report                 | `tcw migrate`, an override that lists no documents while its original does                        | `lists no prependedDocs or appendedDocs while 'core''s auth/login does, so its body now includes the original's documents` |
| 5   | `tcw/migrate/stores.py:218-220`, B7 blocker                   | `tcw migrate`, a store in the same folder as a related project's store                            | `the work store is 'ws''s work store`                                                                |
| 6   | `tcw/migrate/stores.py:222-224`, B7 blocker                   | `tcw migrate`, a store inside a related project's store                                           | `the taxonomy store is inside 'ws''s work store <path>`                                              |
| 7   | `tcw/migrate/stores.py:226-228`, B7 blocker                   | `tcw migrate`, a related project's store inside one of this project's stores                      | `'ws''s work store <path> is inside the taxonomy store`                                              |
| 8   | `tcw/store/base.py:673-679`, `clash_warning`                  | `tcw validate` and `list --scope up`, two unrelated projects with an object at one path           | `... uses the one from 'dd', which comes later in its load order, and nothing from 'cc''s; to choose for yourself ...` |

The request named five places (`tcw/store/base.py:659`, `tcw/output.py:65`,
`tcw/scope.py:197`, `tcw/migrate/stores.py:218`,
`tcw/migrate/overrides.py:239`). Their line numbers have moved, and the sweep
found three more: a second message in `tcw/migrate/overrides.py` (#3) and two
more in `tcw/migrate/stores.py` (#6 and #7).

### Where the messages are quoted outside the code

Tests that pin the doubled quote:

- `tests/test_combine.py:208` (#8, exact string)
- `tests/test_overrides_by_path.py:529` (docstring) and `:536` (#8)
- `tests/test_tree_parent_missing.py:26` (the `SHOWING_ONLY` constant) and
  `:71` (docstring) (#2)
- `tests/test_scope_trees.py:229` and `:509` (#2)
- `tests/migrate/test_migrate_overrides.py:132-133` (#4) and `:178-179` (#3)
- `tests/migrate/test_migrate_locations.py:172` (#5)

No test checks #1, #6 or #7 (searched `tests/` for `keeps only`,
`give one of them`, `not_its_project` and `B7`).

Guides that quote them:

- `docs/guide/multi-repo.md:291` (#2)
- `docs/guide/taxonomy-and-capabilities.md:353` (#8)
- `docs/guide/linking-and-validation.md:278` (#8, as a template with
  `'<first>''s`)

The sweep of `docs/` (outside `docs/work/`), `skills/`, `agents/`, `hooks/`,
`evals/`, `web/` and `README.md` for `''s` found nothing else. No code reads
these messages back: `tcw/serve/work.py:576-577` matches `'s parent ` and
`'s blocker ` in backend reports, which are different messages.

## Goals

1. Each of the eight messages reads naturally, with no doubled quote, and
   still names the same project and says the same thing.
2. The tests and the three guide lines that quote them say the new wording.
3. A test fails if the doubled-quote pattern comes back in TCW's code, guides,
   capability records or skills.

## Non-goals

- Any other wording change, including messages near these that could be
  phrased better. For example, `tcw/migrate/stores.py:177` and `:180` (the B7
  blocker for two of the project's own stores) print a path without
  parentheses where #6 and #7 will print one in parentheses; making them match
  is a separate wording change and is left alone.
- Records of earlier work: `docs/work/` (including TCW-112's spec, where the
  template came from) and released changelogs and release notes under
  `docs/changelogs/v*.md` and `docs/release-notes/v*.md` keep the wording they
  were written with, because they describe what was true then.
- Any change to when a message is printed, its exit code, or where it goes.

## Design

**Decision — one rewording rule.** The request offers two shapes, dropping the
quotes (`project cc's`) or moving the name behind the thing it owns (`the
declarations of 'cc'`). The second is chosen:

> **Rule.** Where a noun follows the possessive, `'<P>''s <thing>` becomes
> `the <thing> of project '<P>'` (when the thing is a path, the path is
> written without `the`). Where nothing follows the possessive, because the
> thing is understood from earlier in the sentence, the possessive is
> dropped and the project is named alone, keeping whatever the sentence
> already puts in front of it.

Reasons: every one of these messages quotes its project names elsewhere in
the same sentence (for example `'<text>' names an item of project 'a'` in #1,
`which 'core' no longer has` in #3), so dropping the quotes only before the
possessive would make one sentence quote the same kind of name two ways; and
`the <thing> of project '<P>'` is the form TCW already uses for the same idea
in `tcw validate` (`tcw/validate.py:978-979`, `the {inner[1]} store of project
'{inner[0]}' ({inner[2]})`). Following that same line, a store's path given
after a project's store goes in parentheses (#6, #7).

The new wording, with the values the tests use:

| #   | Today                                                                                          | After                                                                                                        |
| --- | ---------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| 1   | `..., and --project keeps only project 'b''s; give one of them`                                 | `..., and --project keeps only project 'b'; give one of them`                                                 |
| 2   | `warning: <error>; showing only 'app''s own declarations`                                       | `warning: <error>; showing only the declarations of project 'app' itself`                                     |
| 3   | `'core''s .tcw/tcw-migration.yaml gives auth/gone, which 'core' no longer has`                  | `the .tcw/tcw-migration.yaml of project 'core' gives auth/gone, which 'core' no longer has`                   |
| 4   | `lists no prependedDocs or appendedDocs while 'core''s auth/login does, so its body now includes the original's documents` | `lists no prependedDocs or appendedDocs while the original, auth/login of project 'core', does, so its body now includes the original's documents` |
| 5   | `the work store is 'ws''s work store`                                                           | `the work store is the work store of project 'ws'`                                                            |
| 6   | `the taxonomy store is inside 'ws''s work store <path>`                                         | `the taxonomy store is inside the work store of project 'ws' (<path>)`                                        |
| 7   | `'ws''s work store <path> is inside the taxonomy store`                                         | `the work store of project 'ws' (<path>) is inside the taxonomy store`                                        |
| 8   | `... and nothing from 'cc''s; to choose for yourself ...`                                       | `... and nothing from 'cc'; to choose for yourself ...`                                                       |

Notes on single rows:

- #2 loses the word `own`; `itself` carries the same meaning ("this
  project's declarations, without what it inherits"). **Decision**: `the own
  declarations of project 'app'` is not natural English, and a longer form
  such as `..., not those it inherits` adds a clause the request did not ask
  for.
- #4 keeps the sentence's existing word `original` (it ends "the original's
  documents", unquoted and already correct) and names the original as `the
  original, auth/login of project 'core',` so the reader sees which object
  is meant.
- #8 already names the winning project as `the one from 'dd'`; `nothing from
  'cc'` is the matching half, so the possessive was never needed.
- #1 is a `UsageError` (exit 2), which `tcw serve` answers to the page with
  the same text (`tcw/serve/work.py:386-391`); the page shows the new text
  without any web change.

The guide lines change to the same words, with their own example values:

- `docs/guide/multi-repo.md:291`: `showing only 'app''s own declarations` →
  `showing only the declarations of project 'app' itself`.
- `docs/guide/taxonomy-and-capabilities.md:353`: `nothing from 'left''s;` →
  `nothing from 'left';`.
- `docs/guide/linking-and-validation.md:278`: `nothing from '<first>''s;` →
  `nothing from '<first>';`.

**The guard.** A new test reads every `*.py` file under `tcw/` and every
`*.md` file under `docs/guide/`, `docs/capabilities/` and `skills/`, plus
`README.md`, and fails naming each file and line that contains `''s`
followed by a word boundary, or `!r}'s`. **Decision**: `docs/work/` and
released `docs/changelogs/v*.md` / `docs/release-notes/v*.md` are left out,
because they are records of past work that keep the wording they were
written with (see Non-goals). Today, after the change, nothing else in the
scanned files matches (the sweep above found only the listed places).

## Abstraction litmus test

No new operation, and no operation changes: only the text of messages
changes. Nothing here reads or writes what a backend owns.

## Use cases

- **UC-2, UC-3, UC-4** (a library others read, a monorepo, many
  repositories): #1 and #8 appear only when there is more than one project.
  They print the new wording; when they print, and their exit codes, do not
  change.
- **UC-6** (a related project not on this machine): #2 is the warning this
  case prints; same behavior, new wording.
- **S-9** (upgrades): #3 to #7 are printed by `tcw migrate` while moving a
  TCW 3 project to 4.0; same behavior, new wording.
- **S-6** (unattended runs): a script that matched the old text of one of
  these lines would stop matching. **Decision (the request's assumption,
  adopted)**: these lines are messages for people on standard error, not an
  interface, so this is acceptable; the release notes say the wording changed.

The checklist: 1 (where it looks) — unchanged, it locates nothing. 2 (whose
things) — it touches no object. 3 (across projects) — the messages name other
projects as before; no new reading. 4 (backends) — no operation; the same for
files and Jira. 5 (who is present) — no assumption changes. 6 (harness) —
nothing is carried by a harness feature. 7 (stops halfway) — no new step. 8
(single project) — costs a UC-1 project nothing; #2 to #8 can print there
only in a family, and #1 only with `--project`. 9 (older or newer TCW) — no
file format or key changes. 10 (tests the setup it claims) — the existing
tests already build the multi-project families these messages need
(`tests/test_tree_parent_missing.py`, `tests/test_overrides_by_path.py`,
`tests/migrate/`).

## Acceptance criteria

1. `grep -rnE "''s\b|!r\}'s" tcw/ --include=*.py` prints nothing.
2. Each of the eight messages produces exactly the "After" text in the Design
   table for the values shown there, checked by these tests:
   - #1: a new test calls `not_its_project("tcw.work/x", "an item", "a", "b")`
     and expects `'tcw.work/x' names an item of project 'a', and --project
     keeps only project 'b'; give one of them`.
   - #2: `tests/test_tree_parent_missing.py` (`SHOWING_ONLY` becomes
     `showing only the declarations of project 'app' itself`) and
     `tests/test_scope_trees.py:229`, `:509` (`showing only the declarations
     of project 'desktop' itself`).
   - #3: `tests/migrate/test_migrate_overrides.py:178` expects `the
     .tcw/tcw-migration.yaml of project 'core' gives auth/gone, which 'core'
     no longer has`.
   - #4: `tests/migrate/test_migrate_overrides.py:132-133` expects a line
     starting `  D3 <store>/auth/login/tcw-capability.yaml: lists no
     prependedDocs or appendedDocs while the original, auth/login of project
     'core', does`.
   - #5: `tests/migrate/test_migrate_locations.py:172` expects `  B7
     ../docs/work: the work store is the work store of project 'ws'`.
   - #6 and #7: new cases beside that test expect `the work store is inside
     the work store of project 'ws' (` and `the work store of project 'ws'
     (` ... `) is inside the work store` respectively (the plan gives the
     fixtures).
   - #8: `tests/test_combine.py:205` expects the whole warning with `nothing
     from 'cc'; to choose for yourself`, and
     `tests/test_overrides_by_path.py:536` expects `nothing from 'cc';`.
3. The three guide lines read exactly as listed under Design, and
   `grep -rn "''s" docs/guide` prints nothing.
4. The new guard test fails when a line containing `'{x}''s` is added to any
   `tcw/` Python file (checked once by hand, by adding such a line and
   running the test, then removing it), and passes on the finished tree.
5. Nothing else changes wording: `git diff` of the implementation touches
   only the eight messages, the tests and guide lines listed here, the new
   tests, and this item's changelog and release-notes entries.
6. The full suite passes when run as CI runs it, bare `pytest`.
7. `docs/changelogs/upcoming/<folder>.md` and
   `docs/release-notes/upcoming/<folder>.md` exist, named by this item's
   folder name, and say the wording changed.

### Coverage

The Design numbers the eight messages; each is crossed with the criteria
that reach it.

| #   | AC 1 (no pattern in code) | AC 2 (exact wording)                         | AC 3 (guides)                                   | AC 4 (guard)            |
| --- | ------------------------- | -------------------------------------------- | ----------------------------------------------- | ----------------------- |
| 1   | grep                      | new `not_its_project` test                   | n/a: no guide quotes it (sweep of `docs/guide`) | guard test              |
| 2   | grep                      | `test_tree_parent_missing.py`, `test_scope_trees.py` | `docs/guide/multi-repo.md:291`          | guard test              |
| 3   | grep                      | `test_migrate_overrides.py:178`              | n/a: no guide quotes it (sweep of `docs/guide`) | guard test              |
| 4   | grep                      | `test_migrate_overrides.py:132`              | n/a: no guide quotes it (sweep of `docs/guide`) | guard test              |
| 5   | grep                      | `test_migrate_locations.py:172`              | n/a: no guide quotes it (sweep of `docs/guide`) | guard test              |
| 6   | grep                      | new B7 "inside" case                         | n/a: no guide quotes it (sweep of `docs/guide`) | guard test              |
| 7   | grep                      | new B7 "contains" case                       | n/a: no guide quotes it (sweep of `docs/guide`) | guard test              |
| 8   | grep                      | `test_combine.py:205`, `test_overrides_by_path.py:536` | `taxonomy-and-capabilities.md:353`, `linking-and-validation.md:278` | guard test |

## Risks

- **A script matching the old text.** Low: the lines are for people, on
  standard error. The release notes say the wording changed.
- **The new B7 test fixtures for #6 and #7.** Checked at spec time with a
  throwaway test outside the repository: the existing fixture of
  `tests/migrate/test_migrate_locations.py:165-173` with `app`'s work path
  set to `../docs/work/inner` prints `B7 ../docs/work/inner: the work store
  is inside 'ws''s work store <absolute path>` (#6), and with `../docs` it
  prints `B7 ../docs: 'ws''s work store <absolute path> is inside the work
  store` (#7, alongside the same line for `ws`'s taxonomy and capabilities
  stores); both exit 3. The path is absolute, so the tests match the text
  around it, not the path.
- **The guard catching a legitimate `''s` later**, for example an empty
  string literal next to an `s`. Unlikely in this codebase (none today); the
  failure message names the line, and the guard can be narrowed then.

## Notes

The QA plan this stage would post as a comment is in
`resources/qa-plan.md`, for the session that moves the item to post with
`tcw work comment`; this run was told not to post comments.
