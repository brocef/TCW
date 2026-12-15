# Implement round 1

This item changes TCW's own code, so it was worked in the worktree on branch
`fix/TCW-158` without driving the lifecycle through the `tcw` CLI; the lead
session moves the ticket.

## What was done

1. **Tests first** (`tests/test_overrides_by_path.py`, section "TCW-158").
   Ten tests, the plan's eight plus two (see "What the plan got wrong"):
   - `test_an_override_naming_its_original_as_parent_is_an_error` (AC 1)
   - `test_an_override_naming_a_grandparents_copy_as_parent_is_an_error` (AC 2)
   - `test_a_term_override_naming_its_original_as_parent_is_an_error` (AC 3)
   - `test_an_override_naming_another_capability_as_parent_passes` (AC 4)
   - `test_a_same_path_parent_in_an_unrelated_project_is_not_the_object_itself` (AC 5)
   - `test_a_missing_source_does_not_crash_the_parent_rule` (spec Risks, UC-6)
   - `test_a_source_that_cannot_be_read_does_not_crash_the_parent_rule` (spec Risks)
   - `test_taxonomy_add_flat_refuses_a_parent_naming_the_term_it_overrides` (AC 6)
   - `test_taxonomy_add_without_flat_refuses_a_parent_naming_the_term_it_overrides`
   - `test_taxonomy_add_still_writes_an_override_without_a_parent` (AC 7)

   Run against the unchanged code, the AC 1, 2, 3 and 6 tests, and the
   test without `--flat`, failed for the
   reason the bug describes: `tcw validate` exited 0 with
   `0 errors, 0 warnings, 0 unresolved`, and `tcw taxonomy add --flat` exited
   0 having written `docs/taxonomy/login/tcw-taxonomy.yaml` and printed
   `child.taxonomy/login overrides base.taxonomy/login`. The other five passed
   on the unchanged code and are kept as guards; the two source tests record
   the unchanged code's answer (exit 0 with an `unresolved` parent finding for
   a missing source; exit 1 with the YAML parse error for a broken one).
2. **Validate's rule** (`tcw/store/fs.py`, `FsTreeStore._parent_findings`):
   a `parent` is "the object itself" when it equals the object's full
   identifier, or when it has the object's id-path and is a member of
   `chain(id_path)`. The chain comes from a new `_chain_or_empty`, which
   returns an empty list when the chain cannot be built (the same exception
   tuple `_refuse_parent_loop` catches). The finding's text is unchanged,
   `parent names the object itself`, and the parent is not then resolved, so
   one line is printed. The docstring names the override case.
3. **`tcw taxonomy add`'s refusal** (`FsTaxonomyStore.add`): at an inherited
   path, a `--parent` that is a member of `chain(full)` raises
   `UsageError("parent names the term itself")`, exit 2, before
   `_add_override` writes anything.
4. **Documentation and records**: see below.
5. **QA plan, run by hand** in scratch folders with this branch's `tcw`
   (two git repositories, `base` and `child`, `child` naming `base` under
   `parents:`):
   - Scenario 1: `error: docs/capabilities/auth/login: parent names the object itself`, exit 1.
   - Scenario 2 (parent `base.capabilities/auth/session`): `0 errors`, exit 0.
   - Scenario 3: `tcw taxonomy add: parent names the term itself`, exit 2;
     no `docs/taxonomy/login`, `git status` clean, `tcw validate` exit 0.
   - Scenario 4: writes the override, prints
     `child.taxonomy/login overrides base.taxonomy/login`, exit 0.
   - Extra: the same command as scenario 3 without `--flat`: refused the
     same way with this branch; with the installed `tcw` 4.3.0 it printed
     `not nested: base.taxonomy/login belongs to project 'base' ...` and
     wrote `docs/taxonomy/login/tcw-taxonomy.yaml` with
     `parent: base.taxonomy/login`.

## Test result

Full suite, bare pytest from the worktree root (run by the coordinating session after the pause): `9297 passed, 115 skipped in 1387.53s`, no failures.

## What the plan or spec got wrong

- **The spec's Reproduction is wrong about `add` without `--flat`.** It says
  that without `--flat`, `add` nests the new term inside `login`, as
  `login/login`, which is not an override. It does not: another project's
  term is never nested into (the "not nested" message), so the term is made
  at the top, at `login`, the inherited path, and the same bad override is
  written. The fix's condition does not name `--flat`, so it refuses both
  forms; a test for the form without `--flat` was added, red on the
  unchanged code. The QA plan's scenario 3 holds as written; the guide,
  changelog and release note say `tcw taxonomy add`, not only `--flat`.
- **The plan's missing-source test did not reach the new code.** As written
  (an own capability with a parent at a different path), the new test never
  calls `chain`, because it only does when the parent has the object's own
  id-path. The test now gives the override a parent at its own path in the
  missing project. Even so, `chain` does not raise for a missing source: it
  returns the members it can read. Removing `_chain_or_empty`'s `try` left
  that test green.
- **So a second test was added**, with a source whose state file does not
  parse, where `chain` does raise (`yaml.parser.ParserError`, checked
  directly). There, though, `tcw validate` as a whole already stops on the
  broken file before or after the parent rule (exit 1, the parse error on
  standard error), both on `main` and on this branch, and also with the
  `try` removed. The guard in `_chain_or_empty` is therefore defensive: no
  command path found here reaches it with a chain that raises. It is kept
  because `_parent_findings` is shared and `chain` can raise, and the test
  pins validate's answer for that case to the one it gave before. The spec's
  sentence that a view that cannot be built "is reported as a could-not-check
  finding" is true for a missing source but not for a broken state file in a
  source, which stops validate with the parse error; that is existing
  behaviour, not changed here.
- Nothing else: the code matched the spec's line references, and the
  docstring of `_refuse_parent_loop` still describes what it does.

## Records changed

As `capabilities.yaml` declares, each `description.md`:

- `tcw.capabilities/capabilities/validate-capabilities`: an override whose
  `parent` names the capability it overrides, or any copy further up, is an
  error, `parent names the object itself`.
- `tcw.capabilities/taxonomy/validate-the-taxonomy`: the same for a term.
- `tcw.capabilities/taxonomy/override-an-inherited-term`: a `--parent`
  naming the inherited term itself, or a copy further up, is refused (exit 2)
  and nothing is written.

No standing record contradicts these; `tcw validate` in this repository
reports `0 errors, 0 warnings, 0 unresolved`.

## Documentation entries

- **Guide-Topic-Change**: `docs/guide/linking-and-validation.md`, the row for
  this finding now reads "... that names the object itself, or, in an
  override, the object it overrides" (AC 9).
  `docs/guide/taxonomy-and-capabilities.md`, the bullet on `tcw taxonomy add`
  at an inherited path, says a `--parent` naming the inherited term itself is
  refused with exit code 2.
- **Any-Code-Change**: `docs/changelogs/upcoming/TCW-158-tcw-validate-reports-nothing-for-a-hand-written-override-whose-parent-is-its-own-original.md`.
- **Public-API**: `docs/release-notes/upcoming/TCW-158-tcw-validate-reports-nothing-for-a-hand-written-override-whose-parent-is-its-own-original.md`.
  `README.md` and `examples/` do not describe this; no change.
- **Skill-Driven-Component**: `skills/taxonomy/SKILL.md` describes
  `--parent` and `--flat` but says nothing about an override's parent, and
  `skills/capabilities/SKILL.md` nothing either; what an agent must do does
  not change, so no change.
- Not fired: Contributor-Workflow-Change, Documentation-Layout-Change,
  Jira-Change, Configuration-Key-Change, Project-Setup-Change.

## Rejections answered

None; this is the first round.

## Autonomous decisions

Copied from the spec:

- Question: should this item also make `tcw taxonomy add --flat` refuse a
  parent naming the term it overrides (Design 3), though the request names
  only validate? / Advisor 1 (a separate Opus agent) said: yes, fold it in. /
  Advisor 2 (Codex) said: yes, fold it in. / Chosen: fold it in, with a test
  beside the validate tests that the command refuses and writes nothing. /
  Why: both agreed; otherwise this item would leave a command that writes
  the very record validate now rejects.
- (Spec Design 2, marked Decision) Keep validate's wording
  `parent names the object itself` rather than `set --parent`'s
  `parent names the capability itself`, since the rule is shared by both
  stores.

Made during this round:

- Question: the plan's missing-source test never reached the new code; what
  should guard the "chain cannot be built" path? / Options: keep the plan's
  test as written; change it to a same-path parent; also add a broken-source
  test. / Chosen: change it to a same-path parent and add a broken-source
  test that pins validate's existing answer. / Why: the plan's version proved
  nothing about the new code; the broken-source case is the one where `chain`
  actually raises.
- Question: should the `tcw taxonomy add` refusal also apply without
  `--flat`? / Options: only with `--flat`; whenever the path is inherited. /
  Chosen: whenever the path is inherited and the parent is in its chain, as
  the plan's code says. / Why: contrary to the spec, the form without
  `--flat` writes the same override (see above), so it is the same mistake.
