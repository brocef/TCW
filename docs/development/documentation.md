# Where documentation goes in this repository

This document is for anyone adding or moving a file in this repository, person
or agent. It says where each kind of Markdown file belongs, and how to decide
for a new one. It also says which document owns each kind of fact, so that a
fact is written once and linked from everywhere else ([Who owns each kind of
fact](#who-owns-each-kind-of-fact)). The [folder map](#the-folder-map) below gives every Markdown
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

| Pattern                                     | Category                                      | Readers                | Person or agent | Purpose                           | Subject         | Read by a program                                     |
| ------------------------------------------- | --------------------------------------------- | ---------------------- | --------------- | --------------------------------- | --------------- | ----------------------------------------------------- |
| `README.md`                                 | Entry point for users                         | users                  | person          | instructions                      | TCW             | no                                                    |
| `CONTRIBUTING.md`                           | Entry point for contributors                  | contributors           | person          | instructions                      | this repository | no                                                    |
| `AGENTS.md`                                 | Agent working rules                           | contributors           | agent           | rules                             | this repository | Codex and Pi load it at session start                 |
| `CLAUDE.md`                                 | Link to the agent working rules               | contributors           | agent           | rules                             | this repository | Claude Code loads it at session start                 |
| `skills/README.md`                          | Plugin skills index                           | contributors           | person          | reference                         | TCW             | no                                                    |
| `skills/*/SKILL.md`                         | Plugin skills                                 | users                  | agent           | instructions                      | TCW             | the plugin loaders of Claude Code, Codex and Pi       |
| `skills/configure/references/*.md`          | Configuration reference                       | users                  | both            | reference                         | TCW             | the plugin harness, through the `configure` skill     |
| `skills/documentation-sync/references/*.md` | Plugin skill references                       | users                  | agent           | instructions                      | TCW             | the plugin harness, through the skill that links them |
| `skills/setup/references/*.md`              | Plugin skill references                       | users                  | agent           | instructions                      | TCW             | the plugin harness, through the skill that links them |
| `skills/work/references/*.md`               | Plugin skill references                       | users                  | agent           | instructions                      | TCW             | the plugin harness, through the skill that links them |
| `skills/work-create/references/*.md`        | Plugin skill references                       | users                  | agent           | instructions                      | TCW             | the plugin harness, through the skill that links them |
| `agents/*.md`                               | Plugin agents                                 | users                  | agent           | instructions                      | TCW             | Claude Code's plugin loader                           |
| `tcw/**`                                    | TCW's built-in prompts and procedures         | users                  | agent           | text given to an agent            | TCW             | `tcw`, as package data                                |
| `.tcw/prompts/**`                           | This repository's stage and procedure prompts | contributors           | both            | rules, given to an agent          | this repository | `tcw`, through `.tcw/tcw-config.yaml`                 |
| `docs/guide/**`                             | User guides                                   | users                  | person          | instructions and reference        | TCW             | no                                                    |
| `docs/upgrading/*.md`                       | Upgrade guides                                | users                  | person          | instructions                      | TCW             | no                                                    |
| `docs/migration-guide-0.10.X-to-0.11.0.md`  | Pointer at an old upgrade-guide path          | users                  | person          | reference                         | TCW             | no                                                    |
| `docs/migration-guide-0.12.X-to-0.13.0.md`  | Pointer at an old upgrade-guide path          | users                  | person          | reference                         | TCW             | no                                                    |
| `docs/migration-guide-0.14.X-to-0.15.0.md`  | Pointer at an old upgrade-guide path          | users                  | person          | reference                         | TCW             | no                                                    |
| `docs/migration-guide-0.15.X-to-0.16.0.md`  | Pointer at an old upgrade-guide path          | users                  | person          | reference                         | TCW             | no                                                    |
| `docs/migration-guide-0.21.X-to-1.0.0.md`   | Pointer at an old upgrade-guide path          | users                  | person          | reference                         | TCW             | no                                                    |
| `docs/migration-guide-1.X-to-2.0.0.md`      | Pointer at an old upgrade-guide path          | users                  | person          | reference                         | TCW             | no                                                    |
| `docs/migration-guide-2.4.X-to-2.5.0.md`    | Pointer at an old upgrade-guide path          | users                  | person          | reference                         | TCW             | no                                                    |
| `docs/migration-guide-2.8-to-3.0.0.md`      | Pointer at an old upgrade-guide path          | users                  | person          | reference                         | TCW             | no                                                    |
| `docs/migration-guide-3.X-to-4.0.0.md`      | Pointer at an old upgrade-guide path          | users                  | person          | reference                         | TCW             | no                                                    |
| `docs/release-notes/**`                     | Release notes                                 | users                  | person          | record                            | TCW             | `scripts/cut_version.py` reads `upcoming/`            |
| `docs/changelogs/**`                        | Changelogs                                    | users and contributors | person          | record                            | TCW             | `scripts/cut_version.py` reads `upcoming/`            |
| `docs/taxonomy/**`                          | Taxonomy records                              | contributors           | both            | record                            | TCW             | `tcw` reads and writes them                           |
| `docs/capabilities/**`                      | Capability records                            | contributors           | both            | record                            | TCW             | `tcw` reads and writes them                           |
| `docs/work/**`                              | Work records                                  | contributors           | both            | record                            | this repository | `tcw` reads and writes them                           |
| `docs/development/*.md`                     | Contributor documents                         | contributors           | both            | rules, reference and instructions | this repository | no                                                    |
| `docs/development/history/**`               | History                                       | contributors           | person          | record                            | this repository | no                                                    |
| `tests/**`                                  | Test documents and test data                  | contributors           | both            | reference and test data           | this repository | some are read by the test suite                       |
| `evals/**`                                  | Eval data                                     | contributors           | agent           | test data                         | this repository | the eval harness                                      |
| `examples/**`                               | Example projects                              | users and contributors | person          | instructions, by example          | TCW             | `tcw` and `tests/test_examples.py`                    |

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

## How guide sections are titled

A title in [`docs/guide/`](../guide/) tells the reader which of two things the
section does:

- **It explains how part of TCW works.** The title is a noun, in Title Case,
  taken from a term in [`docs/taxonomy/`](../taxonomy/) or from a capability:
  "Load Order", not "The load order" or "How projects are ordered". The text
  uses the same name.
- **It tells the reader how to do something.** The title says what they will do,
  in ordinary words and sentence case: "Changing another project's objects".

A section that does both is split, or titled by its main purpose. Where an idea
has no term, ask whether people need a name for it. If they do, register the
term first. If they do not, use a plain noun: a term is never registered only
to give a section a title.

**Group related sections** under a heading that names their subject, so that the
Contents list shows how the subject is put together. A heading with one section
under it is usually a sign that the two should be one.
[`tests/test_guide_contents.py`](../../tests/test_guide_contents.py) fails when
a guide's Contents list and its headings differ.

**One word for what TCW keeps.** A taxonomy entry, a capability and a work item
are each an **object**. Do not call one a "record", which also reads as a verb,
and do not use a different general word for some of the three: where only two are
meant, name them, as in "a term or a capability". One line of a command's JSON
output is a **row**. Names that hold the older word, such as the `record-layout`
key and `tcw project convert-records`, are written as they are.

**TCW is not only for engineers.** Anyone who knows a product should be able to
read its taxonomy and capabilities, so terms, capabilities and the guides are
written for that reader. An everyday title may replace a registered name only
where the name would mean nothing to the section's readers, as in the part of
the [Jira guide](../guide/jira.md#for-people-outside-engineering) for people who
write tickets.

## Who owns each kind of fact

The guides are written for people, the skills for agents, and the
configuration reference in `skills/configure/references/` for both. Many facts
could sit in more than one of them, and a fact written in two places drifts:
TCW-197 found three that already disagreed. So each kind of fact has one
owner, the document that states it in full. Every other document that needs
the fact links to the owner, or at most gives one sentence and a link.

| Rule | Kind of fact                                                                                                                                                                                                                                                                                                                                                     | Owner                                                                                      | Any other place holds                                                                                                                                                                   |
| ---- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| R1   | A command's options, and what each option does                                                                                                                                                                                                                                                                                                                   | the command's `--help`                                                                     | the command's name, and only the options the task at hand requires (for example `--scope up` to include inherited terms, or `--force --reason` to get past a gate that refuses)         |
| R2   | Rules every command shares: its output, exit codes and what they mean, how an object is named                                                                                                                                                                                                                                                                    | [`docs/guide/cli.md`](../guide/cli.md)                                                     | a link                                                                                                                                                                                  |
| R3   | Concepts, and behavior that no configuration key controls                                                                                                                                                                                                                                                                                                        | the guides in [`docs/guide/`](../guide/)                                                   | a link, or one sentence and a link                                                                                                                                                      |
| R3k  | Each configuration key: its shape, its values, its default, who may set it, and its exact error messages                                                                                                                                                                                                                                                         | the configuration reference, `skills/configure/references/*.md`, read by people and agents | a link, or one sentence and a link                                                                                                                                                      |
| R3x  | Exact behavior that a configuration key controls: the kinds of binding a key accepts, how hooks run, what a hook or a `generate:` script receives, the request markers, the hook limits, how a stage's `status` chooses a Jira transition, the order a store's location is found from its keys, what `parents[].inherit` passes down, and the override variables | the configuration reference, next to the key that controls it                              | a link, or one sentence and a link                                                                                                                                                      |
| R4   | What only an agent needs: when to act, what to ask the user, what to decide, in what order, and what to do on each exit code                                                                                                                                                                                                                                     | the skill                                                                                  | nothing: a guide holds no agent procedure                                                                                                                                               |
| R5   | What TCW is for, how to install it, and the list of guides                                                                                                                                                                                                                                                                                                       | [`README.md`](../../README.md)                                                             | a link                                                                                                                                                                                  |
| R6   | Sample `tcw` output shown in the README and the guides                                                                                                                                                                                                                                                                                                           | the example projects under [`examples/`](../../examples/)                                  | a sample only as a block that was run in one of them and is marked `<!-- tcw-example: <folder> -->`, as [`examples/README.md`](../../examples/README.md#samples-in-the-guides) explains |

**R3 or R3x?** Ask whether changing a configuration key changes the behavior.
If it does, the exact rules belong to the configuration reference, next to
that key (R3x). If no key changes it, they belong to the guide (R3). Either
way, the guide keeps why the behavior exists and how it fits with the rest.

**Defaults.** A guide states no default value. It links to the key's heading
in the configuration reference, which states the default (R3k). For example,
the guide's section on how hooks run says "300 seconds by default" and "64 KiB
by default" today; when that section is next edited, both become links to
[`work.hooks.timeout`](../../skills/configure/references/work.md#workhookstimeout)
and
[`work.hooks.output-cap`](../../skills/configure/references/work.md#workhooksoutput-cap).

**One sentence and a link** is for when an agent cannot sensibly take its next
step without the fact, such as "run `tcw validate` after any change" or "exit 7
means a parent is not on this machine". The sentence states nothing that could
go out of date on its own: no default value, no error text, no list of
options, and no list of cases. Where the cases matter, it says that there are
ways past and links to where they are listed.

### Which side owns each part of the configuration reference

Most of the configuration reference is one heading per key, which it owns
(R3k). The sections below are not, so each has been given its owner by the
rules above:

| Reference section                                                                                                                                                                                                                                                                                                                                                                       | Owner                                                                                                                                                                                                                         | The other side keeps                                                                                                                                                                                                                                       |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `work.md`, [The format line and key names](../../skills/configure/references/work.md#the-format-line-and-key-names)                                                                                                                                                                                                                                                                     | the reference (R3k): `tcw-version` is a key                                                                                                                                                                                   | the configuration guide's [Every file says its format: `tcw-version`](../guide/configuration.md#every-file-says-its-format-tcw-version): why the line exists, and a link                                                                                   |
| `work.md`, [What a parent passes down](../../skills/configure/references/work.md#what-a-parent-passes-down)                                                                                                                                                                                                                                                                             | the reference (R3x): `parents[].inherit` controls it                                                                                                                                                                          | the multi-repo guide's [Parents and children](../guide/multi-repo.md#parents-and-children) and the configuration guide's [What a project takes from its parents](../guide/configuration.md#what-a-project-takes-from-its-parents): the concept, and a link |
| `work.md`, [Binding kinds](../../skills/configure/references/work.md#binding-kinds), [Conditions: `when:`](../../skills/configure/references/work.md#conditions-when), [Keeping the layer below: `inherit: true`](../../skills/configure/references/work.md#keeping-the-layer-below-inherit-true)                                                                                       | the reference (R3x): what `work.stages.*.prompt`, `pre` and `post` accept                                                                                                                                                     | the configuration guide's [Stages and their bindings](../guide/configuration.md#stages-and-their-bindings): an example and the concept, and a link                                                                                                         |
| `work.md`, [How hooks run](../../skills/configure/references/work.md#how-hooks-run), [What a `generate:` binding gets](../../skills/configure/references/work.md#what-a-generate-binding-gets), [The request in a prompt](../../skills/configure/references/work.md#the-request-in-a-prompt-tcwrequesttcwrequest), [Hook limits](../../skills/configure/references/work.md#hook-limits) | the reference (R3x)                                                                                                                                                                                                           | the configuration guide's [How hooks run](../guide/configuration.md#how-hooks-run): one paragraph on what hooks are for, and a link                                                                                                                        |
| `work.md`, [Procedures](../../skills/configure/references/work.md#procedures)                                                                                                                                                                                                                                                                                                           | the reference (R3k): `work.procedures.*` is a key                                                                                                                                                                             | the configuration guide: the concept                                                                                                                                                                                                                       |
| `jira.md`, [Stages and statuses](../../skills/configure/references/jira.md#stages-and-statuses), including how a transition is chosen                                                                                                                                                                                                                                                   | the reference (R3x): `work.stages.*.status` controls it                                                                                                                                                                       | the Jira guide's [Stages and statuses](../guide/jira.md#stages-and-statuses): the concept, and a link                                                                                                                                                      |
| `jira.md`, [Checking the configuration against Jira](../../skills/configure/references/jira.md#checking-the-configuration-against-jira)                                                                                                                                                                                                                                                 | the guide (R3), the Jira guide's [Checking the workflow](../guide/jira.md#checking-the-workflow): `tcw validate --remote` is a command's behavior that no key controls                                                        | the reference: "run `tcw validate --remote` after editing" (R4), and a link                                                                                                                                                                                |
| `personal.md`, [The layers, in order](../../skills/configure/references/personal.md#the-layers-in-order), [How the layers merge](../../skills/configure/references/personal.md#how-the-layers-merge)                                                                                                                                                                                    | the guide (R3), the configuration guide's [Layers: the project's file and your own](../guide/configuration.md#layers-the-projects-file-and-your-own): no key changes the order                                                | the reference: one sentence and a link                                                                                                                                                                                                                     |
| `personal.md`, [Turning personal configuration off](../../skills/configure/references/personal.md#turning-personal-configuration-off-tcw_no_personal_config), [Override variables](../../skills/configure/references/personal.md#override-variables)                                                                                                                                    | the reference (R3x): these variables act as keys                                                                                                                                                                              | the guide: a link                                                                                                                                                                                                                                          |
| `personal.md`, [Who may set each key](../../skills/configure/references/personal.md#who-may-set-each-key)                                                                                                                                                                                                                                                                               | the reference (R3k)                                                                                                                                                                                                           | —                                                                                                                                                                                                                                                          |
| `personal.md`, [Seeing the result](../../skills/configure/references/personal.md#seeing-the-result)                                                                                                                                                                                                                                                                                     | the skill (R4): what to run after a change                                                                                                                                                                                    | —                                                                                                                                                                                                                                                          |
| `projects.md`, [Where a related project is: the manifests](../../skills/configure/references/projects.md#where-a-related-project-is-the-manifests)                                                                                                                                                                                                                                      | split: the entry keys and their error text are the reference's (R3k); the order TCW searches in is the guide's, the multi-repo guide's [How TCW looks for a project](../guide/multi-repo.md#how-tcw-looks-for-a-project) (R3) | each links to the other                                                                                                                                                                                                                                    |
| `projects.md`, [Fetching a related project](../../skills/configure/references/projects.md#fetching-a-related-project)                                                                                                                                                                                                                                                                   | the guide (R3), the multi-repo guide's [Where a clone may be placed](../guide/multi-repo.md#where-a-clone-may-be-placed): where a clone may go is the command's rule, and no key controls it                                  | the reference: one sentence and a link                                                                                                                                                                                                                     |
| `projects.md`, [A project moved over from 3.x](../../skills/configure/references/projects.md#a-project-moved-over-from-3x)                                                                                                                                                                                                                                                              | the guide (R3), the multi-repo guide's [Moving from 3.x](../guide/multi-repo.md#moving-from-3x), and the [3.x to 4.0 upgrade guide](../upgrading/migration-guide-3.X-to-4.0.0.md)                                             | one sentence and a link                                                                                                                                                                                                                                    |
| `stores.md`, [A different folder](../../skills/configure/references/stores.md#a-different-folder), [Where a store comes from](../../skills/configure/references/stores.md#where-a-store-comes-from)                                                                                                                                                                                     | the reference (R3x): the order a location is found from `path` and `repository`                                                                                                                                               | the multi-repo guide's [Stores in another repository](../guide/multi-repo.md#stores-in-another-repository): the concept, and a link                                                                                                                        |
| `stores.md`, [What a project inherits is not a store key](../../skills/configure/references/stores.md#what-a-project-inherits-is-not-a-store-key)                                                                                                                                                                                                                                       | the guide (R3)                                                                                                                                                                                                                | one sentence and a link                                                                                                                                                                                                                                    |
| `docs-sync.md`, [Two forms — prefer config in a TCW project](../../skills/configure/references/docs-sync.md#two-forms--prefer-config-in-a-tcw-project), [Setting the entries up with the user](../../skills/configure/references/docs-sync.md#setting-the-entries-up-with-the-user), [Common Mistakes](../../skills/configure/references/docs-sync.md#common-mistakes)                  | the skill (R4): agent procedure                                                                                                                                                                                               | —                                                                                                                                                                                                                                                          |

### Copies that already exist

Some facts are written in two places today. Each one is not a failure; it is
brought into line with these rules the next time its section is edited for
another reason. The documentation entries in
[`.tcw/tcw-config.yaml`](../../.tcw/tcw-config.yaml) send whoever edits a guide,
a skill or the configuration reference to
[Who owns each kind of fact](#who-owns-each-kind-of-fact).

### The checks

Three tests keep these rules from being broken by accident:

- [`tests/test_one_owner_per_fact.py`](../../tests/test_one_owner_per_fact.py)
  fails when a paragraph of a skill repeats most of the wording of a paragraph
  in a guide, the README or another skill. It compares wording only, so it
  catches a copy, not a fact restated in new words, and not a copied table, a
  copied list of short items or a copied sentence of fewer than twenty words;
  those are for review. When a
  copy is deliberate, add an entry to its `ALLOWED` list: a phrase from each
  paragraph and the reason the copy must stay. The "Version check" paragraph
  every skill opens with is allowed by a rule of its own, because each skill
  must stand alone in every agent harness.
- [`tests/test_markdown_tables.py`](../../tests/test_markdown_tables.py) fails
  when a paragraph is placed in the middle of a table, which cuts the rows
  after it off the table.
- The link check in
  [`tests/test_documentation_layout.py`](../../tests/test_documentation_layout.py)
  fails when a link points at a heading that does not exist, in any Markdown
  file, so a link to an owner's heading cannot quietly break.
