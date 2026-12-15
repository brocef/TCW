# Spec — Make capabilities add refuse a Partial or Blocked status without Gaps, instead of writing a record validate rejects

## Capability changes

Changed (declared in `capabilities.yaml`; nothing new or removed):

- `tcw.capabilities/capabilities/add-a-capability` — `add` takes
  `--field K=V`, repeatable, as `set` does; and a status that requires a
  field (`Partial` requires `Gaps`, `Blocked` requires `Blocked by`) is
  refused when that field is not given, writing nothing.

No taxonomy term changes.

## Reproduction

Run on 2026-12-15 with the checkout at `90ce0fb3` (`tcw 4.3.0`, which imports
from this checkout), on macOS, in a scratch project made with
`tcw project new --id demo`:

```
$ tcw capabilities add area/thing "A thing" --status Partial
wrote docs/capabilities/area/thing/tcw-capability.yaml
wrote docs/capabilities/area/thing/description.md
demo.capabilities/area/thing
exit 0
$ tcw capabilities add area/b "B" --status Blocked
wrote docs/capabilities/area/b/tcw-capability.yaml
wrote docs/capabilities/area/b/description.md
demo.capabilities/area/b
exit 0
$ tcw validate
2 errors, 0 warnings, 0 unresolved
error: docs/capabilities/area/b/tcw-capability.yaml: Blocked requires Blocked by
error: docs/capabilities/area/thing/tcw-capability.yaml: Partial requires Gaps
exit 1
$ tcw capabilities add area/c --status Partial --field Gaps=x
tcw capabilities add: error: unrecognized arguments: --field
exit 2
```

Expected: the first two commands either write a record `tcw validate`
accepts, or are refused with nothing written and a message saying what is
missing and how to give it.

## Problem

- `tcw validate` requires a field for two statuses. In
  `FsCapabilitiesStore._field_findings` (`tcw/store/fs.py:3743-3746`), on the
  fields as the project sees them, `Status: Partial` without a `Gaps` key is
  the error "Partial requires Gaps", and `Status: Blocked` without a
  `Blocked by` key is "Blocked requires Blocked by". The check looks only at
  whether the key is present; an empty value never reaches a record, because
  a write turns an empty value into "clear the field".
- The store's `add` (`tcw/store/fs.py:3221-3277`) already accepts a `fields`
  dictionary, validates it before writing (`_validate_fields`, called at
  `:3254`; reference values such as `Blocked by` are resolved and a dangling
  one refused, `_stored_forms`, `:3469-3504`), and merges it over the status
  (`:3260-3268`). It never checks the status against the fields it requires.
- The command `tcw capabilities add` (`tcw/capabilities/cli.py:285-309`)
  offers `--status` with every status (`:299`) but no option to give a field,
  and `_add` (`:98-106`) calls the store's `add` without `fields`. So there is
  no single command that makes a valid `Partial` or `Blocked` capability: the
  only route is `add` and then `tcw capabilities set <path> --field ...`.
- The capabilities skill already tells agents to give the gap with
  `--field Gaps=<text>` when adding a `Partial` capability
  (`skills/capabilities/SKILL.md:71`, the "New capability" bullet). That
  option does not exist on `add`, so an agent following the skill gets an
  argparse error (exit 2), shown in the reproduction above.
- The taxonomy axis already has the rule this item asks for: its store's
  `add` refuses a Feature with no vocabulary before writing
  (`tcw/store/fs.py:2639`, with the comment at `:2635-2637`: "The same rules
  `check` applies, so a term that `add` accepted never fails the very next
  `check`"). Capabilities have no equivalent.
- The web app's create route (`create_capability`,
  `tcw/serve/records.py:303-319`) calls the same store `add`. Its create form
  sends path, name, status and body only, with a Status selector offering
  every status (`web/client/src/ui/app.tsx:1056-1062`,
  `web/client/src/ui/content-views.tsx:799-804`); it has no input for `Gaps`
  or `Blocked by`. The route answers with the saved record's validation
  findings as `warnings` (`checked`, `tcw/serve/records.py:117-127`), so the
  web app does show "Partial requires Gaps" after the save; it is not silent.

## Goals

1. `tcw capabilities add` accepts `--field K=V`, repeatable, with the same
   meaning and the same errors as on `tcw capabilities set`, so `Gaps`,
   `Blocked by` and every other capability field can be given at creation.
2. `tcw capabilities add` with a resulting status of `Partial` and no `Gaps`,
   or `Blocked` and no `Blocked by`, is refused with exit 2, writes nothing,
   and says which field is missing and the option that gives it.
3. The rule that says which status requires which field is written once and
   used by both `tcw validate` and the refusal, so the two cannot drift.
4. The capabilities skill's instruction to give `--field Gaps=<text>` with
   `add` becomes true.

## Non-goals

- `tcw capabilities set --status Partial` (or `Blocked`) on an existing
  record: it also leaves a record validation rejects, but editing in two
  `set` commands (status first, then the field) is a normal way to edit, and
  the request leaves it out. Unchanged.
- What the web app's create form and its `POST /api/capabilities` route do.
  The form has no input for either field, so refusing there would make a
  `Partial` or `Blocked` capability impossible to create on the page; the
  route already reports the finding as a warning with the save. Its behavior
  is unchanged; its one code change is to turn the new check off by name
  (see Design 3).
- Adding `Gaps` and `Blocked by` inputs to the web create form. A follow-up
  idea, not in scope: with them, the web route could drop its exception.
- Which statuses require which fields, and the words of the two validation
  findings. Unchanged.
- The existing example projects under `examples/`: their records are files
  checked in whole, already valid, and no README there shows the two-command
  form (checked: `grep -rn "Gaps" examples/*/README.md` finds only prose at
  `examples/unary/README.md:65`). Unchanged.
- Dedicated options such as `--gaps` or `--blocked-by`. `--field` is the one
  way fields are given on `set`; adding a second spelling for two of ten
  fields is not needed.

## Design

1. **The rule, written once.** A mapping in `tcw/store/base.py`, beside
   `CAP_STATUSES` and `CAP_FIELDS` (`:1271-1277`), says that `Partial`
   requires `Gaps` and `Blocked` requires `Blocked by`. A small function
   beside it takes a capability's fields and returns the missing-field
   messages, worded exactly as today ("Partial requires Gaps", "Blocked
   requires Blocked by"). `_field_findings` (`tcw/store/fs.py:3742-3746`)
   uses it in place of its two `if` lines, so validation's output does not
   change by a character.

2. **The store's `add` checks by default.** `FsCapabilitiesStore.add` always
   applies the rule of step 1 to the fields it is about to write (the merged
   `meta`, after the status and the given fields are combined and cleared
   values dropped, `tcw/store/fs.py:3257-3268`) and raises `UsageError`
   (exit 2) before `_write_entry` (`:3276`). It gains a keyword-only argument,
   `allow_incomplete: bool = False`; only a caller that passes
   `allow_incomplete=True` by name skips the check. The check is on unless
   turned off because a check that is off unless turned on is skipped,
   without anyone noticing, by every new caller (a script, a skill, a future
   command). The taxonomy store already follows the same rule: its `add`
   refuses for every caller what `check` would reject (`tcw/store/fs.py:2639`). The message names the missing field and how to
   give it, for example:

   `Partial requires Gaps: give it with --field 'Gaps=<what is missing>'; nothing was written`

   and for `Blocked`, `--field 'Blocked by=<capability>'`. It sits after every
   existing refusal, including `_validate_fields`, so a dangling `Blocked by`
   is still reported as a dangling reference, and a path already taken is
   still "already exists" (exit 3).

3. **Only the web create route turns the check off.** `tcw capabilities add`
   uses the default, so it refuses. The web app's create route
   (`create_capability`, `tcw/serve/records.py:312`) passes
   `allow_incomplete=True`, with a comment saying why: its form has no input
   for `Gaps` or `Blocked by`, and the route already saves the record and
   reports "Partial requires Gaps" (or the `Blocked` finding) as a warning.
   The reason for the exception is to keep the web app's working
   create-then-edit flow: a person creates the capability on the page, sees
   the warning, and fills in the field by editing it. Refusing there instead
   would make `Partial` and `Blocked` impossible to save from the page, which
   would be a regression. The three tests that make such records through the
   store to test validation (`tests/test_findings_type.py:44`,
   `tests/test_validate_target.py:101-102`, `tests/serve/test_records.py:191`)
   pass `allow_incomplete=True` too; they are not a reason for the
   exception, since a test can also write an invalid record's files
   directly. Putting the check in the store, rather than in the command's own
   code, means it runs on the exact fields that would be written, with the
   store's merging rules, and not on a second copy of them.

4. **`--field` on `add`.** The `add` parser (`tcw/capabilities/cli.py:285-309`)
   gains `--field K=V` with `action="append"`, worded as `set`'s
   (`:318-321`). `_add` builds the fields with the existing `_fields` helper
   (`:116-138`), which already turns `--status` into a `Status` field,
   refuses a key given twice and a `--field` with no `=`, and keeps an empty
   value as "clear". The fields go to the store's `add`, whose existing rule
   lets a given `Status` field win over its `status` argument. For that
   helper to work, `add`'s `--status` stops having
   an argparse default (`default="Missing"` at `:299`) and the store's own
   default of `Missing` (`tcw/store/fs.py:3221`) applies instead; the help
   text still says "default: Missing". So `--status Partial --field
   Status=Supported` is refused as "field 'Status' given more than once"
   rather than one silently winning.

5. **Documentation.** The `add-a-capability` record says `add` takes
   `--field` and refuses a status without the field it requires. The
   capabilities skill's existing sentence becomes accurate; it gains the
   `Blocked` case. The guide on taxonomy and capabilities shows one-command
   creation of a `Partial` capability where it shows `add`.

## Abstraction litmus test

No new operation. `add` is an existing capabilities-store operation; it gains
a check on the fields it is given, on unless a caller turns it off by name. Capabilities are repository
records (the second question of the litmus test: the repository owns them),
and the check reads only the fields being written, so any store holding
capabilities could make it. Nothing touches the work backend.

## Use cases

Dimensions touched: what one command leaves behind for `tcw validate`, and the
words a person or agent reads.

- **UC-1, UC-3, UC-4** (a project's own capabilities in one repository, a
  monorepo, or a store in another repository): `add` refuses or writes as
  described; where the store lives changes nothing, since the check reads
  only the fields given.
- **UC-2, UC-7** (inherited capabilities): `add` at an inherited path is
  already refused (`tcw/store/fs.py:3247-3252`), so the fields checked are
  always the new record's own. A `Blocked by` naming an inherited capability
  is resolved as `set` resolves it today.
- **UC-5, S-3** (work kept in Jira): not affected; no work item is read or
  written.
- **S-2** (harness): the rule lives in the CLI, so Claude Code, Codex and Pi
  see the same refusal; the skill change is wording only.
- **S-6** (unattended runs): an agent that today writes a `Partial`
  capability and then fails the `completed` gate's `tcw validate` instead
  gets exit 2 at once, with the option to use.
- **S-8** (half-finished): the refusal comes before any write, so nothing is
  left to finish.
- **S-9** (versions): no file format or key changes. A script that called
  `add --status Partial` and then `set --field Gaps=...` now fails at the
  first command; that is the point of the change, and the release notes say
  how to write it as one command.
- UC-6, UC-8, S-1, S-4, S-5, S-7, S-10, S-11: not affected; nothing here
  reads configuration, people, other machines, other families or version
  control.

Checklist: it looks only in the active project's store (1); writes only the
active project's own new record (2); reads another project only to resolve a
`Blocked by`, as `set` already does (3); passes the litmus test and does not
touch the work backend (4); assumes no person (5); needs no harness feature
(6); stops before writing (7); costs a single project nothing (8); changes no
format (9); is tested with a single project, which is the setup it changes
(10). No new setup was found, so `docs/development/use-cases.md` is not
changed.

## Acceptance criteria

In a project made with `tcw project new --id demo`, nothing piped on standard
input:

1. `tcw capabilities add area/thing "A thing" --status Partial` exits 2,
   prints a message on standard error containing `Partial requires Gaps` and
   `--field`, prints nothing on standard output, and
   `docs/capabilities/area/thing` does not exist afterwards (nor
   `docs/capabilities/area`, if it did not exist before).
2. `tcw capabilities add area/b --status Blocked` exits 2, its message
   contains `Blocked requires Blocked by` and `--field`, and
   `docs/capabilities/area/b` does not exist afterwards.
3. `tcw capabilities add area/thing "A thing" --status Partial --field
   "Gaps=Only in English"` exits 0, prints `demo.capabilities/area/thing`, and
   the state file holds `Status: Partial` and `Gaps: Only in English`.
4. With `area/thing` present, `tcw capabilities add area/b --status Blocked
   --field "Blocked by=area/thing"` exits 0 and the state file holds
   `Blocked by: demo.capabilities/area/thing`.
5. After 3 and 4, `tcw validate` exits 0 with no finding about either record.
6. `tcw capabilities add area/c --status Blocked --field "Blocked by=nowhere"`
   exits 2 with the existing dangling-reference message (containing
   `Blocked by → dangling identifier 'nowhere'`), and writes nothing.
7. `tcw capabilities add area/d --status Partial --field "Gaps="` exits 2 with
   `Partial requires Gaps` (an empty value clears, so the field is missing),
   and writes nothing.
8. `tcw capabilities add area/e --field Status=Partial --field Gaps=x` exits
   0 and writes `Status: Partial` and `Gaps: x`;
   `tcw capabilities add area/f --status Partial --field Status=Supported`
   exits 2 with `field 'Status' given more than once`.
9. `tcw capabilities add area/g`, `... --status Missing`, `... --status
   Supported` and `... --status Omitted` behave as today: exit 0, and the
   state file's `Status` is `Missing`, `Missing`, `Supported` and `Omitted`.
10. `tcw capabilities add area/h --status Supported --field Priority=P1`
    exits 0 and writes `Priority: P1`; `--field Bogus=1` exits 2 with the
    existing unknown-field message, writing nothing.
11. `tcw validate`'s findings for a record with `Status: Partial` and no
    `Gaps`, or `Status: Blocked` and no `Blocked by`, are word for word what
    they are today: the existing tests that assert them
    (`tests/test_capabilities.py:276`, `tests/test_findings_type.py:62,96`,
    `tests/test_validate_target.py:106`, `tests/test_overrides_by_path.py:1243`)
    pass unchanged.
12. `POST /api/capabilities` with `{"path": "x", "status": "Partial"}` still
    answers 201 and its `warnings` still include `Partial requires Gaps`
    (the web app's behavior is unchanged; its route passes
    `allow_incomplete=True`).
15. The store's `add`, called with no `allow_incomplete` argument,
    `status="Partial"` and no `Gaps`, raises `UsageError` naming
    `Partial requires Gaps` and writes nothing; with `allow_incomplete=True`
    it writes the record.
13. `tcw capabilities add --help` lists `--field K=V`, and still says the
    status defaults to `Missing`.
14. `skills/capabilities/SKILL.md` names `--field` for both `Gaps` (with
    `Partial`) and `Blocked by` (with `Blocked`) on `add`, and the
    `add-a-capability` record's description says both that `add` takes
    `--field` and that a status without the field it requires is refused
    with exit 2, writing nothing.

## Risks

- **A script that relied on the two-command form breaks.** Low: no caller in
  this repository's code, tests, evals or examples runs the command form
  with `Partial` or `Blocked` (checked with
  `grep -rn "Partial\|Blocked" tests evals scripts web/e2e`), and the fix for
  a script is to add one `--field` to the first command. Named in the
  release notes.
- **The command and the web app now differ.** The command refuses what the
  web app saves with a warning. This is chosen (Design 3) and recorded, and
  the difference is visible in code as the one named `allow_incomplete=True`
  with its comment. A later item can add the two fields to the web form and
  remove that argument (Non-goals).
- **A caller outside this repository that calls the store's `add` directly**
  with `Partial` or `Blocked` and no field now gets `UsageError`. That is the
  intended effect of the default; the fix is to give the field, or to pass
  `allow_incomplete=True` deliberately.
- **Dropping argparse's default for `--status`** changes what `_add` sees
  when `--status` is not given (None instead of `"Missing"`). The store's
  default covers it, and criterion 9 checks the result.

## Autonomous decisions

- Where the refusal applies / advisor 1 (a separate Opus agent) said: enforce
  it for the command with an exception for the web app, with the check on by
  default in the store and the web route turning it off explicitly / advisor
  2 (Codex) said: agreed, warned that a check off by default is easy for a
  new caller to overlook, and said to justify the web exception by the web
  app's create-then-edit workflow, not by test fixtures, since fixtures can
  write invalid records directly / chosen: on by default in the store; the
  web create route turns it off with `allow_incomplete=True` / why: every
  caller is covered unless it opts out by name, matching the taxonomy store's
  rule at `tcw/store/fs.py:2639`, while the web page keeps its working flow.
- Giving fields at creation with `--field` rather than dedicated options such
  as `--gaps` / decided without consulting; not significant.
- Leaving `tcw capabilities set --status Partial` unchanged / decided without
  consulting; not significant.
- Dropping argparse's default for `add --status` so a `Status` given twice is
  refused / decided without consulting; not significant.
- The wording of the refusal, naming the field and the `--field` option /
  decided without consulting; not significant.

## Notes

- The request's wording assumed the web app "is not affected in the same
  way". Checked: it is affected (it writes the record), but it reports the
  finding with the save, and its form cannot give the field; Design 3 says
  why it is left as it is.
- QA plan, to be posted on the ticket when the item is moved on (not posted
  by this spec's author, at the lead's instruction):

  ```
  QA plan

  Environment: a new, empty folder with `tcw` installed; run `git init`, then
  `tcw project new --id demo`. No accounts needed.

  1. Adding a Partial capability without saying what is missing is refused.
     Run `tcw capabilities add area/thing "A thing" --status Partial`.
     Expected: an error saying "Partial requires Gaps" and showing
     `--field 'Gaps=...'`; exit status 2; no folder docs/capabilities/area/thing.
  2. The same with Blocked. Run `tcw capabilities add area/b --status Blocked`.
     Expected: "Blocked requires Blocked by", exit 2, nothing written.
  3. One command makes a valid Partial capability. Run
     `tcw capabilities add area/thing "A thing" --status Partial --field "Gaps=Only in English"`,
     then `tcw validate`. Expected: the first prints demo.capabilities/area/thing;
     `tcw validate` passes with no errors.
  4. One command makes a valid Blocked capability. After 3, run
     `tcw capabilities add area/b --status Blocked --field "Blocked by=area/thing"`,
     then `tcw validate`. Expected: success, and validate passes.
  5. Other statuses are unchanged. Run `tcw capabilities add area/s --status Supported`
     and `tcw capabilities add area/m`. Expected: both succeed as before.

  Not tested: the web app's create page, which is deliberately unchanged
  (it still saves a Partial capability and shows the warning);
  `tcw capabilities set`, also unchanged.
  ```
