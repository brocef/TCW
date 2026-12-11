# Plan — Let a project extend or replace TCW's instructions for writing capabilities and taxonomy terms

The spec is `../spec/spec.md`; "Design n" and "criterion n" refer to it.

**How the work is done.** Implementation edits `tcw/`, so per `CLAUDE.md` the
lifecycle is worked by hand from the first code change: the item is moved to
`implement` with `tcw work advance` *before* any edit (the CLI is still
unchanged then), and every later move is made in Jira by hand, with the
item-folder commit the hook would have made. The work is done in a git
worktree on branch `impl-199` with its own `.venv` (`python -m venv .venv`,
`.venv/bin/pip install -e '.[dev]'`), and merged to `main` only once
completed or when the user asks. Every step ends with `.venv/bin/pytest -q`
(bare `pytest`, as CI runs it) green.

## Step 1 — Configuration: parse, layer and validate the two lists

Design 1.1-1.6, 1.8.

Files changed:

- **New `tcw/axis_procedures.py`** (top of the package, beside `tcw/config.py`,
  because two axes and the configuration loader use it):
  - `AXIS_PROCEDURE_IDS = {"capabilities": ("create",), "taxonomy": ("create",)}`.
  - `parse_axis_procedures(values, origins) -> (dict[axis, dict[id, tuple[Binding, ...]]], list[ConfigProblem])`:
    for each axis, reads `values[axis]["procedures"]` when present; refuses a
    non-mapping; refuses an unknown id naming `create`; parses each list with
    `tcw.work.config.parse_bindings(value, path, "procedure", …)`; then
    refuses any binding carrying `when:` with "`when:` cannot apply here: `tcw
    <axis> procedure` takes no item". The other refusals (non-list, empty list,
    bare string, blank or duplicate reference, `command:`) come from
    `parse_bindings` and `LEGAL_KINDS["procedure"]` unchanged.
- `tcw/config.py`:
  - `PERSONAL_KEYS` gains `"capabilities.procedures.*"` and
    `"taxonomy.procedures.*"`.
  - `_is_chain` also matches `(axis, "procedures", <id>)` for both axes.
  - The `'inherit' is allowed only in …` message (line ~551) names
    `capabilities.procedures.<id>` and `taxonomy.procedures.<id>`.
  - `built_in_values()` adds `{axis: {"procedures": {id: [{"builtin": True}]}}}`
    for each axis and id.
  - `Config` gains `axis_procedures`; `load_config` sets it from
    `parse_axis_procedures` on both the normal path and the `unreadable` early
    return (line ~908), and appends its problems to `config.problems` on the
    normal path only, as `parse_work_config`'s are.
- `tcw/config_keys.py` `known_keys()`: `(axis, "procedures")` MAPPING and
  `(axis, "procedures", id)` LIST for both axes.
- `tcw/config_cli.py` `_packaged()`: `(axis, "procedures", id)` →
  `tcw/<axis>/procedures/<id>.md`.

Tests (new `tests/test_axis_procedures_config.py`):

- layering: built-in only; team `[{blob: X}]` replaces; `[{inherit: true}, {blob: X}]`
  keeps the built-in first (criterion 3, config half);
- user-wide file, project personal file and `TCW_<AXIS>_PROCEDURES_CREATE__<ID>`
  each set the list (criterion 7, config half);
- a parent with `inherit: all` setting the list leaves the child's at built-in
  (criterion 8);
- each malformed case of Design 1.6, both axes, reported by `tcw validate` with
  its key path, and `tcw <axis> list` exiting 1 while it is present; a missing
  `file:` passes `tcw validate` (criterion 9, validation half);
- `tcw project config` prints both lists with the packaged-file comment
  (criterion 13).

Existing tests that print the effective configuration are updated for the two
new sections (expected, Design 1.8); no other existing test may change.

Done when: the new tests pass and the full suite is green.

## Step 2 — TCW's own text, packaged and loaded

Design 3.1, and the content of Design 3.2-3.4's "packaged text" rows.

Files:

- **New `tcw/capabilities/procedures/create.md`**: the "packaged text" rows of
  Design 3.2 (Feature with a useful Subject; prose `tcw://` links), plus the
  conduct Design 3.2 adds (path and namespace by product surface; name as
  something a user can do; keep a changed description true to the whole
  capability). Wording is moved from `skills/capabilities/SKILL.md`, not
  rewritten.
- **New `tcw/taxonomy/procedures/create.md`**: the "packaged text" rows of
  Design 3.3 (one entry per concept, near-synonyms as `relatesTo`; nest
  specializations; keep descriptions short; prose links; labels judgment) and
  "skip generic framework nouns".
- `tcw/work/resolve.py`: `packaged_text(kind, name)` becomes
  `packaged_text(kind, name, axis="work")`; `load_builtins()` also loads
  `files("tcw.capabilities")/"procedures"` and `files("tcw.taxonomy")/"procedures"`
  through `_load_texts` against `AXIS_PROCEDURE_IDS`, so a missing, empty or
  stray file is refused by name exactly as for work. The error text names
  `tcw/<axis>/procedures/<id>.md`.
- `pyproject.toml` `[tool.setuptools.package-data]`: `"tcw.capabilities" = ["procedures/*.md"]`,
  `"tcw.taxonomy" = ["procedures/*.md"]`.
- `tests/test_shipped_text.py`: `_shipped_text()` also scans the two new
  folders.

Tests: extend the existing built-in loader tests (`tests/test_shipped_procedures.py`,
`tests/test_shipped_prompts.py`) to the two new folders: missing, empty, stray, each by
name (criterion 14); a wheel build check if the suite has one for
`tcw/work/procedures`, otherwise `python -m build --wheel` once and list the
wheel's files, recorded in the implement round.

Done when: the loader tests pass and `packaged_text("procedures", "create", axis="capabilities")`
returns the new file's text.

## Step 3 — Composition shared across axes, and `TCW_HOOK_AXIS`

Design 2.4, 2.6, 2.7 (the riskiest step: it touches every work prompt's
composition, so it comes after steps 1-2 and is covered by the existing
procedure and stage-prompt tests before the new commands exist).

Files:

- `tcw/work/resolve.py`:
  - `compose(…, axis="work")` passes `axis` into `_hook_env` and
    `generate_payload`; `builtin` bindings call
    `packaged_text(builtin_kind, hook_id, axis=axis)`.
  - `_hook_env` adds `TCW_HOOK_AXIS`; `generate_payload` adds `"axis"` to the
    `hook` object. Every existing caller passes nothing and gets `work`.
  - **New `axis_procedure_prompt(config, axis, procedure_id, *, project_root, execute)`**:
    `compose(config.axis_procedures[axis][procedure_id], role="procedure",
    hook_id=procedure_id, builtin_kind="procedures", item=None, record=None,
    request=None, project_root=…, config=<the project's work config, for
    hooks and backend>, documentation=…, env=_prompt_env(None, None, None, root),
    axis=axis, execute=…)`.
- `tcw/work/cli.py`: `_personal_note` and `_print_resolution` move unchanged to
  **new `tcw/prompt_output.py`** and are imported back here, so the axis CLIs
  do not import private work-CLI functions.

Tests: existing stage-prompt and procedure tests unchanged and green; new tests
in `tests/test_axis_procedures_compose.py` that a work procedure's and a stage
prompt's `generate:` script sees `TCW_HOOK_AXIS=work` and `"axis": "work"`
(criterion 4, work half).

Done when: the full suite is green with no existing expectation edited.

## Step 4 — The two commands

Design 2.1-2.8, 1.7.

Files:

- **New function in `tcw/axis_procedures.py`**: `run(axis, args) -> int`:
  - unknown id → `UsageError` naming `create` (exit 2);
  - no project found → `filter_backend(packaged_text(...), None)` printed;
  - otherwise `project_facts(root)` (which does not open a store, as
    `_prompt_target` with no item does), `axis_procedure_prompt(...)`,
    `_personal_note(project, root, (axis, "procedures", id))`,
    `_print_resolution(res, f"{axis} procedure {id}", no_exec)`.
- `tcw/capabilities/cli.py` and `tcw/taxonomy/cli.py`: a `procedure`
  subcommand built with the same `command(...)` helper as `tcw work procedure`
  (help, `prints`, `writes="nothing"`, an example), arguments `procedure` and
  `--no-exec`, calling `run("capabilities", args)` / `run("taxonomy", args)`.
- `tests/test_cli_help_standard.py` `SURFACE`: the two new commands.

Tests (`tests/test_axis_procedures_cli.py`, both axes each):
criterion 1 (fresh project prints the packaged text); 2 (outside a project,
backend passages removed); 3 (`blob`, `inherit`); 4 (`file:` text; `generate:`
sees role, id, `TCW_HOOK_AXIS=<axis>`, `"axis"`); 5 (unknown id, exit 2);
6 (`-C` names another project's text); 7 (personal file → `note:` on stderr);
9 (missing `file:` → exit 1 naming it); 10 (`--no-exec`); 11 (tree
byte-identical before and after, by hashing every file); 12 (store under
`repository:` not provisioned; `work.backend: jira` with no credentials;
declared parent absent).

Done when: those tests pass and the suite is green.

## Step 5 — Skills, and every place that points at them

Design 3.2-3.4, 4, 5.1-5.4.

Files:

- **New `skills/capabilities-create/SKILL.md`** and
  **`skills/taxonomy-create/SKILL.md`**: frontmatter (`name`, `description`,
  `when_to_use` naming adding, changing, renaming or rewording one record,
  `allowed-tools: Bash(tcw *), Read, Grep, Glob`, `metadata.author`,
  `license`, `dynamic_skill: true # …`); the version-check line copied from
  `work-create`; a short opening; the fixed rules of Design 4.1 / 4.2 and 4.3,
  linking to the axis skill where it already states a rule; the injected
  `` !`tcw capabilities procedure create || true` `` (`taxonomy`); a
  "Document command summary" fallback with the `-C` form and "if the command is
  unknown, update `tcw`".
- `skills/capabilities/SKILL.md`: remove the "fixed rule" and "packaged text"
  rows of Design 3.2; add the REQUIRED SUB-SKILL line in "Changing the
  records" and one sentence in "Changes in another project's ledger" pointing
  to the `-C` rule; `when_to_use` names `capabilities-create` for writing one
  record.
- `skills/taxonomy/SKILL.md`: the same for Design 3.3; line 32's sub-skill
  pointer also names `taxonomy-create` for writing a term.
- `skills/setup/references/capabilities.md`, `taxonomy.md`: one line each
  before the records are written, naming the procedure command (Design 3.4);
  taxonomy's "skip generic framework nouns" kept or replaced by the pointer,
  whichever TCW-201's overlap rule allows.
- Design 5.3: `tcw/work/prompts/implement.md` steps 2 and 6;
  `tcw/work/procedures/unattended-work.md:39`; `skills/work/SKILL.md:32`;
  `skills/configure/references/projects.md:21,79` where they are about writing
  a record.
- `skills/README.md`: two rows; the `capabilities`/`taxonomy` rows' reasons;
  the paragraph at lines 23-26; the two `setup` reference rows' reasons.
- `.codex-plugin/plugin.json` `longDescription` ("sixteen skills", the two
  named); any other skill list `tests/test_plugin_manifests.py` checks.
- `tests/test_check_versions.py:305`: 14 → 16.
- `tests/test_shipped_text.py`: the two new skill files listed.

Tests (new `tests/test_create_skills.py`):

- each new skill has `dynamic_skill: true`, its injected line, the fallback
  summary with `-C`, and one phrase per fixed rule of Design 4 (criterion 15);
- for each "packaged text" and "fixed rule" row of Design 3.2/3.3, a phrase
  present in the packaged text or new skill and absent from the axis skill;
  each axis skill and each Design 5.3 file names its new skill (criterion 16);
- both setup references name the procedure command (criterion 17).

TCW-201's checks are on `main` (pulled into the branch before this step) and
apply to the new and changed Markdown:

- `tests/test_one_owner_per_fact.py`: no skill paragraph of 20 or more words
  may repeat most of a paragraph in a guide, the README or another skill. Each
  fact is written once where `docs/development/documentation.md` ("Who owns
  each kind of fact") puts it, and linked from elsewhere. This is why Design 4
  links to the axis skill rather than restating it.
- The heading-link check: every `#heading` in a link (the new skills' links
  into the axis skills, `stores.md` anchors from the guides) must exist in the
  target file.
- `tests/test_markdown_tables.py`: every table starts with a header row and a
  separator row, with no paragraph inside it.
- `tests/test_docs_describe_3_0.py`: no removed vocabulary or unknown command in
  any file under `skills/`, so `tcw capabilities procedure` and
  `tcw taxonomy procedure` must exist (step 4) before the skills name them.

Any finding is fixed in this step.

Done when: those tests, the four above, `test_dynamic_skill_marker`,
`test_plugin_manifests`, `test_documentation_layout` and the suite are green.

## Step 6 — Eval cases

Design 5.6.

- `evals/evals.json`: one case per new skill, modelled on the `work-create`
  case: the seeder writes a project whose `capabilities.procedures.create`
  (resp. `taxonomy.procedures.create`) requires a name prefix; the prompt asks
  to add one record; assertions: the skill was invoked or its file opened, the
  procedure command ran, and the new record's name carries the prefix. Each
  assertion is mutation-checked with `--dry-run` fixtures as the harness's
  rules require, as far as that can be done without a paid run.
- `evals/seed_fixture.py` only if the existing fixtures cannot express the
  configuration.

Done when: `tests/test_eval_coverage.py` and `tests/test_eval_grading.py` pass.
The paid run is not made; the implement round says so.

## Step 7 — Records

Design: Capability changes; criterion 20. In this order, because `set` refuses
a Feature that does not resolve:

1. `tcw taxonomy add "TCW Capabilities Create Skill" --kind feature --vocab skill --vocab capability --slug capabilities-create-skill`,
   and `"TCW Taxonomy Create Skill"` with `--vocab skill --vocab vocabulary --vocab feature --slug taxonomy-create-skill`,
   each with a one-sentence description on stdin and `relatesTo` the axis
   skill's Feature.
2. `tcw capabilities add` with `--status Supported` for the six new paths
   (`skills/…` with `--field Feature=…create-skill --field Subject=skill`;
   `capabilities/…`, `taxonomy/…` with the axis's configuration Feature, as
   `work/configure-procedures` uses `configurable-work-lifecycle`), each body
   "As a user, I …", describing the behavior built.
3. `tcw capabilities set` / edited descriptions for the five changed
   capabilities.
4. `tcw validate` → 0 errors.

## Documentation Sync

Every entry from `tcw work docs`, evaluated (run through the
`documentation-sync` skill at the end of implement):

| Entry | Fires? | Action |
| --- | --- | --- |
| `README.md` [Public-API] | no | It lists no skills or keys; the guide table links `ai-harness.md`, which is updated |
| `CONTRIBUTING.md` | no | How to work on TCW does not change |
| `docs/development/documentation.md` | no | No new Markdown folder: the new skills have no `references/`; `tcw/<axis>/procedures/*.md` falls under the existing `tcw/**` row (checked by `test_documentation_layout`) |
| `docs/guide/jira.md` | no | Nothing Jira-specific changes |
| `docs/guide/<topic>.md` | yes | `configuration.md` "Your own files in `.tcw/`": one sentence naming the two keys, linking `stores.md`; `ai-harness.md`: the two skills in its tables; `taxonomy-and-capabilities.md`: one sentence that a project can set its own writing rules, linking `stores.md` |
| `docs/release-notes/upcoming/<folder>.md` | yes | New file, plain language |
| `docs/changelogs/upcoming/<folder>.md` | yes | New file: Added (keys, commands, skills, `TCW_HOOK_AXIS`), Changed (axis skills, implement prompt) |
| `examples/<setup>/README.md` | no | No listed command or behavior changes |
| `skills/<component>/SKILL.md` | yes | Done in step 5 |
| `skills/configure/references/<document>.md` | yes | `stores.md`: `capabilities.procedures` and `taxonomy.procedures` sections; `personal.md`: the two personal keys; `work.md` `work.procedures`: `TCW_HOOK_AXIS` |
| `docs/development/use-cases.md` | yes | UC-3 known gap names the new lists; S-9 says what 4.3.0 does with them |

Criterion 18 is checked by a test in `tests/test_create_skills.py` that
`stores.md` and `personal.md` name both keys and `configuration.md` links
`stores.md`.

## Verification (what the tests cannot check)

- The QA plan's agent scenarios (1-5, 9, 10): an agent actually routes to the
  new skills and follows a project's text. Checked by hand in qa, in Claude
  Code with `--plugin-dir` and in Codex; the eval cases are written but not run.
- That the moved wording reads as one coherent document in each place: a read
  of the two packaged files and the two trimmed axis skills, recorded in the
  implement round.
- The wheel contains `tcw/capabilities/procedures/create.md` and
  `tcw/taxonomy/procedures/create.md` (step 2), if no test covers package data.

## Coverage: criteria to steps

| Criterion | Step |
| --- | --- |
| 1, 2, 5, 6, 10, 11, 12 | 4 |
| 3, 7 | 1 (config), 4 (output) |
| 4 | 3 (work), 4 (axes) |
| 8, 13 | 1 |
| 9 | 1 (validate), 4 (missing file) |
| 14 | 2 |
| 15, 16, 17 | 5 |
| 18 | Documentation Sync |
| 19 | 6, and the suite after every step |
| 20 | 7 |
