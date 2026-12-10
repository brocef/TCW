# Spec — Add example TCW projects under examples/ with tests that run tcw against them

## Capability changes

None. TCW itself (the CLI, the plugin and the skills) does not change, as the
request's **Product changes** section says. The example projects carry their
own taxonomy and capabilities ledgers, but those are example content inside
`examples/`, not entries in this repository's ledgers under `docs/taxonomy/`
and `docs/capabilities/`. `capabilities.yaml` declares no changes.

## Problem

TCW has no project a reader can open and run commands in. What the guides say
about inheritance, hooks, stage prompts, procedures and documentation entries
is prose with invented output, and nothing in the repository proves that a
setup like the ones described actually works end to end.

- There is no `examples/` folder. The only file under an `examples` folder is
  `docs/guide/examples/commit-item-after-move.sh`, a hook script, not a
  project.
- The projects the test suite and the evals use are built in code at run time
  and thrown away. `evals/seed_fixture.py` seeds one project for the eval
  harness. It needs fresh dates, random markers (`secrets.token_hex`,
  around lines 527-535) and a git history to compare against (lines 20-24).
  `tests/migrate/fixtures.py` writes literal TCW 3.x files (lines 3-4) that
  `tcw` refuses to read until migrated (`tcw/project_files.py:158-160`).
  Neither can be browsed, and neither shows a family of projects working
  under the current format.
- Some features have no CLI command and are reached only by editing files,
  so prose is the only way a reader learns them today. `prependedDocs` and
  `appendedDocs` are set by hand: `--field` accepts only the fields in
  `CAP_FIELDS` (`tcw/store/base.py:1274-1277`), and the two are structural
  fields (`tcw/store/fs.py:3082`) composed into the body at
  `tcw/store/fs.py:3137-3161`.

## Goals

1. Three example setups under `examples/`, checked in, that a reader can
   browse on GitHub and run `tcw` in after a fresh clone with no setup:
   `unary`, `simple-inheritance` and `complex` (Design 1).
2. Between them, the examples show every feature in the feature list
   (Design 2) that works without an outside service. Each feature is shown
   in a named project.
3. Tests that run real `tcw` commands against copies of the examples. Each
   feature in Design 2 has at least one test, so a change to TCW that breaks
   an example, or the behavior it shows, fails the suite.
4. A README per setup, plus `examples/README.md` as an index. Each says what
   the setup shows, which file shows it, and which commands to try.

## Non-goals

- The Jira backend, and anything else that needs an outside service
  (`work.jira`, `tcw validate --remote`, `tcw work tickets`).
- Captured command output in the examples' READMEs or in TCW's own README
  and guides. That is TCW-192. The examples' READMEs list commands to try,
  but no output.
- A test that compares documented output with real output (TCW-193).
- Moving `docs/guide/examples/commit-item-after-move.sh`.
- Rebuilding `evals/seed_fixture.py` or `tests/migrate/fixtures.py` from the
  examples. Both need things a checked-in project cannot give: fresh dates,
  random markers and a git history for the first, and 3.x-format files that
  `migrate` rewrites in place for the second (see **Problem**). They stay as
  they are.
- Shipping the examples in the `tcw-cli` wheel. They are not in it today and
  will not be: `[tool.setuptools.packages.find] include = ["tcw*"]`
  (`pyproject.toml:29-30`).
- New TCW features. A gap the examples expose is filed as its own item.
- Testing `tcw serve` against the examples. The READMEs mention it as
  something to try; the web app has its own tests.

## Design

### 1. The setups and their projects

Every project has a made-up ID that no other project in the repository uses.
Two rules make that necessary:

- A child finds its parent by searching the folders next to it, then each
  folder above it (`search_rounds`, `tcw/store/project.py:381-425`). One of
  the folders above every example is this repository's root, whose project
  ID is `tcw` (`.tcw/tcw-config.yaml:2`). No example may use the ID `tcw`.
- Two folders next to each other that declare the same ID are an error, so
  IDs are not reused across setups either.

Each project's folder is named after its ID.

```
examples/
├── README.md                     index: what each setup shows
├── unary/                        project `bookshelf`
├── simple-inheritance/
│   ├── README.md
│   ├── recipes/                  project `recipes` (the parent)
│   └── recipes-mobile/           project `recipes-mobile` (the child)
└── complex/
    ├── README.md
    ├── company/                  `company`: the top of the family
    ├── libraries/
    │   └── payments/             `payments`: a library others read
    ├── shop/                     `shop`: parents company and payments
    ├── shop-web/                 `shop-web`: child of shop
    └── shop-mobile/              `shop-mobile`: child of shop
```

- **unary** (UC-1). One project with no parents. It shows everything a
  single project can do (Design 2, rows 1-12).
- **simple-inheritance** (UC-2, UC-6). A parent and one child next to each
  other. The child finds its parent with no manifest. It shows overrides by
  path, attached documents, inherited tags and a disabled stage (rows
  13-22).
- **complex** (UC-3; a monorepo layout). Five projects:
  - A chain three levels deep: `company` → `shop` → `shop-web`.
  - A project with two parents: `shop` lists `company` and `payments`.
  - A library outside the sibling search. `payments` is under `libraries/`,
    so `shop` has to find it through a committed manifest,
    `shop/.tcw/tcw-manifest.yaml` with a relative path. Manifests are read
    before the search (`docs/guide/multi-repo.md:216-252`).
  - Per-link `inherit:` choices, `children:`, work items that refer to
    another project's items, and the `front-matter` record layout.

  It shows rows 23-32.

Content is in one small, made-up domain per setup, written in plain
language: books lent from a shelf, recipes, an online shop. It is large
enough to show each feature and no larger. Every file declares
`tcw-version: 4.3.0`, the format of the TCW release this change is built
against. `version_problem` accepts any older 4.x, ignores the patch number,
and refuses only a file newer in major.minor than the running TCW
(`tcw/project_files.py:142-165`). The examples therefore keep working on
later releases with no change. Writers keep a file's existing version line
(`tcw/object_folders.py:653-663`), so running commands does not churn it.
4.3.0, not 4.0.0, because `record-layout: front-matter` needs at least 4.3.0
(`tcw/validate.py:623-646`).

**The checked-in files are the source.** They are written once, by running
`tcw` commands and, for what no command sets, by editing files. Nothing
regenerates them. *Alternative considered:* a build script that recreates
the examples from commands, as `evals/seed_fixture.py` does. Rejected:
readers would have to read a script instead of the files, item folders would
get new dates on every run, and the hand-edited fields (rows 17, 30) would
need a second mechanism anyway.

### 2. The feature list

The **Shown in** column names the project and the file or setting a reader
opens. Rows marked *(test only)* are behavior that a checked-in file cannot
hold, such as a refusal or a missing parent. A test shows it, and the README
lists the command to try.

| #  | Feature | Shown in |
| -- | ------- | -------- |
| 1  | Taxonomy: vocabulary terms and features, labels, a nested entry | `bookshelf` |
| 2  | Capabilities: all five statuses; `Subject`, `Feature`, `Priority`, `Lifecycle`, `Roles`, `When`, `Gaps`; a capability under another (`parent:`) | `bookshelf` |
| 3  | Work items at every stage: inbox, request, spec, plan, implement, review, qa, completed, discarded, postmortem | `bookshelf` |
| 4  | Item details: a child item nested in its parent's folder, `blocked-by`, priority, effort, complexity, tags, comments, a handoff, implement and verdict rounds, `capabilities.yaml` | `bookshelf` |
| 5  | Stage prompts built from each binding kind: `blob`, `file`, `generate`, `skill`, `inherit: true` (TCW's own text), and a binding limited to tagged items with `when: {tags: …}` | `bookshelf/.tcw/tcw-config.yaml` |
| 6  | Hooks: a `pre` that refuses a move unless a condition holds, and a `post` with a visible effect, both POSIX `sh` scripts in the project that use the hook environment variables | `bookshelf/.tcw/hooks/` |
| 7  | A procedure extended with the project's own text after TCW's (`inherit: true`) | `bookshelf`, `create-work` |
| 8  | Tags, documentation entries, and a prompt using `{{tcw:documentation}}` | `bookshelf` |
| 9  | `work.hooks` limits (`timeout`, `output-cap`) | `bookshelf` |
| 10 | Personal configuration: a template the reader copies to `.tcw/tcw-config.local.yaml` (with `user.name` and a personal prompt), and `.tcw/.gitignore` keeping it untracked | `bookshelf/personal-config.example.yaml` |
| 11 | An environment override, `TCW_<KEY>__<PROJECT>` | `bookshelf` README *(test only)* |
| 12 | `tcw validate` passes with no error | every project |
| 13 | A parent found with no setup: the child sits next to it | `recipes-mobile` |
| 14 | Inherited taxonomy and capabilities, full identifiers, `--scope up` | `recipes-mobile` |
| 15 | A capability override written by `capabilities set`, shown by `show` on its `overrides:` line | `recipes-mobile` |
| 16 | A taxonomy override holding only what differs (labels) | `recipes-mobile` |
| 17 | `prependedDocs` and `appendedDocs`: the parent declares one list, the child's override adds the other, each read from its declaring project's `resources/`. A second child override lists neither and keeps the parent's. | `recipes`, `recipes-mobile` |
| 18 | Undoing an override: `capabilities reset`, and `taxonomy rm` of a taxonomy override | `recipes-mobile` *(test only)* |
| 19 | Inherited configuration: `work.tags` with `- inherit: true` | `recipes-mobile` |
| 20 | `capabilities add` at an inherited path refused (exit 3) | `recipes-mobile` *(test only)* |
| 21 | `capabilities drift` | `recipes-mobile` |
| 22 | A disabled stage (`qa`), and a completed item that therefore needs only its review verdict | `recipes-mobile` |
| 23 | A three-level chain, and its load order in `tcw project info` | `company` → `shop` → `shop-web` |
| 24 | Two parents; the path both define comes from the last-listed parent | `shop` |
| 25 | A committed manifest that places a project the search cannot find | `shop/.tcw/tcw-manifest.yaml` |
| 26 | `TCW_PROJECT_<ID>` placing a project that has moved | `shop` *(test only)* |
| 27 | Per-link `inherit:`: `shop-web` takes `[taxonomy, capabilities]` and not `config`, so it does not get `shop`'s tags | `shop-web` |
| 28 | `children:` with the name-back rule, and `--scope down` | `shop` |
| 29 | Items that refer to another project's items: a `blocked-by` naming a `payments` item, and a `parent` naming a `shop` item | `shop-mobile`, `shop-web` |
| 30 | `record-layout: front-matter` | `shop-web` |
| 31 | A change to another project's object refused (exit 3) | `shop-web` *(test only)* |
| 32 | `tcw project list`, `info` and `config --origin` | `shop` |

Two things limit what the examples show, and the READMEs say so:

- Only `work.tags` and `work.jira` cross a parent link (`INHERITED_KEYS`,
  `tcw/config.py:69`). Stages, hooks, procedures and documentation entries
  are each project's own, so "inherited configuration" means tags (row 19).
  `work.jira` is a non-goal.
- A personal file cannot be committed. A tracked one draws a `tcw validate`
  warning (`TRACKED_PERSONAL_FILE`, `tcw/validate.py:569-571`), so row 10
  ships a template, not the file itself.

### 3. Hooks in the examples

The examples sit inside TCW's own repository, so their hooks are written
under three rules:

1. **No hook runs git.** A hook runs with the project root as its working
   directory (`tcw/work/hooks.py:73-93`), which is inside this repository's
   checkout, so a `git commit` there would write to TCW's history. The
   `post` hook in row 6 appends one line per move to `resources/moves.log`
   in the moved item's folder (`$TCW_ITEM_PATH`), naming `TCW_FROM_STAGE`
   and `TCW_STAGE` (`tcw/work/advance.py:164-180`). The README points at
   `docs/guide/configuration.md` for the git-committing variant.
2. **A `pre` hook has no side effects.** `--dry-run` runs the gates and
   `pre` hooks before it returns (`tcw/work/advance.py:264-275`), so a
   `pre` that writes anything would write on a dry run.
3. **POSIX `sh`**, like `docs/guide/examples/commit-item-after-move.sh`,
   with nothing beyond what CI's `ubuntu-latest` and macOS provide.

**Where the files live.** Hook scripts go in each project's `.tcw/hooks/`,
and prompt files bound with `file:` in `.tcw/prompts/`. Those are the
folders TCW-196 plans to recommend to TCW users, so the examples follow the
advice the guides will give. A `file:` path is read from the project root
and must stay inside it (`tcw/config.py:100-111`), which `.tcw/` is.
Nothing in TCW reads or objects to other folders inside `.tcw/`: the
project is marked by `.tcw/tcw-config.yaml` alone
(`tcw/project_files.py:96-114`). If TCW-196 settles on different folders
before this item is implemented, the examples follow it.

The `pre` hook in row 6 refuses the move from `spec` to `plan` unless the
item's `spec/spec.md` has an `## Acceptance criteria` heading. It prints
why on standard error. The binding for row 5's `when:` uses the tag `bug`,
so the extra prompt text appears only for items tagged `bug`.

### 4. Tests

A new test module, `tests/test_examples.py`. It uses the in-process `tcw`
fixture from `tests/objectcli.py:39-49` (which calls `tcw.cli.main`) and the
suite's existing isolation in `tests/conftest.py`: `TCW_PROJECT_*` and
`TCW_*__*` cleared, personal configuration off, and the XDG folders inside
`tmp_path` (lines 144-199).

1. **Each test works on a copy.** It copies the whole setup folder (for
   example all of `examples/complex/`) into `tmp_path` first. Writing
   commands then never touch the checked-in files, and the sibling search
   sees only that setup's projects, as it would for a reader.
2. **One test per row of Design 2**, named `test_<row>_<what>`. Each runs the
   commands a reader would run and checks the exit code and a specific piece
   of output or file content. Row 10 removes `TCW_NO_PERSONAL_CONFIG` and
   copies the template into place. Row 11 sets the override variable. Row 26
   moves `payments` out of the copied setup and sets `TCW_PROJECT_PAYMENTS`.
   Row 13 also copies `recipes-mobile` alone and checks that `tcw validate`
   reports its parent as unresolved and exits 0 (UC-6).
3. **A guard test**: `tcw validate` on every project in every setup exits 0
   with no `error:` line (row 12), and every project ID under `examples/` is
   unique and is not `tcw`.

Bare `pytest` collects only `tests/` (`testpaths`, `pyproject.toml:36-45`),
so no test file goes under `examples/`.

### 5. Repository-wide checks the examples meet

- `tests/test_documented_cli_surface.py` checks every tracked `*.md` file
  outside `ARCHIVAL`, so `tcw` commands written in the examples' READMEs and
  documents must use real verbs and flags. `examples/` is **not** added to
  `ARCHIVAL`; the check is welcome there. The examples' work items have
  folders named `docs/work/` *inside their own projects*, and `ARCHIVAL`
  matches by prefix from the repository root (`"docs/work/"`), so they stay
  checked. They are written to pass.
- `tests/test_committed_paths.py` refuses `/Users/`, `/home/` and
  `C:\Users\` in tracked YAML, JSON and TOML. The examples hold relative
  paths only.
- No symbolic links in the examples (`tests/test_plugin_manifests.py:256-276`
  checks for self-referencing ones).
- The repository is public: every name is made up and generic.

## Abstraction litmus test

No new operation, and no change to an existing one. The change adds files
under `examples/` and a test module. Every behavior the examples show is
reached through the existing CLI, and the examples' work items use the
filesystem backend, as the request's constraints say.

## Use cases

- **UC-1**: `unary` is one. It costs a single project nothing: TCW does not
  change.
- **UC-2**: `payments` is a library that `shop` reads as a parent.
- **UC-3**: `complex` is a monorepo layout. Its projects are subfolders of
  one repository, and inheritance goes several levels deep.
- **UC-4**: not shown. Its stores live in another repository, which a
  checked-in example cannot reproduce without a second repository. The
  committed manifest (row 25) shows a project being located, which UC-4
  relies on.
- **UC-5, UC-7**: not shown. UC-5 needs Jira, and UC-7 needs a published
  remote.
- **UC-6**: the test in Design 4, point 2, row 13.
- **UC-8**: not shown as such, although the three setups sit side by side
  under `examples/` as separate families. The unique-ID rule (Design 1)
  keeps them from finding each other.
- **S-3**: filesystem backend only (non-goal: Jira).
- **S-5**: row 10.
- **S-9**: Design 1's `tcw-version` reasoning.
- **S-10**: the examples are projects inside another project's repository.
  The search never looks inside a project (S-10, first point), so TCW's root
  project never reads them: `tcw validate` at the root scans only its own
  stores (`tcw/validate.py:172-178`).
- **S-11**: Design 3, rule 1.

Checklist:

1. Projects are located by both the search (row 13) and a manifest (row 25).
2. Nothing writes to another project; row 31 shows the refusal.
3. Parent links, several levels (row 23) and a missing parent (row 13).
4. Filesystem only, by request.
5. Unattended runs are not touched.
6. No harness feature is involved.
7. Nothing stops halfway; the tests work on copies.
8. No cost to UC-1.
9. No file format or key changes.
10. Each claim is tested in the setup that makes it (Design 4).

## Acceptance criteria

1. `examples/` holds the layout in Design 1, with the project IDs given
   there, each project folder named after its ID, and a `README.md` in
   `examples/`, `examples/unary/`, `examples/simple-inheritance/` and
   `examples/complex/`.
2. Every row of Design 2 not marked *(test only)* is present in the project
   and file its **Shown in** cell names, and is named in that setup's README
   with the file to open and at least one command to try.
3. Every row of Design 2 has a test in `tests/test_examples.py` whose name
   starts `test_<row>_`, and that test fails if the row's feature is removed
   from the example. (Checked at review by breaking each example and watching
   its test fail; see the Coverage table.)
4. From a fresh clone, with no environment variables set and no personal
   configuration, `tcw -C examples/<setup>/<project> validate` exits 0 with
   no `error:` line for every project (and `tcw -C examples/unary validate`
   for `bookshelf`).
5. No file under `examples/` runs `git` (checked by `grep -rnw git
   examples/ --include=*.sh` printing nothing, and by reading every hook
   binding in the examples' configs).
6. Running `git status` after bare `pytest` shows no change under
   `examples/`.
7. Every project ID under `examples/` is unique and none is `tcw` (the guard
   test, Design 4, point 3).
8. Bare `pytest` passes, including `tests/test_documented_cli_surface.py`
   and `tests/test_committed_paths.py`, with `examples/` not added to any
   exclusion list.
9. Every file under `examples/` that carries a `tcw-version` says `4.3.0`.
10. This change leaves `evals/seed_fixture.py`, `tests/migrate/fixtures.py`,
    `docs/guide/examples/commit-item-after-move.sh`, `README.md`,
    `docs/guide/` and `.tcw/tcw-config.yaml` unchanged. (TCW-195 plans to
    move the hook script; that is its change, not this one.)
11. Every hook script in the examples is under its project's `.tcw/hooks/`,
    and every prompt file bound with `file:` is under its project's
    `.tcw/prompts/`.

### Coverage

The axes are the 32 rows of Design 2. Each row's cell is the test that covers
it, and in the second column, whether the feature also lives in a checked-in
file (criterion 2).

| Row | Test (`tests/test_examples.py`) | In a file |
| --- | --- | --- |
| 1 | `test_01_taxonomy` | yes |
| 2 | `test_02_capabilities` | yes |
| 3 | `test_03_items_at_every_stage` | yes |
| 4 | `test_04_item_details` | yes |
| 5 | `test_05_stage_prompt_bindings` | yes |
| 6 | `test_06_pre_and_post_hooks` | yes |
| 7 | `test_07_procedure_extended` | yes |
| 8 | `test_08_tags_and_documentation` | yes |
| 9 | `test_09_hook_limits` | yes |
| 10 | `test_10_personal_configuration` | yes (template) |
| 11 | `test_11_environment_override` | n/a: a variable, not a file |
| 12 | `test_12_every_project_validates` | yes |
| 13 | `test_13_parent_found_next_door` (and its missing-parent case) | yes |
| 14 | `test_14_inherited_records` | yes |
| 15 | `test_15_capability_override` | yes |
| 16 | `test_16_taxonomy_override` | yes |
| 17 | `test_17_attached_documents` | yes |
| 18 | `test_18_undo_override` | n/a: a command's effect |
| 19 | `test_19_inherited_tags` | yes |
| 20 | `test_20_add_at_inherited_path_refused` | n/a: a refusal |
| 21 | `test_21_drift` | yes |
| 22 | `test_22_disabled_stage` | yes |
| 23 | `test_23_three_levels_and_load_order` | yes |
| 24 | `test_24_two_parents` | yes |
| 25 | `test_25_manifest` | yes |
| 26 | `test_26_project_variable` | n/a: a variable, not a file |
| 27 | `test_27_inherit_per_link` | yes |
| 28 | `test_28_children_and_scope_down` | yes |
| 29 | `test_29_cross_project_items` | yes |
| 30 | `test_30_front_matter_layout` | yes |
| 31 | `test_31_change_to_another_project_refused` | n/a: a refusal |
| 32 | `test_32_project_commands` | yes |

## Risks

- **A reader running writing commands changes checked-in files.** For
  example, `tcw work advance` in `examples/unary` rewrites an item and the
  `post` hook appends to a log. The READMEs say so, and suggest copying the
  setup elsewhere first, or `git checkout -- examples/` afterwards.
- **The examples go stale against later releases.** A release that changes
  a format or a refusal will fail `tests/test_examples.py`, which is the
  point. The cost is that such a release also updates the examples.
- **The plugin install copies the examples.** The Claude and Codex plugin
  sources are the whole repository (`.claude-plugin/marketplace.json`
  `"source": "./"`), so a plugin install includes `examples/`. Nothing
  reads it there, and its size is small (a few hundred small text files at
  most). Acceptable; revisit if it grows.
- **Size.** 32 rows across 9 projects is a lot of content. The plan should
  build the setups one at a time (`unary`, then `simple-inheritance`, then
  `complex`), each with its tests, so a review can take them one at a time.
- **TCW-188** (a status a parent leaves for its children) would add a row to
  Design 2 if it lands first. If it lands after, it adds its own row then.

## Notes

The examples' READMEs and the index are reader-facing documentation, but
they live under `examples/`. Changing `README.md` and `docs/guide/` to point
at the examples, and to use their real output, is TCW-192.
