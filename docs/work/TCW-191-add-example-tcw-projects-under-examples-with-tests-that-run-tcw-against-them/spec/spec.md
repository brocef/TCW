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
is prose with invented output. The test suite builds many projects and
families of projects, but it builds them in code, in temporary folders, and
throws them away, so a reader can browse none of them and TCW-192 has no
real project to take output from.

- There is no `examples/` folder. The only file under an `examples` folder is
  `docs/guide/examples/commit-item-after-move.sh`, a hook script, not a
  project.
- The two largest project builders are `evals/seed_fixture.py` and
  `tests/migrate/fixtures.py`. The first seeds one project for the eval
  harness. It needs fresh dates, random markers (`secrets.token_hex`, around
  lines 527-535) and a git history to compare against (lines 20-24). The
  second writes literal TCW 3.x files (lines 3-4) that `tcw` refuses to read
  until migrated (`tcw/project_files.py:158-160`).
- Some features have no CLI command and are reached only by editing files,
  so prose is the only way a reader learns them today. `prependedDocs` and
  `appendedDocs` are set by hand: `--field` accepts only the fields in
  `CAP_FIELDS` (`tcw/store/base.py:1274-1277`), and the two are structural
  fields (`_CAP_STRUCTURAL`, `tcw/store/fs.py:3084`) composed into the body
  by `_compose_body` (`tcw/store/fs.py:3137-3161`).

## Goals

1. Three example setups under `examples/`, checked in, that a reader can
   browse on GitHub and run `tcw` in after a fresh clone with no setup:
   `unary`, `simple-inheritance` and `complex` (Design 1).
2. Between them, the examples show every feature in the feature list
   (Design 2). Each feature is shown in a named project, or, where no file
   can hold it, by a test and a command the README lists.
3. Tests that run real `tcw` commands against the examples, both in place in
   the checkout and on copies of the tracked files. Each feature in Design 2
   has at least one test, so a change to TCW that breaks an example, or the
   behavior it shows, fails the suite.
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
  examples. Both need things a checked-in project cannot give (see
  **Problem**). They stay as they are.
- Shipping the examples in the `tcw-cli` wheel. They are not in it today and
  will not be: `[tool.setuptools.packages.find] include = ["tcw*"]`
  (`pyproject.toml:29-30`).
- New TCW features. A gap the examples expose is filed as its own item.
- Testing `tcw serve` against the examples. The READMEs mention it as
  something to try; the web app has its own tests.
- **Features cut on purpose** (each needs no outside service, but is left
  out to keep the examples readable):
  - a personal manifest (`.tcw/tcw-manifest.local.yaml`): like the personal
    configuration file, it cannot be committed, and row 25 already shows a
    manifest;
  - `inherit: none` on a parent link: row 27 shows a per-link list, which is
    the same key;
  - `work.jira` inheritance (Jira).

## Design

### 1. The setups and their projects

Every project lives in a folder named after its project ID, inside its
setup's folder. A setup's folder is never itself a project.

```
examples/
├── README.md                     index: what each setup shows
├── unary/
│   ├── README.md
│   └── bookshelf/                project `bookshelf`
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

Eight projects in all. Their IDs follow two rules:

- **None is `tcw`.** A child finds its parent by testing the folders next to
  it, then each folder above it, but never the neighbours of those folders
  (`search_rounds`, `tcw/store/project.py:381-425`; `_candidates_from`,
  `:2453-2462`). This repository's root is one of the folders above every
  example, and its project ID is `tcw` (`.tcw/tcw-config.yaml:2`). An
  example that named `tcw` as a parent would reach TCW's own project.
- **No ID is used twice.** The search cannot cross from one setup to
  another, so this is not needed for correctness. It is for readers: a full
  identifier such as `shop.capabilities/checkout` then names one thing in
  the whole folder.

The setups:

- **unary** (UC-1). One project with no parents. It shows everything a
  single project can do (Design 2, rows 1-12 and 33-37).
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
    before the search (`docs/guide/multi-repo.md:216-252`). For the same
    reason `payments` finds `company` through its own committed manifest,
    `libraries/payments/.tcw/tcw-manifest.yaml`.
  - Per-link `inherit:` choices, `children:`, work items that refer to
    another project's items, and the `front-matter` record layout.

  It shows rows 23-32.

Content is in one small, made-up domain per setup, written in plain
language: books lent from a shelf, recipes, an online shop. It is large
enough to show each feature and no larger. It is created with personal
configuration off and without `--assign-me`, so no real name reaches the
files. Any assignee is a made-up name given with `--assignee`.

**`tcw-version`.** `version_problem` accepts any 4.x file no newer, in major
and minor, than the running TCW, and ignores the patch number
(`tcw/project_files.py:142-165`). Writers keep a file's existing version line
(`tcw/object_folders.py:653-663`), so running commands does not churn it.
Every example file declares a 4.x version no newer than the TCW release in
`tcw/__init__.py` when this change merges, and `shop-web`, whose
`record-layout` is `front-matter`, declares at least `4.3.0`, the first
release that reads that key (`tcw/validate.py:623-646`). Files the CLI writes
carry the version of the TCW that wrote them, so they are left as written.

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
| 2  | Capabilities: all five statuses, with the fields two of them require (`Partial` needs `Gaps`, `Blocked` needs `Blocked by`, `tcw/store/fs.py:3742-3746`); `Subject`, `Feature`, `Priority`, `Lifecycle`, `Superseded by`, `Roles`, `When`; a capability under another (`parent:`) | `bookshelf` |
| 3  | Work items at every stage an item can be at: inbox, request, spec, plan, implement, review, qa, completed and discarded; and a completed item with a postmortem document, since `postmortem` is a side stage no item is moved into (`tcw/work/advance.py:64-66`) | `bookshelf` |
| 4  | Item details: a child item nested in its parent's folder, `blocked-by`, priority, effort, complexity, tags, an assignee, comments, a handoff, implement and verdict rounds, `capabilities.yaml` | `bookshelf` |
| 5  | Stage prompts built from each binding kind: `blob`, `file`, `generate` (a script that uses `TCW_CONFIG_DIR`), `skill`, `inherit: true` (TCW's own text); bindings limited with `when: {tags: …}` and `when: {not-tags: …}`; the `{{tcw:request}}` marker | `bookshelf/.tcw/tcw-config.yaml` |
| 6  | Hooks: a `pre` that refuses a move unless a condition holds, and a `post` with a visible effect, both POSIX `sh` scripts in the project that use the hook environment variables | `bookshelf/.tcw/hooks/` |
| 7  | A procedure extended with the project's own text after TCW's (`inherit: true`) | `bookshelf`, `create-work` |
| 8  | Tags, documentation entries, and a prompt using `{{tcw:documentation}}` | `bookshelf` |
| 9  | `work.hooks` limits, `timeout` and `output-cap`, set in the configuration. The test shows the timeout stopping a hook (Design 4, point 2) | `bookshelf/.tcw/tcw-config.yaml` |
| 10 | Personal configuration: a template the reader copies to `.tcw/tcw-config.local.yaml` (with `user.name`, used by `--assign-me`, and a personal prompt), and `.tcw/.gitignore` keeping it untracked | `bookshelf/personal-config.example.yaml` |
| 11 | An environment override, `TCW_<KEY>__<PROJECT>` (`tcw/config_keys.py:33`) | `bookshelf` README *(test only)* |
| 12 | `tcw validate` passes with no error | every project |
| 13 | A parent found with no setup: the child sits next to it | `recipes-mobile` |
| 14 | Inherited taxonomy and capabilities, full identifiers, `--scope up` | `recipes-mobile` |
| 15 | A capability override written by `capabilities set`, shown by `show` on its `overrides:` line | `recipes-mobile` |
| 16 | A taxonomy override holding only what differs (labels) | `recipes-mobile` |
| 17 | `prependedDocs` and `appendedDocs`: the parent declares one list, the child's override adds the other, each entry written `resources/<file>` and read from its declaring project. A second child override lists neither and keeps the parent's. | `recipes`, `recipes-mobile` |
| 18 | Undoing an override: `capabilities reset`, and `taxonomy rm` of a taxonomy override | `recipes-mobile` *(test only)* |
| 19 | Inherited configuration: `work.tags` with `- inherit: true` | `recipes-mobile` |
| 20 | `capabilities add` at an inherited path refused (exit 3) | `recipes-mobile` *(test only)* |
| 21 | `capabilities drift`, which exits 1 when it reports anything (`tcw/capabilities/cli.py:189-209`) | `recipes-mobile` |
| 22 | A disabled stage (`qa`), and a completed item that therefore needs only its review verdict | `recipes-mobile` |
| 23 | A three-level chain, and its load order in `tcw project info` | `company` → `shop` → `shop-web` |
| 24 | Two parents that both define one path, and the remedy TCW asks for: `shop` keeps its own object at that path (Design 2.1) | `shop` |
| 25 | A committed manifest that places a project the search cannot find | `shop/.tcw/tcw-manifest.yaml` |
| 26 | `TCW_PROJECT_<ID>` placing a project that has moved | `shop` *(test only)* |
| 27 | Per-link `inherit:`: `shop-web` takes `[taxonomy, capabilities]` and not `config`, so it does not get `shop`'s tags | `shop-web` |
| 28 | `children:` with the name-back rule, and `--scope down` | `shop` |
| 29 | Items that refer to another project's items: a `blocked-by` naming a `payments` item, and a `parent` naming a `shop` item | `shop-mobile`, `shop-web` |
| 30 | `record-layout: front-matter` | `shop-web` |
| 31 | A change to another project's object refused (exit 3) | `shop-web` *(test only)* |
| 32 | `tcw project list`, `info` and `config --origin` | `shop` |
| 33 | `tcw://` addresses: links between objects in descriptions, which `tcw validate` checks (`docs/guide/linking-and-validation.md:39-112`) | `bookshelf` |
| 34 | The built-in gates refusing a move: the records gate (`capabilities.yaml`) and the completion gate (an accepted verdict) (`docs/guide/work.md:326-352`) | `bookshelf` *(test only)* |
| 35 | A forced move with `--force --reason`, and the comment it records | `bookshelf` *(test only)* |
| 36 | `tcw work discard` with a reason, and reopening a finished item | `bookshelf` (the discarded item); reopening *(test only)* |
| 37 | Renaming and moving an object, in each of `taxonomy`, `capabilities` and `work` | `bookshelf` *(test only)* |

Two things limit what the examples show, and the READMEs say so:

- Only `work.tags` and `work.jira` cross a parent link (`INHERITED_KEYS`,
  `tcw/config.py:69`). Stages, hooks, procedures and documentation entries
  are each project's own, so "inherited configuration" means tags (row 19).
- A personal file cannot be committed. A tracked one draws a `tcw validate`
  warning (`TRACKED_PERSONAL_FILE`, `tcw/validate.py:569-571`), so row 10
  ships a template, not the file itself.

#### 2.1 Row 24: two parents defining one path

When `company` and `payments` both hold an object at one path and neither
inherits it from the other, `tcw validate` in every project below them warns
that the two "each have an object at this path, and neither inherits it from
the other" and says which one it uses (`tcw/store/base.py:676`). The
warning is TCW asking the project to decide. The example shows the decision:
`shop` keeps its own object at that path, so `tcw validate` is clean in
`shop`, `shop-web` and `shop-mobile`. The README explains what happens
without it, and the test removes `shop`'s object in a copy and checks for
the warning and for the last-listed parent's object winning.

### 3. Hooks in the examples

The examples sit inside TCW's own repository, so their hooks are written
under these rules:

1. **No hook runs git.** A hook runs with the project root as its working
   directory (`tcw/work/hooks.py:78-80`), which is inside this repository's
   checkout, so a `git commit` there would write to TCW's history. The
   `post` hook in row 6 appends one line per move to `resources/moves.log`
   in the moved item's folder (`$TCW_ITEM_PATH`), naming `TCW_FROM_STAGE`
   and `TCW_STAGE` (`tcw/work/advance.py:164-180`). The README points at
   `docs/guide/configuration.md` for the git-committing variant.
2. **A `pre` hook has no side effects.** `--dry-run` runs the gates and
   `pre` hooks before it returns (`tcw/work/advance.py:264-275`), so a
   `pre` that writes anything would write on a dry run.
3. **POSIX `sh`**, like `docs/guide/examples/commit-item-after-move.sh`,
   with nothing beyond what CI's `ubuntu-latest` and macOS provide. Each
   binding runs its script as `sh .tcw/hooks/<name>.sh`, so the file's
   executable bit never matters.

The `pre` hook in row 6 refuses the move from `spec` to `plan` unless the
item's `spec/spec.md` has an `## Acceptance criteria` heading, and says why
on standard error. Row 5's `when: {tags: …}` binding uses the tag `bug`, so
its extra prompt text appears only for items tagged `bug`.

**Where the files live.** Hook scripts go in each project's `.tcw/hooks/`,
and prompt files bound with `file:` in `.tcw/prompts/`. Those are the
folders TCW-196 plans to recommend to TCW users, so the examples follow the
advice the guides will give. A `file:` binding in `.tcw/tcw-config.yaml` is
read from the project root (`tcw/config.py:100-111`), and a path that leaves
the project is refused (`_confined`, `tcw/work/resolve.py:106-123`); `.tcw/`
is inside it. Nothing in TCW objects to other folders inside `.tcw/`: the
project is marked by `.tcw/tcw-config.yaml` alone
(`tcw/project_files.py:96-114`). If TCW-196 settles on different folders
before this item is implemented, the examples follow it.

### 4. Tests

A new test module, `tests/test_examples.py`. It uses the in-process `tcw`
fixture from `tests/objectcli.py:39-49` (which calls `tcw.cli.main`) and the
suite's existing isolation in `tests/conftest.py`: `TCW_PROJECT_*` and
`TCW_*__*` cleared, personal configuration off, and the XDG folders inside
`tmp_path` (lines 144-199).

1. **Two ways of running, because a reader runs in place.**
   - **In place, read-only.** The guard test (point 3) runs `tcw -C
     <project> validate` on each project in the real checkout. That is what
     a reader with a fresh clone runs. It covers the git-based check for a
     tracked personal file (`tcw/validate.py:569`), the climb past TCW's
     root project, and the linked-worktree handling of the search
     (`tcw/store/project.py:381-467`), none of which a copy outside git
     reaches. `validate` writes nothing.
   - **On a copy, for everything else.** A test that writes, or that needs a
     changed setup, copies the setup's files as git lists them, into
     `tmp_path`: tracked files, plus new files git does not ignore (`git
     ls-files --cached --others --exclude-standard examples/<setup>`, the
     listing `tests/test_documented_cli_surface.py:63-70` already uses), so
     that a test works before its files are first committed. That keeps out
     what a developer's own trying-out leaves in the working tree: a
     `.tcw/tcw-config.local.yaml` is ignored by the example's
     `.tcw/.gitignore`, and each project's own `.gitignore` ignores
     `resources/moves.log`, which the row-6 hook writes. In CI, where every
     file is tracked, the copy is what a fresh clone holds. The sibling search then sees only
     that setup's projects, as it does for a reader.
2. **One test per row of Design 2**, named `test_<row>_<what>`. Each runs the
   commands a reader would run and checks the exit code and a specific piece
   of output or file content. Some rows change the copy first:
   - row 9 adds a script that sleeps, binds it as a `pre`, and sets a
     one-second `work.hooks.timeout` in the copy's configuration, then
     checks that the move is refused because the hook was stopped (an
     override variable cannot set it: `work.hooks.timeout` is a shared key,
     and only keys of the allowed list may be overridden);
   - row 10 removes `TCW_NO_PERSONAL_CONFIG` and copies the template into
     place;
   - row 11 turns personal configuration on and sets
     `TCW_USER_NAME__BOOKSHELF`, and checks that a variable naming a shared
     key is refused;
   - row 13 also copies `recipes-mobile` alone and checks that
     `tcw validate` reports its parent as unresolved and exits 0 (UC-6);
   - row 24 removes `shop`'s own object (Design 2.1);
   - row 26 moves `payments` out of the copied setup and sets
     `TCW_PROJECT_PAYMENTS`, and `TCW_PROJECT_COMPANY` too, since the moved
     `payments`' own manifest still places `company` relative to its old
     folder.
3. **A guard test.** For every project in every setup, in place: `tcw -C
   <project> validate` exits 0 with no `error:` line and no `warning:` line
   (row 12). Every project ID under `examples/` is unique and is not `tcw`.
   No hook script under `examples/` invokes `git` (no line whose first word,
   or whose first word after `;`, `&&`, `||` or `|`, is `git`).

Bare `pytest` collects only `tests/` (`testpaths`, `pyproject.toml:36-45`),
so no test file goes under `examples/`.

### 5. Reading the examples safely

A setup's folder, and `examples/` itself, holds no `.tcw/`, so a `tcw`
command run there finds this repository's own project, by walking up to the
nearest `.tcw/tcw-config.yaml` (`find_marker`,
`tcw/project_files.py:96-114`). That project keeps its work in Jira
(`.tcw/tcw-config.yaml:4`), so a contributor with TCW's Jira credentials who
typed `tcw work new` one folder too high would create a real ticket. So:

- every command in every example README either starts with `cd` into a
  project folder or uses `tcw -C <project folder>`;
- `examples/README.md` says, near the top, that commands must be run in a
  project folder and why;
- each README says that writing commands change the checked-in files, and
  suggests copying the setup elsewhere first, or `git checkout --
  examples/` afterwards.

### 6. Keeping the examples current

The tests keep the examples working. To keep their READMEs current, this
change adds one documentation entry to this repository's
`.tcw/tcw-config.yaml` under `work.documentation`: path
`examples/<setup>/README.md`, trigger `Public-API`, description saying to
update an example's README when the commands or behavior it lists change.
`Public-API` is the trigger the README's own entry already uses.

### 7. Repository-wide checks the examples meet

- `tests/test_documented_cli_surface.py` checks every tracked `*.md` file
  outside `ARCHIVAL`, so `tcw` commands written in the examples' READMEs and
  documents must use real verbs and flags and name no refused key.
  `examples/` is **not** added to `ARCHIVAL`. `ARCHIVAL` matches by prefix
  on paths from the repository root (`"docs/work/"`,
  `tests/test_documented_cli_surface.py:37-49, 63-70`), so the examples' own
  `docs/work/` folders, under `examples/…`, stay checked, and their item
  documents are written to pass.
- `tests/test_committed_paths.py` refuses `/Users/`, `/home/` and
  `C:\Users\` in tracked YAML, JSON and TOML. The examples hold relative
  paths only.
- No symbolic links in the examples (`tests/test_plugin_manifests.py:256-276`
  checks for self-referencing ones).
- TCW-195 plans a test that every tracked `.md` file matches a folder rule.
  That session has agreed to give `examples/**` one rule, "example
  projects".
- The repository is public: every name is made up and generic.

## Abstraction litmus test

No new operation, and no change to an existing one. The change adds files
under `examples/`, a test module, and one documentation entry in
configuration. Every behavior the examples show is reached through the
existing CLI, and the examples' work items use the filesystem backend, as the
request's constraints say.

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
- **UC-6**: the missing-parent case of row 13's test (Design 4, point 2).
- **UC-8**: the three setups sit side by side under `examples/` as separate
  families, and the search cannot cross between them (Design 1).
- **S-3**: filesystem backend only (non-goal: Jira).
- **S-4**: the examples work from a clone, and from a linked worktree such
  as `.claude/worktrees/<name>`. The search climbs a linked worktree's own
  folders and finds a sibling parent there (`search_rounds`,
  `tcw/store/project.py:381-425`), and `shop`'s manifest path is relative.
  The in-place guard test runs wherever the suite runs, worktrees included.
- **S-5**: row 10.
- **S-9**: Design 1's `tcw-version` rule.
- **S-10**: the examples are projects inside another project's repository.
  The search never looks inside a project (S-10, first point), so TCW's root
  project never reads them: `tcw validate` at the root scans only its own
  stores (`tcw/validate.py:172-178`). The other direction, a command run in
  a setup folder reaching TCW's root project, is Design 5.
- **S-11**: Design 3, rule 1.

Checklist:

1. Projects are located by the search (row 13), a manifest (row 25) and a
   variable (row 26).
2. Nothing writes to another project; row 31 shows the refusal.
3. Parent links, several levels (row 23), two parents (row 24) and a missing
   parent (row 13).
4. Filesystem only, by request.
5. Unattended runs are not touched.
6. No harness feature is involved.
7. Nothing stops halfway; tests that write work on copies.
8. No cost to UC-1.
9. No file format or key changes.
10. Each claim is tested in the setup that makes it, and in place where a
    reader would run it (Design 4).

## Acceptance criteria

1. `examples/` holds the layout in Design 1: the eight projects with the IDs
   given there, each in a folder named after its ID, and a `README.md` in
   `examples/`, `examples/unary/`, `examples/simple-inheritance/` and
   `examples/complex/`. No setup folder holds a `.tcw/`.
2. Every row of Design 2 not marked *(test only)* is present in the project
   and file its **Shown in** cell names, and is named in that setup's README
   with the file to open and at least one command to try. Every row marked
   *(test only)* is named in the README with the command to try.
3. Every row of Design 2 has a test in `tests/test_examples.py` whose name
   starts `test_<row>_`. For every row with an entry in the **Removal**
   column of the Coverage table, making that edit to the example makes that
   test fail. Rows whose Removal entry is `n/a` are checked instead by the
   test asserting the specific exit code and message of the refusal or
   effect.
4. For each of the eight projects, `tcw -C <path> validate`, run from the
   repository root of a fresh clone, with no `TCW_*` environment variables
   and no personal configuration, exits 0 and prints no `error:` or
   `warning:` line. The paths are `examples/unary/bookshelf`,
   `examples/simple-inheritance/recipes`,
   `examples/simple-inheritance/recipes-mobile`, `examples/complex/company`,
   `examples/complex/libraries/payments`, `examples/complex/shop`,
   `examples/complex/shop-web` and `examples/complex/shop-mobile`. The guard
   test runs exactly this in CI.
5. No hook script under `examples/` invokes `git` (the guard test's check,
   Design 4, point 3), and every hook binding in the examples runs a script
   under its project's `.tcw/hooks/` with `sh`.
6. Running `git status` after bare `pytest` shows no change under
   `examples/`.
7. Every project ID under `examples/` is unique and none is `tcw` (the guard
   test).
8. Bare `pytest` passes, including `tests/test_documented_cli_surface.py`
   and `tests/test_committed_paths.py`, with `examples/` not added to any
   exclusion list.
9. Every `tcw-version` under `examples/` is a 4.x version no newer, in major
   and minor, than `tcw/__init__.py`'s `__version__`, and every one in
   `shop-web` is at least `4.3.0`.
10. This change leaves `evals/seed_fixture.py`, `tests/migrate/fixtures.py`,
    `docs/guide/examples/commit-item-after-move.sh`, `README.md` and
    `docs/guide/` unchanged. Its only change to `.tcw/tcw-config.yaml` is the
    documentation entry in Design 6. (TCW-195 plans to move the hook script;
    that is its change, not this one.)
11. Every prompt file bound with `file:` in the examples is under its
    project's `.tcw/prompts/`.
12. Every `tcw` command in a README under `examples/` either follows a `cd`
    into a project folder in the same code block or uses `tcw -C` with a
    project folder (Design 5), and `examples/README.md` carries the warning
    Design 5 describes.

### Coverage

The axes are the 37 rows of Design 2. **Removal** is the edit to the example
that criterion 3 says must make the row's test fail; `n/a` means the row is
a variable, a refusal or a command's effect, with no file to remove.

| Row | Test (`tests/test_examples.py`) | Removal |
| --- | --- | --- |
| 1 | `test_01_taxonomy` | delete the nested taxonomy entry |
| 2 | `test_02_capabilities` | delete the `Blocked` capability |
| 3 | `test_03_items_at_every_stage` | delete the item at `qa` |
| 4 | `test_04_item_details` | delete the nested child item's folder |
| 5 | `test_05_stage_prompt_bindings` | delete the `generate` binding |
| 6 | `test_06_pre_and_post_hooks` | delete the `pre` binding |
| 7 | `test_07_procedure_extended` | delete `work.procedures.create-work` |
| 8 | `test_08_tags_and_documentation` | delete `work.documentation` |
| 9 | `test_09_hook_limits` | delete `work.hooks` |
| 10 | `test_10_personal_configuration` | delete the template file |
| 11 | `test_11_environment_override` | n/a: a variable |
| 12 | `test_12_every_project_validates` | n/a: the guard test itself |
| 13 | `test_13_parent_found_next_door` | delete `parents:` from `recipes-mobile` |
| 14 | `test_14_inherited_records` | delete a capability from `recipes` |
| 15 | `test_15_capability_override` | delete the override's record |
| 16 | `test_16_taxonomy_override` | delete the taxonomy override |
| 17 | `test_17_attached_documents` | delete the child's `appendedDocs` |
| 18 | `test_18_undo_override` | n/a: a command's effect |
| 19 | `test_19_inherited_tags` | delete `- inherit: true` from the child's tags |
| 20 | `test_20_add_at_inherited_path_refused` | n/a: a refusal |
| 21 | `test_21_drift` | rule on the unreviewed capability (set its status) |
| 22 | `test_22_disabled_stage` | delete `qa: {enabled: false}` |
| 23 | `test_23_three_levels_and_load_order` | delete `shop` from `shop-web`'s `parents:` |
| 24 | `test_24_two_parents` | delete `payments` from `shop`'s `parents:` |
| 25 | `test_25_manifest` | delete `shop/.tcw/tcw-manifest.yaml` |
| 26 | `test_26_project_variable` | n/a: a variable |
| 27 | `test_27_inherit_per_link` | delete `inherit:` from `shop-web`'s link |
| 28 | `test_28_children_and_scope_down` | delete `children:` from `shop` |
| 29 | `test_29_cross_project_items` | delete the `blocked-by` line |
| 30 | `test_30_front_matter_layout` | delete `record-layout:` from `shop-web` |
| 31 | `test_31_change_to_another_project_refused` | n/a: a refusal |
| 32 | `test_32_project_commands` | delete `work.tags` from `company`, so `config --origin` in `shop` no longer names it |
| 33 | `test_33_tcw_links` | delete the `tcw://` link |
| 34 | `test_34_built_in_gates` | n/a: a refusal |
| 35 | `test_35_forced_move` | n/a: a command's effect |
| 36 | `test_36_discard_and_reopen` | delete the discarded item |
| 37 | `test_37_rename_and_move` | n/a: a command's effect |

## Risks

- **A reader running writing commands changes checked-in files.** Design 5
  makes the READMEs say so.
- **The examples go stale against later releases.** A release that changes
  a format or a refusal will fail `tests/test_examples.py`, which is the
  point. The cost is that such a release also updates the examples. The 5.0
  work-system overhaul on branch `v5` will need the work-heavy rows (3-9,
  22, 29, 34-37) converted when it lands.
- **The plugin install copies the examples.** The Claude and Codex plugin
  sources are the whole repository (`.claude-plugin/marketplace.json`
  `"source": "./"`), so a plugin install includes `examples/`. Nothing
  reads it there, and the examples are small text files. Acceptable; revisit
  if they grow.
- **Size.** 37 rows across 8 projects is a lot of content. The plan builds
  the setups one at a time (`unary`, then `simple-inheritance`, then
  `complex`), each with its tests, so a review can take them one at a time.
  If `complex` cannot be kept to one review's size, it is split into its own
  item at plan.
- **TCW-188** (a status a parent leaves for its children) would add a row to
  Design 2 if it lands first. If it lands after, it adds its own row then.

## Notes

- The examples' READMEs and the index are reader-facing documentation, but
  they live under `examples/`. Changing `README.md` and `docs/guide/` to
  point at the examples, and to use their real output, is TCW-192.
- Review round 1 (adversarial spec review, 2026-12-10) found a TCW gap
  outside this item's scope: `tcw capabilities add --status Partial`
  succeeds and writes a record that `tcw validate` then rejects ("Partial
  requires Gaps"). It is to be filed separately, not fixed here.
