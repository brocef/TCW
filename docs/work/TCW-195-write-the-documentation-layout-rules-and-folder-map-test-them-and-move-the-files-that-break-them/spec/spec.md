# Spec — Write the documentation layout rules and folder map, test them, and move the files that break them

> **Decided by the user, 2026-12-11: TCW-192 no longer blocks this item.**
> Nothing here depends on what TCW-192 produces; the blocker only fixed the
> order of two items that both edit `README.md` and `docs/guide/*.md`. The two
> now run at the same time, and whichever merges into `main` second rebases
> onto the other and resolves the text conflicts. Where this spec or its plan
> says TCW-192 must be merged first, or that this item stops until it is,
> that no longer applies; sample blocks in the README and guides may still be
> the hand-written ones when this item runs, and this item leaves their
> content alone.

Child of TCW-194. The agreed layout is in TCW-194's `resources/design.md`; this spec
turns it into checkable changes. It assumes TCW-190 to TCW-193 are merged
first (TCW-192 blocks this item): `examples/` exists, and the sample blocks in
`README.md` and `docs/guide/*.md` have been rewritten from real output.

## Capability changes

One user-visible behavior changes: the error messages raised at five places in TCW's code name the 2.8 to 3.0
migration guide by its path in the TCW repository, and that path changes
(Design 8). The capability records that quote the message change with it:

- changed: `tcw.capabilities/cli/validate-a-project`,
  `tcw.capabilities/capabilities/validate-capabilities`,
  `tcw.capabilities/work/configure-the-work-lifecycle`,
  `tcw.capabilities/cli/override-the-team-configuration-for-myself`.

Ten more capability records only have a link target rewritten (Design 10.5);
what they describe does not change, so they are not declared. No new or
removed capabilities. No taxonomy changes.

## Problem

1. **Prompt files sit among ordinary documentation.** `.tcw/tcw-config.yaml`
   binds `docs/lifecycle/abstraction.md`, `harness.md`, `implementation.md`,
   `review.md`, `templates/spec.md` and `templates/spec-bug.md` into stage
   prompts (`.tcw/tcw-config.yaml:105-111`, `:123`, `:133-134`, `:141`), and
   `docs/procedures/create-work.md` into the `create-work` procedure (`:82`).
   Nothing in their location says that editing them changes what agents are
   told.
2. **There is no rule for where a new file goes.** `docs/` holds nine
   migration guides, a migration log, retired phase plans, a release runbook
   and the use-cases document at its top level, beside folders for guides and
   records. The closest thing to a rule is the `ARCHIVAL` list in
   `tests/test_documented_cli_surface.py:38-50`, which only says which files
   may name retired commands.
3. **Contributor material is in the user-facing README.** `README.md:405-488`
   ("Development") is for people working on TCW itself, inside the document
   that is the first thing a new user reads.
4. **Nothing checks that every Markdown file has a home.** Nothing fails when
   a file is added somewhere it does not belong.

## Goals

1. A written set of rules, `docs/development/documentation.md`, saying where
   each kind of Markdown file goes and how to decide for a new one.
2. A folder map in that document that gives every tracked Markdown file one
   category, and a test that fails when a file matches no row or more than one.
3. The files the map places elsewhere are moved, and every reference to them
   (configuration, links, tests, code comments, error messages) follows.
4. Every link that resolves today still resolves afterward, checked by a
   permanent test over every tracked Markdown file outside `docs/work/`.

## Non-goals

- Moving the TCW stores (`docs/taxonomy/`, `docs/capabilities/`, `docs/work/`).
  They stay at TCW's default location (TCW-194 `resources/design.md`, "Decisions").
- Moving `docs/release-notes/` or `docs/changelogs/`. `scripts/cut_version.py:37-39`
  reads their `upcoming/` folders.
- Rewriting the text of any moved document. Only link targets and paths
  change. In particular, the 2.8 to 3.0 migration guide's descriptions of this
  repository's configuration at the time (`docs/lifecycle/templates/...`,
  `docs/procedures/create-work.md`, `docs/guide/examples/...`) stay as
  written: they describe history, and `tests/test_migration_guide.py:217-225`
  and `:794-806` assert what the guide says, not where this repository's
  files are now.
- Rewriting the frozen test data that captures old configurations:
  `tests/fixtures/tcw-config-2.8.yaml` and
  `tests/migrate/data/repo-tcw-config-3x.yaml` (the second is compared
  byte for byte at `tests/migrate/test_migrate_config.py:105`). They record
  what the files said then.
- Editing `docs/work/**`, or any released `docs/changelogs/v*.md` or
  `docs/release-notes/v*.md` file. Released notes stay byte for byte as
  they are (`.prettierignore:24` states that policy). Their links into the
  moved upgrade guides keep resolving through the pointer files of Design 8.
- Recommending `.tcw/prompts/` to TCW users (TCW-196) and removing copies
  between guides and skills (TCW-197).
- Deriving `ARCHIVAL` in `tests/test_documented_cli_surface.py` from the map.
  Its entries are updated to the new paths; reading them from the map is a
  possible later change.

## Design

### 1. The rules document

`docs/development/documentation.md`, for contributors, people and agents. It
holds:

- **The decision steps**, in order, stopping at the first "yes", as in TCW-194
  `design.md`, "Steps for deciding where a new file goes".
- **The folder map** (Design 2), under the heading `## The folder map`.
- **What "subject: this repository" means**: a file describing how TCW itself
  is built, released or run as a project. A file describing how to use TCW
  is about the product.
- **The one named exception**: the configuration reference under
  `skills/configure/references/` is read by people as well as agents, but stays
  in the `configure` skill's folder (TCW-75; kept by the user's decision of
  2026-12-10, TCW-197). The decision steps name it, so a reader does not
  conclude from "`skills/` is for agents" that it belongs in `docs/guide/`.
- **The rule for files TCW reads on this repository's behalf** (decided by the
  user, 2026-12-10): anything used only by this repository's own TCW setup
  (its bound prompt files, its `pre` and `post` scripts) belongs in `.tcw/`;
  anything users of the plugin and library need lives elsewhere (`skills/`,
  `agents/`, `tcw/`, `scripts/` for what the plugin runs, `docs/guide/`). This
  is the rule that sends the prompt files to `.tcw/prompts/` and the two hook
  scripts to `.tcw/hooks/` (Design 4, 5 and 5a). It applies to Markdown and
  non-Markdown files alike, though the map (Design 2) covers Markdown only.

### 2. The folder map

**Format: a Markdown table in `docs/development/documentation.md`, which the
test parses.** No separate machine-readable file. Reason: people read the
rules in that document, and a separate YAML map would need its own
explanation there, so the two could disagree. One table is the only source.
The test finds the table under `## The folder map` and reads the first column
of each row as a pattern.

Columns: **Pattern** · **Category** · **Readers** (users, contributors, or
both) · **Person or agent** · **Purpose** (instructions, reference, rules,
record, or text given to an agent) · **Subject** (TCW, or this repository) ·
**Read by a program** (which one, or "no").

**Patterns** are written in backticks and must match a file's **whole path**
from the repository root, so `README.md` matches only the top-level README and
never `tests/cli/README.md`. `*` matches any characters except `/`. `**`
matches any characters including `/`, so `docs/release-notes/**` matches
`docs/release-notes/README.md` and `docs/release-notes/upcoming/x.md`. There
is no other syntax: no alternatives, no character classes. That is why the
pointer files of Design 8 have one row each (below): a pattern such as
`docs/migration-guide-*.md` would also accept a new guide written at the top
of `docs/`, which is exactly the misplaced file the test exists to catch.

The rows. The four descriptive columns are taken from the tree in TCW-194's
`design.md`; "both" under **Person or agent** means people and agents read it.

| Pattern | Category | Readers | Person or agent | Purpose | Subject | Read by a program |
| --- | --- | --- | --- | --- | --- | --- |
| `README.md` | Entry point for users | users | person | instructions | TCW | no |
| `CONTRIBUTING.md` | Entry point for contributors | contributors | person | instructions | this repository | no |
| `AGENTS.md` | Agent working rules | contributors | agent | rules | this repository | Codex and Pi load it at session start |
| `CLAUDE.md` | Link to the agent working rules | contributors | agent | rules | this repository | Claude Code loads it at session start |
| `skills/README.md` | Plugin skills index | contributors | person | reference | TCW | no |
| `skills/*/SKILL.md` | Plugin skills | users | agent | instructions | TCW | the plugin loaders of Claude Code, Codex and Pi |
| `skills/configure/references/*.md` | Configuration reference | users | both | reference | TCW | the plugin harness, through the `configure` skill |
| `skills/documentation-sync/references/*.md` | Plugin skill references | users | agent | instructions | TCW | the plugin harness, through the skill that links them |
| `skills/setup/references/*.md` | Plugin skill references | users | agent | instructions | TCW | the plugin harness, through the skill that links them |
| `skills/work/references/*.md` | Plugin skill references | users | agent | instructions | TCW | the plugin harness, through the skill that links them |
| `skills/work-create/references/*.md` | Plugin skill references | users | agent | instructions | TCW | the plugin harness, through the skill that links them |
| `agents/*.md` | Plugin agents | users | agent | instructions | TCW | Claude Code's plugin loader |
| `tcw/**` | TCW's built-in prompts and procedures | users | agent | text given to an agent | TCW | `tcw`, as package data |
| `.tcw/prompts/**` | This repository's stage and procedure prompts | contributors | both | rules, given to an agent | this repository | `tcw`, through `.tcw/tcw-config.yaml` |
| `docs/guide/**` | User guides | users | person | instructions and reference | TCW | no |
| `docs/upgrading/*.md` | Upgrade guides | users | person | instructions | TCW | no |
| `docs/migration-guide-0.10.X-to-0.11.0.md` | Pointer at an old upgrade-guide path | users | person | reference | TCW | no |
| `docs/migration-guide-0.12.X-to-0.13.0.md` | Pointer at an old upgrade-guide path | users | person | reference | TCW | no |
| `docs/migration-guide-0.14.X-to-0.15.0.md` | Pointer at an old upgrade-guide path | users | person | reference | TCW | no |
| `docs/migration-guide-0.15.X-to-0.16.0.md` | Pointer at an old upgrade-guide path | users | person | reference | TCW | no |
| `docs/migration-guide-0.21.X-to-1.0.0.md` | Pointer at an old upgrade-guide path | users | person | reference | TCW | no |
| `docs/migration-guide-1.X-to-2.0.0.md` | Pointer at an old upgrade-guide path | users | person | reference | TCW | no |
| `docs/migration-guide-2.4.X-to-2.5.0.md` | Pointer at an old upgrade-guide path | users | person | reference | TCW | no |
| `docs/migration-guide-2.8-to-3.0.0.md` | Pointer at an old upgrade-guide path | users | person | reference | TCW | no |
| `docs/migration-guide-3.X-to-4.0.0.md` | Pointer at an old upgrade-guide path | users | person | reference | TCW | no |
| `docs/release-notes/**` | Release notes | users | person | record | TCW | `scripts/cut_version.py` reads `upcoming/` |
| `docs/changelogs/**` | Changelogs | users and contributors | person | record | TCW | `scripts/cut_version.py` reads `upcoming/` |
| `docs/taxonomy/**` | Taxonomy records | contributors | both | record | TCW | `tcw` reads and writes them |
| `docs/capabilities/**` | Capability records | contributors | both | record | TCW | `tcw` reads and writes them |
| `docs/work/**` | Work records | contributors | both | record | this repository | `tcw` reads and writes them |
| `docs/development/*.md` | Contributor documents | contributors | both | rules, reference and instructions | this repository | no |
| `docs/development/history/**` | History | contributors | person | record | this repository | no |
| `tests/**` | Test documents and test data | contributors | both | reference and test data | this repository | some are read by the test suite |
| `evals/**` | Eval data | contributors | agent | test data | this repository | the eval harness |
| `examples/**` | Example projects | users and contributors | person | instructions, by example | TCW | `tcw` and `tests/test_examples.py` |

`docs/guide/**` (not `docs/guide/*.md`) is deliberate: any later subfolder of
the guides belongs to the same category, and the row also covers any `*.md`
under `docs/guide/examples/`, of which there are none today.

**The configuration reference is the one named exception to "`skills/` is for
agents".** `skills/configure/references/*.md` is the one place each
configuration key is documented (decided in TCW-75, enforced by
`tests/test_configuration_text_home.py:1-14`), and the guides link there for
every key (`docs/guide/configuration.md:9-23`). People and agents both read it,
so it has its own row; the user decided on 2026-12-10 to keep it there
(TCW-197). Because patterns have no way to exclude a folder, the skills are
covered by `skills/*/SKILL.md` plus one row per skill's `references/` folder,
rather than one `skills/*/**` row, so no file matches two rows. A new skill that
adds a `references/` folder needs its own row; the coverage test names the file
until it has one.

`examples/**` is one row for the whole folder, because each example project
follows its own layout (its own `.tcw/`, work documents and READMEs), not
this repository's; this was agreed with the TCW-190 work.

`tests/**` and `evals/**` cover the Markdown files that sit beside the code
they describe or serve as test data for (today `tests/cli/README.md`, two
`tests/cli/scenarios/*.md`, `tests/migrate/data/README.md` and
`evals/assets/blast-radius.md`). `agents/*.md` are the plugin's agent
definitions, loaded by Claude Code.

The hook script folder, `.tcw/hooks/`, is named in the rules document but has
no row, because the map covers Markdown only; it holds
`require_artifact.py` (Design 5a) and, if moved, `commit-item-after-move.sh`
(Design 5).

### 3. The coverage test

A new test file, `tests/test_documentation_layout.py`:

1. **Every Markdown file git knows of, or would add, matches exactly one
   row.** It lists files with
   `git ls-files --cached --others --exclude-standard -- '*.md'`, the listing
   `_doc_files` already uses (`tests/test_documented_cli_surface.py:55-67`),
   so a new file that has not been staged yet is checked too, and ignored
   folders (`node_modules/`, `.venv/`) are not. The listing includes
   `CLAUDE.md`, tracked as a link. A file matching no row fails, naming the
   file. A file matching two rows fails, naming both patterns. Matching is on
   the whole path (Design 2).
2. **Every row matches at least one tracked file**, so a row cannot outlive
   its folder.
3. **The parser is checked against a broken map**: a table missing its heading,
   and a row with no backticked pattern, each fail with a message naming the
   problem.

### 4. Moving the prompt files

| From | To |
| --- | --- |
| `docs/lifecycle/abstraction.md` | `.tcw/prompts/lifecycle/abstraction.md` |
| `docs/lifecycle/harness.md` | `.tcw/prompts/lifecycle/harness.md` |
| `docs/lifecycle/implementation.md` | `.tcw/prompts/lifecycle/implementation.md` |
| `docs/lifecycle/review.md` | `.tcw/prompts/lifecycle/review.md` |
| `docs/lifecycle/templates/spec.md` | `.tcw/prompts/lifecycle/templates/spec.md` |
| `docs/lifecycle/templates/spec-bug.md` | `.tcw/prompts/lifecycle/templates/spec-bug.md` |
| `docs/procedures/create-work.md` | `.tcw/prompts/procedures/create-work.md` |

Moves use `git mv`, so history follows. `docs/lifecycle/` and
`docs/procedures/` are left empty and removed.

### 5. Moving the hook script (confirm with the user first)

`docs/guide/examples/commit-item-after-move.sh` → `.tcw/hooks/commit-item-after-move.sh`.

The user approved this move in this item's conversation (2026-12-10), and it
follows the rule in Design 1: this repository's config runs it as a `post`
command, and users are shown it as an example to copy, which TCW-196 handles
by linking to wherever it lives. The only reason to confirm is that the user
also told the TCW-190 session to leave the script alone "for now". At
implement, **ask the user to confirm before moving it**.

- **If moved:** the `post:` command at `.tcw/tcw-config.yaml:99` (the `&commit-after-move`
  anchor), `AGENTS.md:37`, `tests/test_repo_lifecycle.py:109`,
  `tests/test_docs_describe_3_0.py:115`, `tests/test_git_example.py:3` and
  `:30`, `docs/guide/configuration.md:427` (link target only; TCW-196 rewrites
  that section) and `docs/development/use-cases.md` (from
  `docs/use-cases.md:270` and `:334`, text naming the path) follow.
  `docs/guide/examples/` is left empty and removed.
- **If not moved:** none of those lines change, and the rules document names
  `docs/guide/examples/` as the hook script's place until a later item moves it.

In both cases `tests/test_migration_guide.py:799` is unchanged, because it
checks what the 2.8 to 3.0 guide's step 3 says.

### 5a. Moving `require_artifact.py`

`scripts/require_artifact.py` → `.tcw/hooks/require_artifact.py`, with
`git mv`. Decided by the user (2026-12-10), with no confirmation step: it is a
`pre` check used only by this repository's TCW setup, bound at
`.tcw/tcw-config.yaml:119` (plan) and `:128-129` (implement) as
`python scripts/require_artifact.py <stage>`. Nothing the plugin or library
ships runs it. It runs from the project root (`tcw/work/hooks.py:79`), so the
bindings become `python .tcw/hooks/require_artifact.py <stage>`; the script
reads only `TCW_SLUG` and runs `tcw work path`, so it needs no change of its
own.

Every reference outside `docs/work/**`, `docs/changelogs/**` and
`docs/release-notes/**`, checked with `git grep` on 2026-12-10:

| Reference | What it is | Action |
| --- | --- | --- |
| `.tcw/tcw-config.yaml:119`, `:128`, `:129` | this repository's bindings | change |
| `tests/test_repo_lifecycle.py:108` | asserts this repository's config runs it | change |
| `tests/test_require_artifact.py:1` (docstring) and `:24` (`SCRIPT`) | the script's own test, locating it by path | change |
| `tests/test_migration_guide.py:798` | asserts what the 2.8 to 3.0 guide's step 3 says | keep |
| `docs/migration-guide-2.8-to-3.0.0.md:410` | the guide's description of this repository then | keep (moves to `docs/upgrading/` unedited, Design 8) |
| `docs/tcw-3.0-migration-log.md` (about 20 lines) | history | keep (moves to `docs/development/history/` unedited, Design 7) |
| `tests/fixtures/tcw-config-2.8.yaml:92`, `:98`, `:99` and `tests/migrate/data/repo-tcw-config-3x.yaml:118`, `:127`, `:128` | frozen old configurations | keep (Non-goals) |

No reference exists in `AGENTS.md`, `README.md`, `docs/guide/`, `skills/` or
`docs/lifecycle/`. The script is Python, so no Markdown row changes.

**The other scripts in `scripts/` stay**, because something other than this
repository's TCW setup uses each: `check_versions.sh` and
`session_bootstrap.sh` are run by the plugin for users (`hooks/hooks.json`,
the skills' version check); `remote_session_setup.sh` is contributor
provisioning wired to Claude Code's `SessionStart`; `cut_version.py` is release
tooling a person runs; `build_web.mjs` and `check_web_build.mjs` build the web
app. None is bound in `.tcw/tcw-config.yaml`.

### 6. Moving contributor documents

| From | To |
| --- | --- |
| `docs/releasing.md` | `docs/development/releasing.md` |
| `docs/use-cases.md` | `docs/development/use-cases.md` |

### 7. Moving history

| From | To |
| --- | --- |
| `docs/plan/*.md` (six files) | `docs/development/history/plan/*.md` |
| `docs/tcw-3.0-migration-log.md` | `docs/development/history/tcw-3.0-migration-log.md` |

The phase plans keep their own folder so the links between them
(`docs/plan/phase-2-taxonomy.md:10`, for example) stay valid as written.

### 8. Moving the upgrade guides, with a pointer at every old path

All nine `docs/migration-guide-*.md` move to `docs/upgrading/`, keeping their
file names, and **each of the nine old paths keeps a pointer file**: one
sentence and one link to the guide's new place. The pointer set was widened
from two to nine after the spec review, for two reasons:

- Released release notes and one released changelog link to seven of the old
  paths: `docs/release-notes/v0.13.0.md:19`, `v0.15.0.md:229`,
  `v1.0.0.md:24`, `v1.2.2.md:11`, `v2.0.0.md:8`, `v2.5.0.md:97`,
  `v3.0.0.md:14` and `:21`, `v4.0.0.md:7` and `:19`, and
  `docs/changelogs/v2.0.0.md:11`. With a pointer at every old path, none of
  those released files is edited (Non-goals), and the permanent link check
  (Design 12) still passes over them.
- Links from outside the repository (bookmarks, other projects' documents,
  old GitHub pages) to any of the nine keep working. GitHub does not redirect
  moved files.

Two of the old paths are also named by **released** TCW itself:

- `docs/migration-guide-2.8-to-3.0.0.md`: printed by the CLI since 3.0, through
  `MIGRATION_GUIDE` (`tcw/store/base.py:1289`), used at `tcw/config.py:547`,
  `tcw/migrate/config.py:197`, `tcw/object_folders.py:480`,
  `tcw/store/fs.py:3731` and `tcw/work/config.py:501`.
- `docs/migration-guide-3.X-to-4.0.0.md`: named, with a GitHub address on
  `main`, by the released skills (`skills/setup/references/project.md:84-86`,
  `skills/work/SKILL.md:179-181`, `skills/configure/references/projects.md:218`).

A third was shipped as a relative link: `skills/configure/references/projects.md`
in v2.5.0 to v3.0.2 linked `../../../docs/migration-guide-2.4.X-to-2.5.0.md`
(`git log -S` finds it in `f26047eb` and `14c0f03a`). That link resolves inside
the installed plugin copy of that version, so it never reaches this checkout;
the pointer at that path covers it anyway. `git log -S` over `tcw/` and
`skills/` finds no other guide name ever printed or shipped.

`MIGRATION_GUIDE` becomes `docs/upgrading/migration-guide-2.8-to-3.0.0.md`.
That is a change to TCW's code. Under `AGENTS.md`'s rule about not driving
the lifecycle with the CLI while `tcw/` is being changed, implement works the
lifecycle by hand from that edit on, and says so.

The tests that assert the message's path follow it, and also assert the old
path no longer appears: `tests/config/test_personal_merge.py:119`,
`tests/migrate/test_migrate_config.py:220`,
`tests/test_capabilities_cli_contract.py:132`,
`tests/test_object_folders.py:217`, `tests/test_validate_command.py:156`,
`tests/work/test_cli_config.py:18`, `tests/work/test_fs_backend.py:443`,
`tests/work/test_nested_items.py:94`, `tests/work/test_validate_work.py:84` and
`:103`. The guide constants `GUIDE_REL` (`tests/test_migration_guide.py:24`,
`tests/test_migration_guide_4_0.py:26`) and the `ARCHIVAL` entry
`docs/migration-guide-` (`tests/test_documented_cli_surface.py:46`) follow
the move. The pointer files stay under the old prefix, so `ARCHIVAL` keeps
that entry as well as gaining `docs/upgrading/`. The docstring at
`tests/test_migration_guide_4_0.py:10`, which says the guide's path starts
`docs/migration-guide-`, is corrected to the new prefix.

`tests/test_upcoming_entries.py:107-111` checks that the released v3.0.0 and
v4.0.0 introductions link their guide as `](../<guide>)`. Those released notes
are not edited, and their links resolve through the pointers, so that test
does not change.

### 9. README's "Development" section becomes CONTRIBUTING.md

`README.md:405-488` has seven subsections. Five move to a new
`CONTRIBUTING.md`, in the same order and with the same text:
"Setting up", "Running the tests", "How work is tracked here", "Measuring the
skill layer", "Releasing". Inside them, paths to moved files are updated.

Two stay in README because they are for users: "Reporting problems" and
"License". They become top-level sections of README (`## Reporting problems`,
`## License`).

README gains `## Contributing`, with one paragraph saying that working on TCW
itself is described in `CONTRIBUTING.md`, with a link. README's
"Contents" list (`README.md:14-38`) is updated to match, and
`tests/test_docs_describe_3_0.py:420` (every contents link points at a README
heading) checks it.

README's "Further Reading" (`README.md:490-496`) drops the `docs/plan/` line
and points the abstraction-rules link at its new place. Its `AGENTS.md` line
stays.

### 10. Updating references

Repository-wide, excluding `docs/work/**` and `.claude/worktrees/**`:

1. **`.tcw/tcw-config.yaml`**: the seven `file:` bindings (Design 4), the hook
   command if moved (Design 5), the three `require_artifact.py` commands
   (Design 5a), and the documentation entry `path:
   docs/use-cases.md` (`:73`), which becomes `docs/development/use-cases.md`.
2. **`AGENTS.md`**: the stage table (`:29-32`), the hook sentence (`:37`, if
   moved), the prime-directive link (`:72`) and the use-cases link (`:75`).
   `CLAUDE.md` is a link to it, so nothing else changes.
3. **`README.md`**: the documentation index (`:399`, `:401`) and the lines
   Design 9 keeps.
4. **Links inside moved files**, recomputed for their new folders:
   `harness.md`'s `../../skills/work/SKILL.md` becomes
   `../../../skills/work/SKILL.md`; the spec templates' `../../use-cases.md`
   becomes `../../../../docs/development/use-cases.md` (their `../abstraction.md`
   still resolves), and the link's **visible text**, which today shows the
   path `../../use-cases.md`, is changed to the new path too, because an agent
   reads both and would otherwise be told a place that does not exist; the
   use-cases document's links to `lifecycle/...`,
   `guide/...`, `../CLAUDE.md` and `migration-guide-...`; the phase plans'
   `../lifecycle/...` and `../../AGENTS.md`; the migration log's
   `migration-guide-2.8-to-3.0.0.md`; the migration guides' `guide/...`,
   `../README.md` and `../skills/...`. Other prose in the spec templates that
   names `use-cases.md` without a path stays as written.
5. **Links into moved files from files that stay**: `docs/guide/cli.md:43`,
   `:501`, `configuration.md:55`, `:124`, `jira.md:398`, `:437`,
   `linking-and-validation.md:123`, `multi-repo.md:665`; the capability
   records `get-a-suggestion-for-a-mistyped-command`, `list-connected-projects`,
   `provision-declared-stores`, `rely-on-one-output-contract`,
   `scaffold-the-doc-trees`, `read-a-work-item`,
   `browse-capabilities-by-status`, `manage-blocking-relations`,
   `show-the-effective-configuration` and `browse-the-term-forest`
   (link targets only). Released release notes and changelogs are not edited
   (Design 8).
6. **Text naming a moved path**: the four capability records whose message
   quote changes (Capability changes), `skills/setup/references/project.md:84-86`,
   `skills/work/SKILL.md:179-181`, `skills/configure/references/projects.md:218`,
   the comments at `tcw/store/base.py:3`, `tcw/store/fs.py:7`,
   `tests/recordlayout.py:6` and `tests/test_falsification_rule.py:69`, and the
   docstring at `tests/test_migration_guide_4_0.py:10` (Design 8).
7. **Tests that read moved files by path**: `tests/test_docs_describe_3_0.py`
   (`:66-67`, `:92-94`, `:327`, `:332-336`, `:355`, `:448-450`, `:476`),
   `tests/test_falsification_rule.py:74`, `tests/test_repo_lifecycle.py:24-25`,
   `:50` and `:108`, `tests/test_require_artifact.py:1` and `:24` (Design 5a), `tests/test_documented_cli_surface.py:40` and `:49`
   (`ARCHIVAL`, now `docs/development/history/`).

### 11. Documentation entries

In `.tcw/tcw-config.yaml` under `work.documentation`:

- `README.md`'s description drops "and contributor setup" and says contributor
  material is in `CONTRIBUTING.md`.
- New entry `CONTRIBUTING.md`, trigger `Contributor-Workflow-Change`: update
  when how to set up, test, track work in or release this repository changes.
- New entry `docs/development/documentation.md`, trigger
  `Documentation-Layout-Change`: update when a Markdown file is added where no
  row of the folder map matches, or a folder's purpose changes.
- `docs/use-cases.md` becomes `docs/development/use-cases.md`.

`tests/test_repo_lifecycle.py`'s `DOCUMENTATION` set (`:42-51`) follows.

### 12. The permanent link check

A test in `tests/test_documentation_layout.py` runs the existing checker
`link_problems` (`tests/test_docs_describe_3_0.py:205-232`) over every tracked
Markdown file outside `docs/work/**`. Today that finds exactly two broken
links, both in `docs/plan/phase-6-beyond.md:10` and `:16`, pointing at
`../work/active/...` folders that no longer exist. Implement repoints each one
to that item's current folder if one can be found by its title, and
otherwise lists it in the test as a known exception, with the reason.

The checker only verifies an `#anchor` against the documents in
`owned_paths()`; the moved `.tcw/prompts/lifecycle/` files replace the
`docs/lifecycle/` entries there (`:66-67`) and in
`test_the_scans_read_exactly_the_owned_documents` (`:80-101`).

### 13. How the change lands

Stage prompts read their bound files when they are composed, from whichever
checkout composes them. Items on other branches and in other worktrees keep a
consistent set of old files, and a merge carries the renames to them (branch
`v5` edits `docs/use-cases.md`; git follows the rename). The risk is the shared
main checkout: other sessions run `tcw work stage prompt` there (TCW-191 at
plan, and TCW-196 and TCW-197), and a prompt composed while the move is half
done names a bound file that is missing, which is an error at compose time.
So:

1. Implement works in a git worktree with its own virtual environment, as
   `AGENTS.md`'s "Working in a git worktree" describes, never in the main
   checkout.
2. The configuration change (`.tcw/tcw-config.yaml`'s bindings and `pre`
   commands) and the file moves, `require_artifact.py` included, land in
   **one commit**, so no commit on `main` has one without the
   other.
3. Because implement changes `tcw/` (Design 8), it works the lifecycle by hand
   from that edit on and says so, as `AGENTS.md` requires.

### 14. Release-notes and changelog entries

Two users see a change: the path printed by the messages of Design 8, and the
new address of every upgrade guide (with the old addresses kept as pointers).
So this item adds its own entry files, named by its folder name:

- `docs/release-notes/upcoming/<folder>.md`: the upgrade guides moved to
  `docs/upgrading/`; the old addresses still lead there; the message that
  names the 2.8 to 3.0 guide prints the new path.
- `docs/changelogs/upcoming/<folder>.md`: the same, under `Changed`, plus the
  contributor-facing moves (prompt files into `.tcw/prompts/`,
  `require_artifact.py` into `.tcw/hooks/`, the new
  `CONTRIBUTING.md` and `docs/development/`) under `Internal`.

`tests/test_upcoming_entries.py` checks the entries' shape.

## Abstraction litmus test

No new operation, and no operation changes. TCW's code changes in one place:
the value of `MIGRATION_GUIDE`, a path printed in messages. Moving where this
repository keeps its bound files uses `file:` and `command:` bindings exactly
as they work today, with paths read from the project root
(`skills/configure/references/work.md:237-239`).

## Use cases

None of the setups in `docs/use-cases.md` changes: this item moves this
repository's own files. The one change users see, the guide path in the
messages from Design 8, reads the same in every setup (a single project, a library, a
monorepo, several repositories, a shared Jira project). The checklist at
`docs/use-cases.md:800` was run; none of its questions applies to a change in
which no command reads or writes anything different.

## Acceptance criteria

1. `docs/development/documentation.md` exists, with the decision steps and a
   `## The folder map` table holding the rows in Design 2.
2. `pytest tests/test_documentation_layout.py` passes, and fails: naming the
   file, when an **unstaged** Markdown file is created at `docs/stray.md`;
   naming the file, when an unstaged `docs/migration-guide-4.X-to-5.0.0.md` is
   created; naming the file, when an unstaged
   `skills/new-skill/references/x.md` is created; naming both patterns, when a row `docs/**` is added; and when a
   row matches no file.
3. No tracked file exists under `docs/lifecycle/`, `docs/procedures/` or
   `docs/plan/`; `docs/releasing.md`, `docs/use-cases.md` and
   `docs/tcw-3.0-migration-log.md` and `scripts/require_artifact.py` do not
   exist; each file in Design 4, 5a, 6, 7 and 8 exists at its new path, and `git log --follow` on it shows its
   history from before the move.
4. A pytest in `tests/test_repo_lifecycle.py` loads this repository's
   configuration as that file's `config` fixture does (with
   `TCW_NO_PERSONAL_CONFIG=1`) and calls `stage_prompt`
   (`tcw/work/resolve.py:400`) and `procedure_prompt` (`:415`) directly, with
   no Jira access and without running the `tcw` command. The item passed is
   any value with `tags` and `slug`; `binding_applies` reads only `tags`
   (`tcw/work/advance.py:152-161`). For each stage that binds a file (`spec`,
   `plan`, `implement`, `review`) and for the `create-work` procedure, the
   test holds one named sentence per bound file, written beside that file's
   path, and asserts the composed text contains it. For `spec` it composes
   twice: for an item tagged `bug`, the text holds the `spec-bug.md` sentence
   and not the `spec.md` one; for an untagged item, the reverse. Checked on
   2026-12-10: this call composes offline (`spec` gives 13,872 characters for
   a `bug` item and 14,643 for an untagged one; `create-work` gives 9,133).
5. If the hook script moved (Design 5): `tcw work lifecycle` shows
   `sh .tcw/hooks/commit-item-after-move.sh` as every `post:` command, and
   `tests/test_git_example.py` passes against the new path. If it did not
   move: those lines are unchanged.
6. A pointer file exists at each of the nine old paths named in Design 8,
   each holding one link that resolves to the guide's new place under
   `docs/upgrading/`, and no other Markdown file exists at the top of `docs/`.
   No released `docs/release-notes/v*.md` or `docs/changelogs/v*.md` file
   differs from its state before this item (`git diff` over those files
   prints nothing).
7. The messages from the five places in Design 8 print `docs/upgrading/migration-guide-2.8-to-3.0.0.md`,
   and the tests in Design 8 assert that path and assert that
   `docs/migration-guide-2.8-to-3.0.0.md` no longer appears in the message.
8. `CONTRIBUTING.md` holds the five subsections named in Design 9, in order;
   `README.md` has no `## Development` heading, has `## Contributing` linking
   `CONTRIBUTING.md`, and keeps `## Reporting problems` and `## License`.
9. The link check (Design 12) passes over every tracked Markdown file outside
   `docs/work/**`, with at most the two known exceptions it names.
10. `git grep -nE 'docs/(lifecycle|procedures|plan)/|docs/(releasing|use-cases)\.md|docs/tcw-3\.0-migration-log|scripts/require_artifact'`
    outside `docs/work/`, `docs/changelogs/`, `docs/release-notes/`,
    `docs/development/history/`, `docs/upgrading/` and the two frozen
    configuration files named in Non-goals finds nothing, except these
    listed exceptions, each of which the test or check names with its reason:
    - **Tests that assert old text on purpose**:
      `tests/test_migration_guide.py:222`, `:224` and `:797` (what the 2.8 to
      3.0 guide says), `:798` (the same guide's `scripts/require_artifact.py`),
      and `tests/test_capabilities_cli_contract.py:130`
      (made-up 2.x data, `Planning doc: docs/plan/x.md`).
    - **Example paths for a user's own project, only while TCW-196 has not
      landed**: `docs/capabilities/work/configure-procedures/description.md:9`,
      `docs/guide/configuration.md:282`, and four lines of the
      configuration-key reference for the work section
      (`skills/configure/references/work.md:203`, `:239`, `:257` and `:441`;
      that reference stays where it is, by the user's decision on TCW-197). These name a
      user's files, not this repository's, and TCW-196 rewrites them. If
      TCW-196 has landed first, they are gone and the exception is dropped.
      Line numbers are those of 2026-12-10; the check matches them by
      content.
    - **A stale exception fails the check.** Each exception is matched by
      its text, and the check reports any listed exception that matches no
      line, so an exception whose text was removed (by TCW-196, or by
      TCW-197 cutting a paragraph) is deleted from the list, not carried
      silently.
11. `.tcw/tcw-config.yaml`'s documentation entries match Design 11, and
    `tcw validate` passes.
12. The whole suite passes as CI runs it (bare `pytest`).
13. The configuration change and every file move of Design 4 to 8 are in one
    commit (`git show --stat` of that commit lists both
    `.tcw/tcw-config.yaml` and the renamed files), and the work was done in a
    worktree, not the main checkout (stated in the implement round).
14. `docs/release-notes/upcoming/<folder>.md` and
    `docs/changelogs/upcoming/<folder>.md` exist with the content of Design 14,
    and `tests/test_upcoming_entries.py` passes.
15. `tcw work lifecycle` shows `python .tcw/hooks/require_artifact.py spec` as
    the `plan` stage's `pre` and `python .tcw/hooks/require_artifact.py spec`
    and `... plan` as `implement`'s; `tests/test_require_artifact.py` and
    `tests/test_repo_lifecycle.py::test_every_hook_script_exists` pass against
    the new path; and moving a test item from `spec` to `plan` with no spec
    written is still refused (`tests/test_require_artifact.py`'s
    `test_no_spec_refuses_the_move`). `docs/development/documentation.md`
    states the rule of Design 1 for files TCW reads on this repository's
    behalf.

### Coverage

Rows are the Design parts; a cell names the criterion that checks it, or
`n/a` with the reason.

| Design part | Criterion |
| --- | --- |
| 1 rules document | 1, 15 (the rule for files TCW reads on this repository's behalf) |
| 2 folder map | 1, 2 |
| 2 whole-path matching, exact pointer rows | 2 (the `docs/stray.md` and `migration-guide-4.X` cases) |
| 2 the configuration-reference row and the per-skill rows | 2 (every tracked file matches exactly one row, and the unstaged `skills/new-skill/references/x.md` case) |
| 3 coverage test, rule 1 (one row per file, unstaged files included) | 2 |
| 3 coverage test, rule 2 (no empty row) | 2 |
| 3 coverage test, rule 3 (parser on a broken map) | 2 (the parser tests are part of that file) |
| 4 prompt moves | 3, 4, 10, 13 |
| 5 hook script, moved | 5, 10 |
| 5 hook script, not moved | 5 |
| 5a `require_artifact.py` move, and the rule in Design 1 | 3, 10, 12, 13, 15 |
| 6 contributor documents | 3, 9, 10, 11 |
| 7 history | 3, 9, 10 |
| 8 upgrade guides and the nine pointers | 3, 6, 9 |
| 8 message path | 7 |
| 9 CONTRIBUTING.md | 8, 9 |
| 10.1 to 10.3 configuration, AGENTS, README | 4, 9, 10 |
| 10.4 links inside moved files | 9 |
| 10.5 links into moved files | 9 |
| 10.6 text naming a moved path | 10 |
| 10.7 tests reading moved files | 12 |
| 11 documentation entries | 11 |
| 12 permanent link check | 9 |
| 13 how the change lands | 13 |
| 14 release-notes and changelog entries | 14 |

## Risks

- **A missed binding silently drops prompt text.** A `file:` binding naming a
  missing file is an error when the prompt is composed, not when the
  configuration is validated (the 2.8 to 3.0 guide says `tcw validate` does
  not open bound files). `tests/test_repo_lifecycle.py`'s
  `test_every_bound_file_exists_and_is_not_empty` (`:89`) already catches a
  binding to a missing file in CI; criterion 4 adds that each composed stage
  actually contains each file's text, per tag.
- **Users of released TCW follow old paths.** Covered by a pointer at every
  one of the nine old paths (Design 8), whichever path a release named.
- **Relative links in prompt files are read by agents, not browsers.** A
  composed prompt does not say which folder a link is relative to, so a link
  like `../../../skills/work/SKILL.md` is harder for an agent to follow than it
  was. This is no worse than today's `../../skills/work/SKILL.md`; making
  prompt links root-relative is left for later.
- **Formatting.** `pnpm prettify:check` runs over `.` (`package.json:24`)
  and does include `.tcw/` (the spec review saw it already flag
  `.tcw/tcw-config.yaml`). It is not run in CI and reports about 317 files
  today, so moved files neither add a new failure nor need reformatting.
- **Merge conflicts with TCW-192**, which edits `README.md` and guide sample
  blocks. This item starts after TCW-192 is merged, so it rebases on those
  edits rather than conflicting with them.
- **Overlap with TCW-196.** Both items edit
  `docs/capabilities/work/configure-the-work-lifecycle/description.md` and
  declare it changed, and both touch `docs/guide/configuration.md` (this item
  only the link at `:427`). Whichever lands second rebases. Their handling of
  the hook-script link agrees (this spec's Design 5, TCW-196's Design 6).

## Notes

- Assumption: TCW-191 adds Markdown only under `examples/**` and
  `tests/test_examples.py` adds none (stated by the TCW-190 session,
  2026-12-10). If it adds Markdown elsewhere, the coverage test names it.
- Decided by the user, 2026-12-10: the upgrade guides move to
  `docs/upgrading/`. After the spec review the pointer files were widened from
  the two old paths printed or linked by released TCW to all nine, so that no
  released release note or changelog is edited. The cost the user accepted
  then counted three release notes; with nine pointers, released notes cost
  nothing, and the rest stands: messages at five places in TCW's code,
  fourteen capability records and three skills.
- **For the `v5` branch:** it adds `docs/migration-guide-4.X-to-5.0.0.md` at
  the top of `docs/`. When `v5` merges after this item, that guide belongs in
  `docs/upgrading/`; left where it is, the coverage test fails on it by design
  (criterion 2).
- **For TCW-197:** the user decided on 2026-12-10 that the configuration
  reference stays in `skills/configure/references/`; TCW-197 moves no file into
  `docs/guide/`. This map gives that folder its own row (Design 2).
- Decided by the user, 2026-12-10: anything used only by this repository's
  own TCW setup belongs in `.tcw/`, and anything the plugin's and library's
  users need lives elsewhere (Design 1). Applied as Design 5a; no other script
  in `scripts/` qualifies.
- Deferred, as before: making links in prompt files relative to the
  repository root, and building `ARCHIVAL` from the map.
