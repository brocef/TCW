# Implement round 1

The lifecycle was worked by hand for this round: the change edits TCW's own
code, so no `tcw work advance` was run and the ticket was not moved by this
session (the coordinating session moves it).

## What was done, step by step

**Step 1: the reader says why it could not check.** Tests first, in
`tests/work/test_gates.py`: the three existing tests for cases 1a (a
capability, a term) and 1c now assert `absent` (and for 1c, `cause` is an
`InheritedUnavailable` whose `reason` is `"missing"`); case 2's test asserts
`absent` is false; new tests for case 1d
(`test_an_inherited_project_with_unreadable_parents_is_not_absent`), case 3
(`test_another_project_with_no_ledger_is_not_absent`), case 4
(`test_an_unreadable_ledger_is_not_absent`) and case 1b
(`test_a_ledger_in_an_unfetched_repository_is_absent`, both from another
project and from the project itself). All failed on `main` because `Unchecked`
had no `absent`. One more new test,
`test_a_taxonomy_in_an_unfetched_repository_is_absent_for_its_own_term`,
failed on `main` for the spec's Problem 3 reason exactly: the answer was
`project 'far' keeps no taxonomy` for a taxonomy declared in a repository not
provisioned here.

Then `tcw/work/gates.py`: `Unchecked` gained `absent` and `cause`;
`_unchecked_from(error)` decides `absent` (`Unreachable`,
`StoreNotProvisioned`, or `InheritedUnavailable` with `reason == "missing"`)
and is used at every `except` site; the term lookup's `UNRESOLVED` answer is
`absent`; `_open_or_reason` returns the exception; `project_reader` passes the
own capabilities and taxonomy problems through `ledger_reader` to the reader;
`route_capability_path` takes `own_problem`, and `_LedgerReader.term` uses
`taxonomy_problem`, so an unopenable own store answers with its own reason.

Mutation check: with `absent` set from the `InheritedUnavailable` type alone,
`test_an_inherited_project_with_unreadable_parents_is_not_absent` went red;
restored, green.

**Step 2: one function decides the severity.** `test_problem_level` first
(failed with an ImportError), then `_UncheckedProblem` carries `absent`
(a `str` subclass with `__new__`), and `problem_level(problem)` answers
`unresolved` or `error`. Drift is untouched.

**Step 3: the three callers.** Tests first:
`test_an_entry_into_a_project_not_on_this_machine_is_unresolved` (AC 1),
`test_an_entry_naming_its_own_ledgerless_project_is_an_error` (AC 4, passes
before and after), `test_the_one_item_check_gives_the_full_runs_severities`
(AC 7), `test_an_entry_into_a_missing_project_is_unresolved_with_remote`
(AC 6), and `test_the_gate_still_refuses_an_entry_into_a_missing_project`
(AC 8, passes before and after). The AC 1, 6 and 7 tests failed on `main`
with every entry an error. Then `tcw/validate.py` (both sites) and
`tcw/work/jira/remote.py` build each finding at `problem_level(message)`.
`grep -n problem_level tcw` shows the definition and exactly those three
callers. The other users of `project_reader` (`tcw work advance` and
`discard`, `tcw capabilities drift`, the web app's save in
`tcw/serve/files.py`) do not assign a severity and are unchanged. `tcw/cli.py`
finds the "Jira unreachable" finding by `severity == "unresolved"` and
`where == backend.project`; the new unresolved findings are at an item slug,
so they cannot be mistaken for it.

**Step 4: documentation.** See "Documentation entries" below.

## Test result

Full suite, bare `pytest` from the worktree root with the worktree's own
virtual environment first on `PATH`, run after every change above:

`9298 passed, 115 skipped in 1176.13s (0:19:36)` (on the tree at commit
`238bbf6c`; only this round file was added after it).

## Hand checks (the QA plan's scenarios), with this branch's `tcw`

In a scratch folder, `p` (`tcw project new --id p`), `noledger`
(`tcw project new work --id noledger`), and `p`'s manifest placing `ghost`
(no folder) and `noledger`:

1. `changed: [ghost.capabilities/a/b]`: `unresolved:` for the entry,
   `0 errors, 0 warnings, 2 unresolved` (the second is the manifest entry
   itself), exit 0.
2. Adding `noledger.capabilities/a/b`: that line is `error: … keeps no
   capabilities ledger`, the `ghost` entry is still `unresolved`, exit 1.
3. `p.capabilities/a/b` with `p`'s capabilities folder removed: `error: …
   this project ('p') keeps no capabilities ledger; name the ledger's project
   in the entry …`, exit 1.
4. Not run against a live Jira; covered by the fake-Jira test of step 3.
5. With the item at `implement`, `tcw work advance --dry-run`: refused,
   `records gate: ghost.capabilities/a/b: could not be checked: …`, exit 3.
6. `app` inheriting capabilities from `core` and overriding `cli/x`, the item
   declaring `changed: [app.capabilities/cli/x]`: with `core`'s
   `.tcw/tcw-config.yaml` not valid YAML, `error: … whose parents could not be
   read …`, exit 1; with `core`'s folder removed, `unresolved: … which is not
   on this machine …`, exit 0.

## What the plan or spec got wrong

- **QA plan scenario 6 needs `inherit: [capabilities]`.** Written as a plain
  `parents: [core]` (inherit everything), `app` also inherits its
  configuration from `core`; when `core` is unreadable or missing,
  `open_backend` raises `InheritedUnavailable` and `tcw validate` skips every
  work check (TCW-109 Design 3.6), so the item's `capabilities.yaml` is never
  checked and neither expected line appears. With
  `parents: [{id: core, inherit: [capabilities]}]` both expected results
  appear (above). The spec's QA plan should say so when it is posted.
- **The plan placed the one-item test in `tests/test_validate_target.py`.**
  It is in `tests/work/test_validate_work.py` instead, beside the AC 1 test,
  because it reuses that test's setup helper; it calls
  `validate(p, target=ValidationTarget("work", …))` as the plan says.
- **Problem 3 also holds for the taxonomy.** The plan's step 1 item 4
  mentioned it; the spec's Problem 3 names only the capabilities ledger. The
  taxonomy case is fixed the same way and has its own test.
- **The guide line numbers.** The spec cites
  `docs/guide/taxonomy-and-capabilities.md:788-792`; on this branch the
  passage is at `:809-811`, as the coordinating session said.

## Records changed

- `docs/capabilities/cli/validate-a-project/description.md`: the work-items
  paragraph says which `capabilities.yaml` entries are unresolved and which
  stay errors; the Jira paragraph says `--remote` uses the same severities.
- `docs/capabilities/work/declare-capability-changes-in-a-child-projects-ledger/description.md`:
  an entry whose project, or its ledger's repository, is not on this machine
  is unresolved in `tcw validate`, while the gate still refuses it.

Both are the `changed:` entries of this item's `capabilities.yaml`; no status
changed. Checked against the standing records: the `unresolved` bullet of
`cli/validate-a-project` ("something declared that cannot be checked from
here: a project that is not on this machine, or a reference into one") already
agrees, and the gate paragraph of the second record is unchanged.

## Documentation entries

- Guide-Topic-Change: `docs/guide/linking-and-validation.md` (the
  `capabilities.yaml` bullet now lists the error cases and the unresolved
  cases, says `--remote` does the same, and that the gate still refuses);
  `docs/guide/taxonomy-and-capabilities.md` (one sentence before the
  planning-project example).
- Jira-Change: `docs/guide/jira.md`, the `--remote` paragraph.
- Skill-Driven-Component: `skills/capabilities/SKILL.md` said `tcw validate`
  reports an entry into a project not on this machine among what is wrong;
  it now says that one is unresolved and the gate still refuses it.
  `skills/work/SKILL.md` makes no such statement.
- Any-Code-Change: `docs/changelogs/upcoming/<folder>.md`.
- Public-API: `docs/release-notes/upcoming/<folder>.md`. `README.md` and
  `examples/` do not describe this.
- Project-Setup-Change: `docs/development/use-cases.md` UC-6 already states
  the requirement this meets; its "Known gaps" stays "none recorded". No
  change.
- Not fired: Contributor-Workflow-Change, Documentation-Layout-Change,
  Configuration-Key-Change.

## Rejections answered

None; this is the first round.

## Autonomous decisions

From the spec (copied):

- Question: should cases 1b (a ledger in a repository not fetched here) and
  1c (a missing inherited project) be `unresolved`, like case 1a? / Options:
  unresolved, or keep them errors because provisioning fixes them. / Chosen:
  both `unresolved`. / Why: both advisors agreed, and it matches UC-6.
- Question: is every `InheritedUnavailable` an absence? / Options: yes by
  type, or only when its `reason` is `"missing"`. / Chosen: only `"missing"`
  (case 1d stays an error). / Why: the type alone would hide broken files on
  this machine as "not here".
- Question: which places print records problems as errors? / Options: fix
  `--remote` only, or every caller. / Chosen: all three (both
  `tcw/validate.py` sites and `remote.py`) through `problem_level`. / Why: a
  site missed would report a different severity for the same entry.

Made in this round:

- Question: should an own taxonomy that cannot be opened get the same fix as
  an own capabilities ledger? / Options: capabilities only, as the spec's
  Problem 3 words it; or both. / Chosen: both (`taxonomy_problem`). / Why:
  the plan's step 1 item 4 asks for it, `_open_or_reason` already returned
  the taxonomy's reason and it was discarded the same way, and leaving it
  would report "keeps no taxonomy" for a taxonomy that is declared.
- Question: where should the one-item check's test live? / Options:
  `tests/test_validate_target.py` (the plan) or
  `tests/work/test_validate_work.py`. / Chosen: the latter. / Why: it reuses
  the AC 1 setup helper there instead of duplicating it.
- Question: how to make QA scenario 6 exercise the check? / Options: as
  written (inherit everything), or `inherit: [capabilities]`. / Chosen:
  `inherit: [capabilities]`. / Why: as written, the inherited configuration
  is undecided and `tcw validate` skips the work checks, which is existing,
  intended behaviour (TCW-109 Design 3.6) outside this item.
