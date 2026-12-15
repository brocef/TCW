# Plan — tcw validate reports nothing for a hand-written override whose parent is its own original

Follows [the spec](../spec/spec.md); "AC n" is its acceptance criterion n.
Written in an autonomous run; decisions taken in the requester's place are in
the spec, each marked **Decision**.

This item changes TCW's own code, so from step 1 on the lifecycle is worked by
hand (this repository's `CLAUDE.md`): move the ticket to `implement` before
step 1, and do yourself what the move's checks would have done.

Each step writes its tests first, runs them, and sees them fail for the
reason given before changing code. Run the suite as CI does, with bare
`pytest`.

## Step 1 — validate's tests, red

In `tests/test_overrides_by_path.py`, using its helpers `project`, `cap`,
`complete_cap`, `term` and `findings`:

- `test_an_override_naming_its_original_as_parent_is_an_error` (AC 1):
  `base = project(tmp_path, "base")`, `child = project(tmp_path, "child",
  "base")`; `complete_cap(base, "auth/login", "Login", "Supported")`;
  `cap(child, "auth/login", Status="Missing",
  parent="base.capabilities/auth/login")`. `tcw(["validate"], child)` exits 1;
  `findings` contains exactly one line starting
  `error: docs/capabilities/auth/login:`, and it is
  `error: docs/capabilities/auth/login: parent names the object itself`.
- `test_an_override_naming_a_grandparents_copy_as_parent_is_an_error` (AC 2):
  `grand`, `base` (parent `grand`), `child` (parent `base`);
  `complete_cap(grand, "auth/login", ...)`; `cap(base, "auth/login",
  Status="Partial", Gaps="g")` so the chain has three members;
  `cap(child, "auth/login", Status="Missing",
  parent="grand.capabilities/auth/login")`. Same assertion as above.
- `test_a_term_override_naming_its_original_as_parent_is_an_error` (AC 3):
  `term(base, "login", name="Login", kind="Vocabulary", description="")`;
  `term(child, "login", name="Login2", parent="base.taxonomy/login")`.
  Exit 1, the line `error: docs/taxonomy/login: parent names the object itself`.
- `test_an_override_naming_another_capability_as_parent_passes` (AC 4):
  as the first, plus `complete_cap(base, "auth/session", ...)`, and the
  override's parent `base.capabilities/auth/session`. Exit 0, no finding
  mentioning `parent`.
- `test_a_same_path_parent_in_an_unrelated_project_is_not_the_object_itself`
  (AC 5): a third project `other`, placed in `child`'s manifest
  (`write_manifest(child, {"base": "../base", "other": "../other"})`) but not
  a parent, with `complete_cap(other, "auth/login", ...)`; the override's
  parent `other.capabilities/auth/login`. No finding contains
  `names the object itself`.
- `test_a_missing_source_does_not_crash_the_parent_rule` (spec Risks):
  `child` with a parent `base` whose folder is then deleted
  (`shutil.rmtree(base)`), and an own capability in `child` with a parent.
  `tcw validate` does not print `Traceback`; its exit code is what it is
  today on `main` (record it in the test after running it on `main`).

- `test_taxonomy_add_flat_refuses_a_parent_naming_the_term_it_overrides`
  (AC 6), beside the term validate test above, because it is the same
  mistake reached through a command instead of a hand edit: `base` with
  term `login`, `child` inheriting it; `before = snapshot(child)` (the
  file's own helper, `:132`); `tcw(["taxonomy", "add", "Login2", "--slug",
  "login", "--parent", "base.taxonomy/login", "--flat"], child, stdin="hi")`
  exits 2, with `"parent names the term itself"` in its standard error;
  `snapshot(child) == before`, so nothing at all was written (not only no
  `docs/taxonomy/login` folder); and `tcw(["validate"], child)` then exits 0,
  since no override was left behind for validate to report.

Run them: the first three and the `--flat` test fail (exit 0, no finding;
for the last, exit 0 and the override written); the other three pass on
`main` and are kept as guards. Step 2 makes the validate tests pass, step 3
the `--flat` test.

## Step 2 — the validate rule

`tcw/store/fs.py`, `FsTreeStore._parent_findings` (`:1292`):

- Before the `if isinstance(parent, FullId) and parent == obj.full_id` test
  (`:1317`), compute `itself = isinstance(parent, FullId) and (parent ==
  obj.full_id or (parent.id_path == id_path and parent in
  self._chain_or_empty(id_path)))`, and branch on `itself`.
- Add `_chain_or_empty(self, id_path) -> list[FullId]`: `self.chain(id_path)`,
  returning `[]` on `(TcwError, OSError, ValueError, yaml.YAMLError)` (the
  same tuple `_refuse_parent_loop` catches, `:3590`), with a docstring saying
  that a chain that cannot be built is reported by the view checks.
- Extend `_parent_findings`'s docstring: "names the object itself (or, in an
  override, the object it overrides: any member of its path's chain, as
  `_refuse_parent_loop` refuses)".

Done when step 1's tests pass and `pytest tests/test_tree_parents.py
tests/test_capabilities_federation.py tests/test_overrides_by_path.py` is
green (AC 1–5, 8).

## Step 3 — `tcw taxonomy add`'s refusal, test first

The refusal's test is written in step 1
(`test_taxonomy_add_flat_refuses_a_parent_naming_the_term_it_overrides`).
Add one more, in `tests/test_overrides_by_path.py`:

- `test_taxonomy_add_still_writes_an_override_without_a_parent` (AC 7):
  `tcw(["taxonomy", "add", "Login2", "--slug", "login"], child, stdin="hi")`
  exits 0, and `(child / "docs/taxonomy/login").is_dir()`. Passes on `main`
  and after.

Then, in
`FsTaxonomyStore.add` (`tcw/store/fs.py:2578`), immediately after
`inherited = self.inherited_at(full)` (`:2625`) and before `_add_override`:
if `inherited is not None and parent_term is not None and
parent_term.full_id in self.chain(full)`, raise
`UsageError("parent names the term itself")`. Done when both tests pass.

## Step 4 — Documentation Sync

Evaluate every documentation entry (`tcw work docs`); the ones that fire:

- **Guide-Topic-Change** — `docs/guide/linking-and-validation.md:289`: the
  row becomes `... that names the object itself, or, in an override, the
  object it overrides` (AC 9). `docs/guide/taxonomy-and-capabilities.md`: in
  the section on overriding a term with `tcw taxonomy add`, add one sentence:
  a `--parent` naming the inherited term itself is refused.
- **Any-Code-Change** — new file
  `docs/changelogs/upcoming/TCW-158-tcw-validate-reports-nothing-for-a-hand-written-override-whose-parent-is-its-own-original.md`,
  under `## Fixed`: `_parent_findings` treats a parent in the override's
  chain as the object itself; `FsTaxonomyStore.add` refuses such a parent.
- **Public-API** — new file
  `docs/release-notes/upcoming/TCW-158-tcw-validate-reports-nothing-for-a-hand-written-override-whose-parent-is-its-own-original.md`:
  one plain sentence for each of the two behaviour changes. `README.md` and
  `examples/` do not describe this; no change.
- **Skill-Driven-Component** — `skills/capabilities/SKILL.md` and
  `skills/taxonomy/SKILL.md`: read them for a statement about an override's
  parent; none is expected, and if none exists, no change.
- Not fired: Contributor-Workflow-Change, Documentation-Layout-Change,
  Jira-Change, Configuration-Key-Change, Project-Setup-Change.
- Capability records (the item's `capabilities.yaml`): update the three
  records' `description.md`. `capabilities/validate-capabilities` and
  `taxonomy/validate-the-taxonomy`: add "An override whose `parent` names
  the capability (term) it overrides, or any copy of it further up, is an
  error." `taxonomy/override-an-inherited-term`: add "A `--parent` naming the
  inherited term itself is refused (exit 2) and nothing is written."

Done when `tcw validate` in this repository reports no error and the full
suite passes with bare `pytest`.

## Verification

- Run the QA plan's four scenarios by hand in scratch folders; they exercise
  the CLI wording that the tests assert only in part.
- Confirm by reading that `_refuse_parent_loop`'s docstring (`:3576-3580`)
  still describes what it does; the spec found it accurate, and nothing here
  changes that function.
