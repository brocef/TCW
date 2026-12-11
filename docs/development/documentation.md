# Where documentation goes in this repository

This document is for anyone adding or moving a file in this repository, person
or agent. It says where each kind of Markdown file belongs, and how to decide
for a new one. The [folder map](#the-folder-map) below gives every Markdown
file one place, and [`tests/test_documentation_layout.py`](../../tests/test_documentation_layout.py) fails when a file
matches no row of it, or more than one.

Each file's place answers four questions about it:

- **Readers:** users of TCW, or contributors to this repository; and whether
  the reader is a person, an agent, or both.
- **Purpose:** instructions, reference, rules, a record, or text given to an
  agent.
- **Subject:** TCW, the product; or this repository itself.
- **Read by a program:** whether TCW, the plugin harness or a script reads it.

The answers are recorded once per folder, in the map, rather than in a header
in each file: the prompt files are given to agents exactly as written, TCW
writes its own record files, and a header in every file is something nothing
could check.

## Deciding where a new file goes

Ask these questions in order, and stop at the first "yes":

1. **Does a program read it?** Then that program decides where it goes: the
   plugin harness reads `skills/` and `agents/`; TCW reads its own package
   (`tcw/`), and this repository's prompt files and hook scripts through
   `.tcw/tcw-config.yaml` (`.tcw/prompts/`, `.tcw/hooks/`); TCW reads and
   writes its records (`docs/taxonomy/`, `docs/capabilities/`, `docs/work/`);
   and `scripts/cut_version.py` reads the `upcoming/` folders of
   `docs/release-notes/` and `docs/changelogs/`.
2. **Must every agent session in this repository have it?** Then it goes in
   [`AGENTS.md`](../../AGENTS.md), which is kept short because every session loads it.
   (`CLAUDE.md` is a link to it.)
3. **Is it about how TCW itself is built, released or run as a project?** Then
   it is for contributors, and goes in `docs/development/`.
4. **Is it about how to use TCW?** Then it is for users: the first-time
   essentials in `README.md`; how-to and reference in `docs/guide/`; moving
   from one version to the next in `docs/upgrading/`; what changed in each
   version in the release notes.
5. **Does it describe something that is no longer true?** Then it is history,
   and goes in `docs/development/history/`.

**"Subject: this repository"** means a file that describes how TCW itself is
built, released or run as a project: its release steps, the setups its
changes must be checked against, its own working rules. A file that describes
how to use TCW is about the product, even when this repository is the example.

**The one named exception: the configuration reference.** The documents in
`skills/configure/references/` are read by people as well as agents, so
question 4 would send them to `docs/guide/`. They stay in the `configure`
skill's folder: each configuration key is documented there and only there
(decided in TCW-75, kept by the user's decision of 2026-12-10 on TCW-197), and
the guides link to them. Do not conclude from "`skills/` is for agents" that
they belong in `docs/guide/`.

## Files TCW reads on this repository's behalf

Anything used only by this repository's own TCW setup belongs in `.tcw/`:

- the files its stages and procedures bind as prompt text, in
  [`.tcw/prompts/`](../../.tcw/prompts/)
  (`lifecycle/` for the stages, `lifecycle/templates/` for the spec outlines,
  `procedures/` for the procedures);
- the scripts its stages run as `pre` and `post` commands, in
  [`.tcw/hooks/`](../../.tcw/hooks/)
  (`require_artifact.py` and `commit-item-after-move.sh`).

Anything the users of the plugin and the library need lives elsewhere:
`skills/` and `agents/` for the plugin, `tcw/` for the library, `scripts/` for
what the plugin runs, and `docs/guide/` for what people read. The rule covers
files of every kind, not only Markdown; the map below covers Markdown only, so
`.tcw/hooks/`, which holds no Markdown, has no row.

This repository's `.tcw/prompts/` and `.tcw/hooks/` are also the layout the
[configuration guide](../guide/configuration.md#your-own-files-in-tcw) recommends to users for their
own projects.

## The folder map

A pattern matches a file's **whole path** from the repository root: `README.md`
matches only the top-level README, never `tests/cli/README.md`. `*` matches any
characters except `/`, and `**` matches any characters including `/`. Nothing
else is special. Under **Person or agent**, "both" means people and agents
read it.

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

Why some rows are written as they are:

- **`docs/guide/**`**, not `docs/guide/*.md`: any later subfolder of the guides
  belongs to the same category.
- **The skills** are covered by `skills/*/SKILL.md` plus one row for each
  skill's `references/` folder, rather than one row for all of `skills/`,
  because a pattern cannot leave a folder out, and the configuration reference
  needs its own row (see the exception above). A new skill that adds a
  `references/` folder needs its own row; the test names the file until it has
  one.
- **The pointer files** at the old upgrade-guide paths have one row each.
  A pattern such as `docs/migration-guide-*.md` would also accept a new guide
  written at the top of `docs/`, which is the misplaced file the test exists
  to catch: new upgrade guides go in `docs/upgrading/`.
- **`examples/**`** is one row for the whole folder, because each example
  project follows its own layout (its own `.tcw/`, work documents and
  READMEs), not this repository's.
- **`tests/**` and `evals/**`** cover the Markdown files that sit beside the
  code they describe, or serve as its test data.
- **`agents/*.md`** are the plugin's agent definitions, which Claude Code
  loads.

## Adding a row

When a new file matches no row, first ask the questions above: usually the
file belongs in a folder that already has a row. Add a row only for a new kind
of file, and keep each file matched by exactly one row; the test reports a
row that matches no file, so remove a row when its folder goes away.
