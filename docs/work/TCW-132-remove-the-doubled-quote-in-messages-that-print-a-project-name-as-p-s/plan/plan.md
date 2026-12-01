# Plan — Remove the doubled quote in messages that print a project name as '<P>''s

_Follows the spec at `../spec/spec.md`; the numbers #1 to #8 are the
spec's Design table. Written in an autonomous run; decisions made in the
user's place are marked **Decision**._

`<folder>` below is this item's folder name,
`TCW-132-remove-the-doubled-quote-in-messages-that-print-a-project-name-as-p-s`.

The change is small and touches only text, so the steps are ordered tests
first (they go red against today's code), then the code (they go green), then
the guides and the documentation entries.

**Note for the implementer.** This change edits `tcw/`, so by this repo's
rule the lifecycle is worked by hand while the code is being changed, not with
the `tcw` CLI. Run the tests with bare `pytest`, as CI does.

## Step 1 — Change the existing tests to the new wording (red)

Files changed, with the exact new text (copied from the spec's Design table,
not from the code):

- `tests/test_combine.py:205-209` (#8): the expected string's third line
  becomes `"its load order, and nothing from 'cc'; to choose for yourself,
  give 'ee' a "`.
- `tests/test_overrides_by_path.py:529` (docstring) and `:536` (#8):
  `nothing from 'cc''s` becomes `nothing from 'cc';` in both (the assertion
  includes the `;` so it cannot also match the old text's prefix).
- `tests/test_tree_parent_missing.py:26` (#2): `SHOWING_ONLY = "showing only
  the declarations of project 'app' itself"`; `:71` (docstring): the same
  words.
- `tests/test_scope_trees.py:229` and `:509` (#2): `"showing only the
  declarations of project 'desktop' itself"`.
- `tests/migrate/test_migrate_overrides.py:132-133` (#4): the expected prefix
  becomes `f"  D3 {C}/auth/login/tcw-capability.yaml: lists no prependedDocs
  or " f"appendedDocs while the original, auth/login of project 'core',
  does"`.
- `tests/migrate/test_migrate_overrides.py:178-179` (#3): `"the
  .tcw/tcw-migration.yaml of project 'core' gives auth/gone, which 'core' no
  longer " "has"`.
- `tests/migrate/test_migrate_locations.py:172` (#5): `"  B7 ../docs/work:
  the work store is the work store of project 'ws'"`.

Done when: these tests fail against today's code, each on the line changed,
and no other test changes state (`pytest tests/test_combine.py
tests/test_overrides_by_path.py tests/test_tree_parent_missing.py
tests/test_scope_trees.py tests/migrate/test_migrate_overrides.py
tests/migrate/test_migrate_locations.py`).

## Step 2 — Add the tests for the three untested messages and the guard (red)

Files changed or created:

- `tests/test_scope_trees.py` (#1), a new test near the other `--project`
  tests (after `test_ac11_project_keeps_an_override_and_its_original_apart`,
  `:105`):

  ```python
  def test_the_refusal_of_another_project_s_object_names_both_projects():
      from tcw.scope import not_its_project
      assert str(not_its_project("tcw.work/x", "an item", "a", "b")) == (
          "'tcw.work/x' names an item of project 'a', and --project keeps only "
          "project 'b'; give one of them")
  ```

- `tests/migrate/test_migrate_locations.py` (#6, #7), two tests right after
  `test_a_store_that_is_a_related_project_s_store_is_b7` (`:165-173`), using
  the same `ws` and `app` fixture with only `app`'s `work: path:` changed:
  - `../docs/work/inner`: `migrate(tcw, app, 3)`, then assert a line in
    `done.err` starts with `"  B7 ../docs/work/inner: the work store is
    inside the work store of project 'ws' ("` and ends with `"/ws/docs/work);
    give each store a folder of its own, then run 'tcw migrate' again"`.
  - `../docs`: `migrate(tcw, app, 3)`, then assert a line starts with `"  B7
    ../docs: the work store of project 'ws' ("` and contains `"/ws/docs/work)
    is inside the work store; "`.

  Both fixtures were run at spec time and reach these two messages today
  (the spec's Risks gives the output). The printed path is absolute, so the
  assertions match the words around it, as above.

- `tests/test_possessive_wording.py` (new), the guard. One test that walks
  `tcw/**/*.py`, `docs/guide/**/*.md`, `docs/capabilities/**/*.md`,
  `skills/**/*.md` and `README.md` under the repository root
  (`Path(__file__).resolve().parents[1]`), and collects every line matching
  the regular expression `''s\b|!r\}'s`, then asserts the list is empty,
  printing each `file:line: text` on failure. Its docstring says what it
  guards (TCW-132) and why `docs/work/` and released `docs/changelogs/v*.md`
  and `docs/release-notes/v*.md` are not scanned: they are records of past
  work and keep their wording.

Done when: the `#1` test and the two B7 tests fail against today's code on
the wording, and the guard fails listing exactly the eight code lines of the
spec's table (`tcw/scope.py:197`, `tcw/output.py:65`,
`tcw/migrate/overrides.py:154`, `:239`, `tcw/migrate/stores.py:219`, `:223`,
`:226`, `tcw/store/base.py:678`) plus the three guide lines
(`docs/guide/multi-repo.md:291`, `docs/guide/taxonomy-and-capabilities.md:353`,
`docs/guide/linking-and-validation.md:278`). If it lists anything else, stop
and add it to the spec before going on.

## Step 3 — Reword the eight messages (green)

Each edit changes the string only; arguments, callers and exit codes stay as
they are.

- `tcw/scope.py:196-197` (#1): `f"keeps only project '{project}''s; give
  one of them"` → `f"keeps only project '{project}'; give one of them"`.
- `tcw/output.py:65` (#2): `f"warning: {error}; showing only
  '{project_id}''s own declarations"` → `f"warning: {error}; showing only the
  declarations of project '{project_id}' itself"`. Update the docstring of
  `own_only_line` (`:62-64`) only if it quotes the old text (today it does
  not).
- `tcw/migrate/overrides.py:154-155` (#3): `f"'{pid}''s
  .tcw/tcw-migration.yaml gives {target}, which '{pid}' "` → `f"the
  .tcw/tcw-migration.yaml of project '{pid}' gives {target}, which '{pid}' "`.
- `tcw/migrate/overrides.py:238-241` (#4): `f"'{override.source}''s
  {override.target} does, "` → `f"the original, {override.target} of project
  '{override.source}', does, "`.
- `tcw/migrate/stores.py:218-220` (#5): `f"'{pid}''s {namespace} store"` →
  `f"the {namespace} store of project '{pid}'"`.
- `tcw/migrate/stores.py:222-224` (#6): `f"inside '{pid}''s {namespace} "
  f"store {theirs}"` → `f"inside the {namespace} store of project '{pid}' "
  f"({theirs})"`.
- `tcw/migrate/stores.py:226-228` (#7): `f"'{pid}''s {namespace} store "
  f"{theirs} is inside the "` → `f"the {namespace} store of project '{pid}' "
  f"({theirs}) is inside the "`.
- `tcw/store/base.py:678` (#8): `f"'{unused}''s; to choose for yourself,
  ..."` → `f"'{unused}'; to choose for yourself, ..."`.

Done when: every test from Steps 1 and 2 passes except the guard, which now
lists only the three guide lines; `grep -rnE "''s\b|!r\}'s" tcw/
--include=*.py` prints nothing (spec AC 1).

## Step 4 — Change the guides (green)

- `docs/guide/multi-repo.md:291`: `showing only 'app''s own declarations` →
  `showing only the declarations of project 'app' itself`.
- `docs/guide/taxonomy-and-capabilities.md:353`: `nothing from 'left''s;` →
  `nothing from 'left';`.
- `docs/guide/linking-and-validation.md:278`: `nothing from '<first>''s;` →
  `nothing from '<first>';`. The table's column widths need not be
  re-padded; if a Markdown formatter is part of the suite, run it.

Done when: the guard passes, and `grep -rn "''s" docs/guide` prints nothing
(spec AC 3).

## Step 5 — Check the guard catches the pattern

Add the line `X = f"'{1}''s"` to any `tcw/` module by hand, run `pytest
tests/test_possessive_wording.py`, see it fail naming that file and line, and
remove the line (spec AC 4). Nothing is committed from this step.

## Documentation Sync

Each documentation entry from `tcw work docs`, and whether it fires:

- `docs/changelogs/upcoming/<folder>.md` — **[Any-Code-Change]** fires. New
  file, under `## Fixed`: the eight messages in `tcw/scope.py`
  (`not_its_project`), `tcw/output.py` (`own_only_line`),
  `tcw/migrate/overrides.py` (B9, D3), `tcw/migrate/stores.py` (three B7
  messages) and `tcw/store/base.py` (`clash_warning`) no longer print a
  possessive after a quoted project name (`'cc''s`); each names the project
  as `the <thing> of project '<P>'`, or alone where nothing followed the
  possessive. Under `## Internal`: `tests/test_possessive_wording.py` guards
  against the pattern in `tcw/`, `docs/guide/`, `docs/capabilities/`,
  `skills/` and `README.md`.
- `docs/release-notes/upcoming/<folder>.md` — **[Public-API]** fires
  (user-facing message text changes). New file, under `## Fixes`: several
  warnings and errors that named a project wrote it with a doubled quote, as
  in `'cc''s`; they now read, for example, `showing only the declarations of
  project 'app' itself` and `nothing from 'cc'`. Say that a script matching
  the old text of these lines will need the new text.
- `docs/guide/<topic>.md` — **[Guide-Topic-Change]** fires: done in Step 4
  (`multi-repo.md`, `taxonomy-and-capabilities.md`,
  `linking-and-validation.md`).
- `README.md` — **[Public-API]**: does not fire. It quotes none of these
  messages (searched for `''s`, `showing only`, `keeps only`, `nothing from`).
- `docs/guide/jira.md` — **[Jira-Change]**: does not fire; no Jira behavior
  changes.
- `skills/<component>/SKILL.md` — **[Skill-Driven-Component]**: does not
  fire; no CLI surface, field, lifecycle or guardrail changes, and no skill
  quotes these messages (searched `skills/` for `''s`).
- `skills/configure/references/<document>.md` — **[Configuration-Key-Change]**:
  does not fire; no configuration key changes.
- `docs/use-cases.md` — **[Project-Setup-Change]**: does not fire; no setup
  behaves differently.

Where the TCW plugin is installed, run the `documentation-sync` skill at the
end to confirm this list against the finished diff.

## Verification

What the tests cannot check:

- **The wording reads naturally.** A reviewer reads the eight "After" texts in
  the spec's Design table against the code and confirms each sentence still
  names the same project and says the same thing (spec Goal 1).
- **Nothing else changed** (spec AC 5): `git diff --stat` lists only the five
  `tcw/` files, the test files named in Steps 1 and 2, the three guides, and
  the two entry files; `git diff -- tcw/` shows only string changes.
- **The full suite** (spec AC 6): bare `pytest` passes.
- **The web page** shows #1 as `tcw serve` returns it
  (`tcw/serve/work.py:386-391`); no web code matches the text (searched
  `web/` for `keeps only` and `''s`), so no browser check is needed.

## Ordering with other items

**Decision**: no blockers recorded. TCW-139, TCW-142 and TCW-144 are being
planned in the same run and also change messages. At plan time, the documents
they had written (TCW-142's spec, TCW-144's spec and plan; TCW-139 had none
yet) named none of this item's five `tcw/` files, its test files or its three
guides. If any of them turns out to change one of the same files, review the
combined difference of the two items as well as each one alone.
