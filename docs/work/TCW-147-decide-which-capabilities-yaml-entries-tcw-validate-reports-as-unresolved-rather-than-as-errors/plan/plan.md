# Plan — Decide which capabilities.yaml entries tcw validate reports as unresolved rather than as errors

Follows [the spec](../spec/spec.md); "AC n" is its acceptance criterion n,
"case n" a row of its Problem 2 table. Written in an autonomous run;
decisions taken in the requester's place are in the spec, each marked
**Decision**.

This item changes TCW's own code, so from step 1 on the lifecycle is worked by
hand (this repository's `CLAUDE.md`): move the ticket to `implement` before
step 1, and do yourself what the move's checks would have done.

Each step writes its tests first and sees them fail for the reason given.
Run the suite as CI does, with bare `pytest`.

## Step 1 — the reader says why it could not check (tests, then code)

Tests, in `tests/work/test_gates.py`, using its fixtures `app_and_server`,
`app_overriding_core` and helper `production_reader`:

- Extend `test_ac12_a_project_not_on_this_machine_could_not_be_checked`
  (`:296`): the answer's `absent` is `True` (case 1a).
- Extend `test_a_term_of_a_project_not_on_this_machine_could_not_be_checked`
  (`:406`): `absent` is `True` (case 1a, term).
- Extend `test_ac31_an_own_override_whose_parent_is_missing_is_not_checked`
  (`:380`): `absent` is `True`, and `cause` is an `InheritedUnavailable`
  whose `reason` is `"missing"` (case 1c).
- New `test_an_inherited_project_with_unreadable_parents_is_not_absent`
  (case 1d): as the test above, but the parent project's folder is kept and
  its `.tcw/tcw-config.yaml` replaced with `a: [unterminated\n`; the answer
  is `Unchecked` with `absent` `False`, and `cause` is an
  `InheritedUnavailable` whose `reason` is `"unreadable"`. This guards
  against setting `absent` from the exception type alone.
- Extend `test_a_project_with_no_ledger_says_to_name_the_ledgers_project`
  (`:310`): `absent` is `False` (case 2).
- New `test_another_project_with_no_ledger_is_not_absent` (case 3):
  `make_project(tmp_path, "app", config={})` and a `noledger` project made
  the same way with no capabilities store, placed in `app`'s manifest
  (`write_manifest`); `production_reader(app).capability(
  "noledger.capabilities/x")` is `Unchecked` with `absent` `False`.
- New `test_an_unreadable_ledger_is_not_absent` (case 4): in
  `app_and_server`, write `server/docs/capabilities/x/tcw-capability.yaml`
  as `a: [unterminated\n`; the answer for `server.capabilities/x` is
  `Unchecked` with `absent` `False`.
- New `test_a_ledger_in_an_unfetched_repository_is_absent` (case 1b, AC 2):
  a project whose `.tcw/tcw-config.yaml` declares its capabilities store in a
  repository that is not provisioned. Build it as the existing tests of
  `StoreNotProvisioned` do (find them with `grep -rn "has not been
  provisioned" tests`, and reuse their helper rather than writing a new
  one). Two assertions: named from another project, the answer is `absent`;
  named by the project itself (`production_reader(that_project)`), the
  answer is `absent`, and its reason contains `has not been provisioned
  here` and not `keeps no capabilities ledger`. The second fails on `main`
  for the reason the spec's Problem 3 gives.

All fail on `main` (`Unchecked` has no `absent`). Then, in
`tcw/work/gates.py`:

1. `Unchecked` (`:44`) gains `absent: bool = False` and
   `cause: Exception | None = None`, and its docstring a sentence: `absent`
   is true when what could not be read is not on this machine (a project, a
   store's repository, or a project the owner inherits from), the one case
   `tcw validate` reports as unresolved; `cause` is the exception the answer
   was built from, kept with its type.
2. New `_unchecked_from(error: Exception) -> Unchecked`, returning
   `Unchecked(str(error), absent=…, cause=error)`: `absent` is true for
   `isinstance(error, (Unreachable, StoreNotProvisioned))`, and for an
   `InheritedUnavailable` only when `error.reason == "missing"` (the
   attribute set at `tcw/store/base.py:877`; `"unreadable"` and `"store"`
   stay `absent` false). Import `StoreNotProvisioned` from
   `tcw.store.base`. Use it at the `except Unreachable` site (`:374-375`) and
   at every `except _READ_ERRORS` site (`:378-379`, `:403-404`, `:416-417`,
   `:429-430`, `:442-443`).
3. The term lookup (`:448-449`): `Unchecked(found.message, absent=True)` for
   `UNRESOLVED`.
4. `_open_or_reason` (`:461`) returns `(None, error)` (the exception itself)
   instead of its text; `project_reader` (`:471`) stops discarding it (today
   `own, _ = …` and `taxonomy, _ = …`, `:477-478`) and passes both own-store
   problems to `ledger_reader`, which stores them. `route_capability_path`
   gains a keyword `own_problem: Exception | None = None`: when `own is None`
   and `own_problem` is not None, return `_unchecked_from(own_problem)`
   instead of the "keeps no capabilities ledger" answer. `_LedgerReader.term`
   does the same for the taxonomy (`:438-439`). Fix `project_reader`'s
   docstring so it describes this. Callers of `route_capability_path` other
   than `_LedgerReader` (`grep -rn route_capability_path tcw tests`) keep
   working because the keyword defaults to None.

Done when the tests above and all of `tests/work/test_gates.py` pass.

## Step 2 — one function decides the severity

Test, in `tests/work/test_gates.py`: `test_problem_level` — `problem_level`
of `_unchecked("x", Unchecked("r", absent=True))` is `"unresolved"`; of
`_unchecked("x", Unchecked("r"))` is `"error"`; of a plain string such as
`"x: declared new but not in the ledger"` is `"error"`.

Then in `tcw/work/gates.py`: `_UncheckedProblem` gains a constructor taking
`absent` and storing it as an attribute (a `str` subclass with `__new__`);
`_unchecked` passes `answer.absent`; new public
`problem_level(problem: str) -> str` as the spec's Mechanism 2 says, with a
docstring naming its three callers. Drift (`:330-333`) is untouched and
still passes its tests.

## Step 3 — the three callers (tests, then code)

Tests:

- `tests/work/test_validate_work.py`, beside
  `test_references_into_other_projects` (`:52`), using `make_project`,
  `write_item` and `by_severity`:
  `test_an_entry_into_a_project_not_on_this_machine_is_unresolved` (AC 1).
  Project `p`; a project `noledger` with no capabilities store; `p`'s
  manifest placing `ghost` at `../ghost` (no folder) and `noledger` at
  `../noledger`; an item at `request` whose `capabilities.yaml` lists
  `ghost.capabilities/a/b`, `noledger.capabilities/a/b`, and, under
  `taxonomy: changed:`, `ghost.taxonomy/t`. `findings(p)`: the two `ghost`
  entries are among `by_severity(..., "unresolved")` with their messages
  containing `could not be checked: project 'ghost' is not on this
  machine`; the `noledger` entry is the one `error` at the item's
  `capabilities.yaml`. Fails on `main` (all three are errors).
- Same file, `test_an_entry_naming_its_own_ledgerless_project_is_an_error`
  (AC 4): `make_project` with no capabilities store, an entry
  `p.capabilities/x`; one `error` containing `keeps no capabilities ledger`.
  Passes on `main` and after.
- `tests/test_validate_target.py`: one test running the one-item check
  (`validate` with `ValidationTarget("work", <folder>)`, as the file's
  other tests call it) over the item from the first test; the same
  severities (AC 7). Fails on `main`.
- `tests/work/jira/test_jira_validate_remote.py`, beside
  `test_records_problems_mid_work_only` (`:160`):
  `test_an_entry_into_a_missing_project_is_unresolved_with_remote` (AC 6).
  In the `clean` fixture, `write_manifest(clean.root, {"ghost": "../ghost"})`,
  the open item's `capabilities.yaml` `changed: [ghost.capabilities/a/b]`;
  `remote(...)` exits 0 and has a line starting
  `unresolved: tcw.work/<open>:`. Fails on `main`. The existing
  `test_records_problems_mid_work_only` (case 2) keeps passing as an error.
- `tests/work/test_gates.py` or the advance tests: one test that
  `records_gate` still returns the `ghost` entry as a problem (AC 8). Passes
  on `main` and after; it guards Goal 4.

Then:

- `tcw/validate.py`, both sites, each of which hard-codes `"error"` today:
  the one-item check, `:835-837`
  (`Finding("error", str(layout.capabilities_file(item.slug)), message)`),
  and the full run, `:924-926` (`Finding("error", str(path), message)`).
  Replace each `"error"` with `problem_level(message)`; import
  `problem_level` with `records_problems` (`:774`, `:865`). After the change,
  `grep -n 'Finding("error"' tcw/validate.py` shows neither site, and
  `grep -n problem_level tcw` shows exactly the three callers and the
  definition: the one shared classification, used everywhere.
- `tcw/work/jira/remote.py:576-577`: replace `run.error(str(item.slug),
  message)` with `run.findings.append(Finding(problem_level(message),
  str(item.slug), message))`; import it with `records_problems` (`:534`).

Done when the tests above and `pytest tests/work tests/test_validate*.py`
pass.

## Step 4 — Documentation Sync

Evaluate every documentation entry (`tcw work docs`); the ones that fire:

- **Guide-Topic-Change** — `docs/guide/linking-and-validation.md:251-257`:
  replace "and an entry that could not be checked because its project is not
  on this machine, which here is an error rather than unresolved" with: an
  entry naming the item's own project when it keeps no ledger, or another
  project that keeps none, or a ledger that cannot be read, is an error; an
  entry that could not be checked because its project, its ledger's
  repository, or a project the ledger inherits from is not on this machine
  is **unresolved**. Also the Jira bullet list just above (`:236-250`): say
  `--remote` reports these the same way. `docs/guide/taxonomy-and-capabilities.md:788-792`:
  the same rule in one sentence, keeping the gate's sentence as it is.
- **Project-Setup-Change** — `docs/development/use-cases.md`, UC-6
  (`:426-428`): the requirement already says this; add nothing unless the
  wording no longer matches, and confirm UC-6's "Known gaps" stays "none
  recorded".
- **Any-Code-Change** — new
  `docs/changelogs/upcoming/TCW-147-decide-which-capabilities-yaml-entries-tcw-validate-reports-as-unresolved-rather-than-as-errors.md`,
  `## Changed`: `Unchecked.absent`, `problem_level`, the three callers;
  `## Fixed`: `project_reader` no longer reports an unfetched own ledger as
  "keeps no capabilities ledger".
- **Public-API** — new
  `docs/release-notes/upcoming/TCW-147-decide-which-capabilities-yaml-entries-tcw-validate-reports-as-unresolved-rather-than-as-errors.md`:
  plainly, that `tcw validate` (and `--remote`) no longer fails because a
  work item names a capability in a project that is not on this machine.
- **Skill-Driven-Component** — `skills/capabilities/SKILL.md` and
  `skills/work/SKILL.md`: check for a statement that such an entry fails
  validate; change it if found.
- **Jira-Change** — `docs/guide/jira.md`: check whether it describes
  `--remote`'s records findings; change it if it states the old severity.
- Not fired: Contributor-Workflow-Change, Documentation-Layout-Change,
  Configuration-Key-Change; `README.md` and `examples/` do not describe this.
- Capability records (the item's `capabilities.yaml`):
  `cli/validate-a-project` — after "its `capabilities.yaml` is checked for
  paths that cannot be right", add the unresolved rule, and in the Jira
  paragraph, that `--remote` reports it the same way.
  `work/declare-capability-changes-in-a-child-projects-ledger` — after the
  sentence on `tcw validate`, add that an entry whose project is not on this
  machine is reported there as unresolved, while the gate still refuses it.

Done when `tcw validate` in this repository reports no error and the full
suite passes with bare `pytest`.

## Verification

- Run the QA plan's scenarios 1–3, 5 and 6 by hand in scratch folders.
- Scenario 4 (`--remote` against a real Jira) is covered by the fake-Jira
  test of step 3; run it against the live test project only if one is
  available, and say so in the implement round if it was not.
