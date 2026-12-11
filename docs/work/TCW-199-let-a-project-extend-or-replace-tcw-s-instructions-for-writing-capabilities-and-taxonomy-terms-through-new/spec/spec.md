# Spec — Let a project extend or replace TCW's instructions for writing capabilities and taxonomy terms

## Capability changes

Declared in `capabilities.yaml` beside this folder. No records are written here.

- **New** `tcw.capabilities/skills/capabilities-create`: a skill that tells an
  agent how to add or change one capability record, reading the project's text.
- **New** `tcw.capabilities/skills/taxonomy-create`: the same for one taxonomy
  term.
- **New** `tcw.capabilities/capabilities/configure-writing-instructions` and
  `tcw.capabilities/taxonomy/configure-writing-instructions`: a project
  replaces or extends TCW's text for writing a record of that axis, under
  `capabilities.procedures.create` / `taxonomy.procedures.create`.
- **New** `tcw.capabilities/capabilities/read-the-writing-instructions` and
  `tcw.capabilities/taxonomy/read-the-writing-instructions`:
  `tcw capabilities procedure create` and `tcw taxonomy procedure create` print
  the text, composed.
- **Changed** `tcw.capabilities/skills/capabilities` and
  `tcw.capabilities/skills/taxonomy`: the writing guidance leaves them for the
  new skills.
- **Changed** `tcw.capabilities/cli/override-the-team-configuration-for-myself`:
  the personal files may also set the two new lists.
- **Changed** `tcw.capabilities/cli/show-the-effective-configuration`: it shows
  the two new lists, each built-in entry with a comment naming its packaged file.
- **Changed** `tcw.capabilities/work/configure-procedures`: a `generate:`
  script also receives `TCW_HOOK_AXIS` (Design 2.6).
- **Taxonomy, new** Features `tcw.taxonomy/capabilities-create-skill` and
  `tcw.taxonomy/taxonomy-create-skill`, shaped like
  `tcw.taxonomy/work-create-skill`: vocabulary `skill` and `capability` for the
  first, `skill`, `vocabulary` and `feature` for the second, as
  `capabilities-skill` and `taxonomy-skill` have.

## Problem

A project cannot give an agent its own rules for writing capability records or
taxonomy terms.

- What TCW says about writing a record is fixed text inside the axis skills:
  the status guidance and the `Contradiction-detection` section of
  `skills/capabilities/SKILL.md:71-125`, and the `## Judgment` and `## Labels`
  sections of `skills/taxonomy/SKILL.md:84-164`. Both skills are marked
  `dynamic_skill: false`, "fixed (Rule 1)", in `skills/README.md:82-83`.
- The only replaceable text TCW has is the work axis's: the closed list
  `PROCEDURE_IDS` (`tcw/store/base.py:1547`), configured under
  `work.procedures.<id>` (`tcw/work/config.py:437-455`), layered as a "chain
  list" (`tcw/config.py:460-465`), which personal files may set
  (`tcw/config.py:50-57`), composed by `procedure_prompt`
  (`tcw/work/resolve.py:415`) and printed by `tcw work procedure`
  (`tcw/work/cli.py:689-711`). `work-create` reads it through an injected
  `` !`tcw work procedure create-work || true` `` line and keeps the rule a
  project may not switch off in `references/find-overlap.md`.
- TCW 4.3.0 has no `capabilities.procedures` key. A `[]` value there is ignored
  without a word, and `[{inherit: true}]` is refused with an error that stops
  every command (checked in a scratch project).

The requester's case: an employer wants house rules for how a capability is
worded, which do not belong in TCW.

## Goals

1. A project can replace, or add to, TCW's text for writing a capability, under
   `capabilities.procedures.create`, and for writing a taxonomy term, under
   `taxonomy.procedures.create`. The binding grammar, layering, `inherit: true`,
   personal-file, environment-variable and error rules are those of
   `work.procedures.<id>`, except where Design 1 says otherwise.
2. `tcw capabilities procedure create` and `tcw taxonomy procedure create`
   print that text, composed as `tcw work procedure` composes a work procedure
   with no item.
3. Two new skills, `capabilities-create` and `taxonomy-create`, read that text
   and cover both adding a record and changing one. Each axis has its own skill
   because each has its own command, store and `when_to_use` triggers.
4. A project that configures nothing gets the guidance it gets today, moved
   according to the disposition tables (Design 3), not reworded beyond what the
   move needs. Guidance that only applies while seeding a new ledger stays in
   the `setup` references.
5. The rules that protect the records, the axes' data model included, stay in
   fixed text a project cannot replace (Design 4).
6. Every place that sends an agent to write a record names the new skill
   (Design 5.3).

## Non-goals

- **Inheritance across parent links.** The requester decided each project binds
  its own text. Stage and procedure bindings never cross a parent link
  (`INHERITED_KEYS`, `tcw/config.py:69`); this change adds no exception. The
  known gap under UC-3 in `docs/development/use-cases.md:274-279` stays, and
  names the two new lists.
- **An item argument**, and therefore `when:` conditions, on the new commands
  (Design 2.2).
- More than one procedure id per axis, or procedures a project declares itself
  (`skills/README.md`, "Why a project cannot add a procedure of its own").
- Moving `work.procedures` or renaming any work procedure.
- Reporting other unknown keys under `capabilities:` and `taxonomy:` (TCW-146).
- Organization-specific guidance; TCW ships only its own default text.
- Changes to the records' fields, statuses or checks; mechanical enforcement of
  a project's guidelines (TCW-198 separately makes `add` refuse `Partial`
  without `Gaps`; this change's wording must not contradict it).
- `tcw serve`: its forms do not show the text.
- Sweeping TCW-197's overlaps in the sections of the axis skills this change
  touches (TCW-197 owns that).
- `|| true` turning a configuration error into empty guidance, which
  `work-create` already does, and an unattended run having no person to show a
  contradiction to. Both are existing problems, noted for separate items.

## Design

### 1. Configuration

Each of `capabilities` and `taxonomy` takes a `procedures` mapping beside
`path` and `repository`. Its only id is `create`, a list of bindings:

```yaml
capabilities:
    procedures:
        create:
            - inherit: true
            - file: .tcw/prompts/procedures/create-capability.md
taxonomy:
    procedures:
        create:
            - file: .tcw/prompts/procedures/create-term.md
```

1.1 **Grammar.** `blob:`, `file:`, `generate:`, `skill:` and `inherit: true`.
`command:` is refused, as in a work procedure (`LEGAL_KINDS["procedure"]`,
`tcw/work/config.py:35`). **`when:` is refused** in these two lists, naming the
reason (the commands take no item, so a condition could never match).

1.2 **Layering.** Each list is a chain list: built-in `[{builtin: true}]`, then
the team file, the user-wide file, the project's personal file, environment
variables. A layer that sets it replaces what is below unless it holds
`inherit: true`. The message refusing `inherit` elsewhere names the new lists
among those that take it.

1.3 **Personal files**, the user-wide one and the project's own, may set
`capabilities.procedures.*` and `taxonomy.procedures.*`, as they may
`work.procedures.*`.

1.4 **Environment variables**: `TCW_CAPABILITIES_PROCEDURES_CREATE__<ID>` and
`TCW_TAXONOMY_PROCEDURES_CREATE__<ID>` set the lists, because the keys are in
the key table (`tcw/config_keys.py`).

1.5 **Not inherited.** Neither list crosses a parent link, whatever its
`inherit` says.

1.6 **Errors behave as a work procedure's do** (checked in TCW 4.3.0):

- A malformed list (an unknown id, which names `create`; a non-list; an empty
  list; a bare string; a blank or duplicated reference; `command:`; `when:`; a
  `file:` outside the project) is a configuration problem. `tcw validate`
  reports it with its key path, and, as for any configuration problem, every
  other command in the project refuses to run until it is fixed
  (`tcw/cli.py:563-567`).
- A `file:` that does not exist is not a configuration problem
  (`tcw/config.py:817-819`): `tcw validate` passes, and the procedure command
  exits 1 naming the file.

1.7 **No store needed.** The lists are read from the project's configuration;
neither command reads the ledger, the taxonomy tree or the work store, so they
work where a store is declared in another repository and not provisioned, and
under the Jira backend without a network.

1.8 **`tcw project config`** shows both lists; a built-in entry carries a
comment naming `tcw/capabilities/procedures/create.md` or
`tcw/taxonomy/procedures/create.md` (`_packaged`, `tcw/config_cli.py:103-109`).
Every project's output therefore gains `capabilities:` and `taxonomy:`
sections, even one that declares neither store; this is accepted, as `work:`
already appears for every project.

### 2. Commands

`tcw capabilities procedure <id> [--no-exec]` and
`tcw taxonomy procedure <id> [--no-exec]`:

2.1 An unknown id is a usage error, exit 2, naming `create`.

2.2 **Whose text.** The project the command runs in: the current folder's, or
the one `-C` names. There is no item argument. **The governing project is the
one whose store receives the record**, so an agent writing another project's
record runs `tcw -C <that project's folder> capabilities procedure create`, the
same `-C` it uses for the write itself (`skills/capabilities/SKILL.md:85-98`).

2.3 Outside any TCW project, TCW's own text prints, every backend passage
removed.

2.4 Inside a project, the list is composed: each binding in order, filtered for
the project's `work.backend`, then the request span substituted with its own
inner text (there is no request).

2.5 `--no-exec` lists what would resolve on stderr and runs nothing.

2.6 A `generate:` script runs under `work.hooks.timeout` and
`work.hooks.output-cap`, receives no item, and sees `TCW_HOOK_ROLE=procedure`,
`TCW_HOOK_ID=create` and a **new** `TCW_HOOK_AXIS` naming the axis
(`capabilities`, `taxonomy`), with the same `axis` in the payload's `hook`
object, so one shared script can tell the two lists apart. Every work stage
and procedure hook gets `TCW_HOOK_AXIS=work`, an addition to an existing
contract.

2.7 When a personal file changed the list, a `note:` line on stderr says so.

2.8 Nothing is written. The text goes to stdout alone; errors to stderr.

### 3. TCW's own text, and what moves

3.1 `tcw/capabilities/procedures/create.md` and
`tcw/taxonomy/procedures/create.md`, shipped as package data. The loader
refuses a missing or empty file and a stray `.md` file in either folder, by
name, as it does for `tcw/work/procedures/`.

3.2 **Disposition of the capabilities skill** (`skills/capabilities/SKILL.md`,
line numbers at `f9a9bb0b`):

| Lines | Text | Goes to |
| --- | --- | --- |
| 13-33 | What the ledger is, where it lives, record layout and names | stays |
| 35-64 | Declaring a change at spec | stays |
| 71 | `add` mechanics, `--parent`, `--flat`; **every `add` names its status** (a refusal the command gives) | stays |
| 71 | "Use the status the capability really has: `Supported`, or `Partial` with `Gaps`" | fixed rule 4.1 |
| 72, 74 | `set`, `rename`, `move` mechanics | stays |
| 73 | `rm` mechanics and refusals | stays |
| 73 | "A behavior folded into another capability is removed, not marked `Omitted`" | fixed rule 4.1 |
| 76-80 | No flipping at completion | stays |
| 82-83 | "`Missing` means a known gap…" | fixed rule 4.1 |
| 85-98 | Changes in another project's ledger | stays, plus one sentence pointing to 2.2 |
| 100-102 | Contradiction detection | fixed rule 4.1 |
| 104-105 | Set `Feature` in addition to a useful `Subject` | packaged text |
| 106-114 | `set` checks references; order matters | the check stays; "register the Feature first" is fixed rule 4.1 |
| 116-118 | Do not invent an unregistered Feature | fixed rule 4.1 |
| 120-125 | Prose `tcw://` links | packaged text |
| 127-211 | Inheritance, overrides, missing parent, wording from another project, setup | stays |

The packaged text adds, as conduct with no fixed equivalent: choose the path
and namespace by product surface; name the capability as something a user can
do; when changing a record, keep its description true to the whole capability,
not only the change.

3.3 **Disposition of the taxonomy skill** (`skills/taxonomy/SKILL.md`):

| Where | Text | Goes to |
| --- | --- | --- |
| 1-82 | What the axis is, names, layout, store location, terms change with the code | stays |
| Judgment | One entry per concept; a near-synonym as `relatesTo` | packaged text |
| Judgment | Choose Vocabulary vs Feature; users interact through features | fixed rule 4.2 |
| Judgment | Features list vocabulary: `--vocab` ref forms and refusals | stays |
| Judgment | Register vocabulary before features | fixed rule 4.2 |
| Judgment | Entries stay inside their own store | stays |
| Judgment | Stop at the registry boundary | fixed rule 4.2 |
| Judgment | Nest specializations (the judgment) | packaged text |
| Judgment | `--parent`, `--flat`, `--slug`, stdin mechanics | stays |
| Judgment | Rename or move with the command, never by hand | stays; fixed rule 4.2 links to it |
| Judgment | Keep descriptions short | packaged text |
| Judgment | Run `tcw validate` after edits | fixed rule 4.2 |
| Judgment | Prose `tcw://` links | packaged text |
| Labels | When to use a label; follow existing keys; not what belongs in the description | packaged text |
| Labels | `--label` on `add` and `set`, inherited labels, filters | stays |
| 165-end | Inheritance, overrides, missing parent, starting a taxonomy, quick reference | stays |

The packaged text adds: skip generic framework nouns unless they carry domain
meaning (from `skills/setup/references/taxonomy.md`, which keeps its copy only
if the overlap test allows; otherwise it points to the command).

3.4 **Seeding stays in setup.** `skills/setup/references/capabilities.md` keeps
its survey steps and its seeding-only wording (the one-line "As a user, I …"
draft body); both setup references add one line telling the agent to read the
procedure command before writing the agreed records, so a project's rules apply
to a seeded ledger too.

### 4. Fixed rules a project's text cannot switch off

Each new skill states them once, before the injected text, as `work-create`
puts step 2 before its injected line. Where the axis skill already states a
rule as command behavior, the new skill links to it rather than restating it.

4.1 **capabilities-create:**

- Before writing, check the standing ledger for a capability the change
  contradicts (`search`, `show`, `--scope up`); a semantic contradiction goes to
  a person, never a silent overwrite.
- What each status means: `Supported`; `Partial` with its gap in `Gaps`;
  `Missing`, a known gap the team acknowledged, not a plan; `Omitted`, a
  deliberate absence, never a behavior folded elsewhere (that one is removed).
- Register the taxonomy Feature before the capability naming it
  (`taxonomy-create`); never write an unregistered Feature.
- Change a capability's identity with `rename` or `move`, never by deleting and
  re-adding it.
- The governing project is the one whose ledger receives the record (2.2).

4.2 **taxonomy-create:**

- Vocabulary is conceptual language; a Feature is how users or applications
  interact with it, and lists the vocabulary it operates on, registered first.
- A Feature names the interaction area only, never behavior, status or user
  stories (those are capabilities).
- Change a term's identity with `rename` or `move` (linking the axis skill's
  rule), never by hand or by delete-and-re-add.
- Run `tcw validate` after the edit.
- The governing project is the one whose tree receives the term (2.2).

4.3 Where a project's text and these rules disagree, the agent follows these
rules and says so to the user.

### 5. Skills and the places that point at them

5.1 `skills/capabilities-create/SKILL.md` and `skills/taxonomy-create/SKILL.md`,
`dynamic_skill: true`, shaped as `skills/work-create/SKILL.md`: the
version-check line; a short opening; the fixed rules (Design 4); the injected
`` !`tcw capabilities procedure create || true` `` (or `taxonomy`); and a
"Document command summary" fallback telling a harness that did not run it to
run the command itself, with `-C` per 2.2. `when_to_use` names adding,
changing, renaming or rewording one record; the axis skills' `when_to_use`
lines say they are for the axis as a whole and name the new skill for writing
one record.

5.2 `skills/capabilities/SKILL.md` and `skills/taxonomy/SKILL.md` stay fixed
(Rule 1) and change as Design 3 says. Each says, where a record is written,
**REQUIRED SUB-SKILL: Use the `capabilities-create` skill** (or
`taxonomy-create`).

5.3 **Every other place that sends an agent to write a record** names the new
skill: `tcw/work/prompts/implement.md` steps 2 and 6;
`tcw/work/procedures/unattended-work.md:39` ("Capability records");
`skills/work/SKILL.md:32`; `skills/taxonomy/SKILL.md:32`;
`skills/configure/references/projects.md:21,79` where they are about writing
records.

5.4 `skills/README.md`: two rows, "composes already", reasons naming the fixed
rules; the `capabilities` and `taxonomy` rows say the writing guidance is read
through the new skills; the paragraph at lines 23-26 names
`tcw capabilities procedure` and `tcw taxonomy procedure` beside
`tcw work procedure`; the `setup` reference rows stay "fixed (Rule 1)", their
reason saying the wording of each record comes from the create procedure.

5.5 Neither new skill has a `references/` folder, so no folder-map row is added
to `docs/development/documentation.md`.

5.6 **Evals.** One eval case per new skill in `evals/evals.json`, routing an
agent asked to add or reword a record to the skill, with a project text whose
effect is observable (for example a required name prefix). Writing the cases is
in scope; running the paid harness is not, and is reported as not run.

### 6. Documentation

- `skills/configure/references/stores.md` owns both keys (beside
  `taxonomy.path` and `capabilities.path`); `personal.md` lists the new personal
  keys; `work.md`'s `work.procedures` section mentions `TCW_HOOK_AXIS`.
- `docs/guide/configuration.md`'s "Your own files in `.tcw/`" names the keys in
  one sentence with a link (the guide-versus-reference ownership rule).
- `docs/guide/ai-harness.md`'s skill tables gain the two skills.
- Plugin descriptions (`.codex-plugin/plugin.json` "fourteen skills", and any
  other list of skills) count sixteen.
- The UC-3 known gap names the new lists; S-9's text says what an older `tcw`
  does with them (see Use cases).
- Changelog and release-notes entries under `upcoming/`.

### 7. Tests and packaging named now

`pyproject.toml` package data for `tcw.capabilities` and `tcw.taxonomy`;
`tests/test_check_versions.py:305` (skill count 14 → 16);
`tests/test_cli_help_standard.py` `SURFACE` (+2 commands);
`tests/test_shipped_text.py` lists the new skill files and scans the new
packaged folders; `tests/test_eval_coverage.py` passes through 5.6;
`tests/test_dynamic_skill_marker.py`, `tests/test_plugin_manifests.py`,
`tests/test_documentation_layout.py`; and TCW-201's checks, now on main:
`tests/test_one_owner_per_fact.py`, `tests/test_markdown_tables.py`,
`tests/test_docs_describe_3_0.py` and the heading-link check.

## Abstraction litmus test

- **Read the writing instructions** (`tcw capabilities procedure`,
  `tcw taxonomy procedure`): composed from configuration and TCW's packaged
  text. Neither is a backend-owned fact; both are repository facts, read the
  same way under the filesystem and Jira backends. A non-filesystem taxonomy or
  capabilities store implements nothing new: the commands do not touch a store.
  Verdict: model-level configuration, no store-interface operation.
- No backend operation is added or changed.

## Use cases

- **UC-1 single project:** binds its own text; the commands print it.
- **UC-2 library read by others / UC-7 public library:** a reader writing its
  own records gets its own text; a record written into the library, which is
  done in the library with `-C`, gets the library's (2.2).
- **UC-3 monorepo:** each member binds its own; a record in a member's ledger
  written from the root gets that member's text through `-C`. Sharing one file
  is by copies or a `generate:` script, which can now tell the axes apart
  (`TCW_HOOK_AXIS`). The known-gap paragraph names these lists.
- **UC-4 workspace and repositories / UC-6 related project not here:** the
  governing project is the ledger's, reached with `-C`; a project not on this
  machine cannot be written to anyway. Nothing reads a parent, so a missing
  parent does not stop the commands (confirmed by criterion 12).
- **UC-5 shared Jira project:** no work store is read; backend passages filter
  by the governing project's backend.
- **S-2 harness:** injection is Claude-only; the skills keep the explicit
  command fallback for Codex and Pi.
- **S-5 personal configuration:** personal files may set both lists; the
  `note:` line says when they did.
- **S-9 upgrades:** TCW 4.3.0 reading a configuration with these lists refuses
  any list holding `inherit: true` (every command stops) and ignores the rest.
  Accepted under the decision that an old `tcw` reading new configuration is not
  a constraint; the use-cases text says so. A new skill run with an old `tcw`
  gets `invalid choice: 'procedure'`, absorbed by `|| true`; the fallback text
  says to update `tcw`.
- Others (UC-8, S-1, S-3, S-4, S-6, S-7, S-8, S-10, S-11): no change, because
  the commands read configuration only and write nothing.

## Acceptance criteria

Each criterion is checked for **both** axes unless it says otherwise.

1. In a fresh project with no configuration, `tcw <axis> procedure create`
   exits 0 and prints exactly the packaged `create.md`, backend passages
   filtered.
2. Outside any project, it prints the packaged text with every backend passage
   removed.
3. With `<axis>.procedures.create: [{blob: X}]` it prints `X` alone; with
   `[{inherit: true}, {blob: X}]`, TCW's text then `X`.
4. A `file:` binding prints the file's text; a `generate:` binding prints the
   script's output, and the script sees `TCW_HOOK_ROLE=procedure`,
   `TCW_HOOK_ID=create`, `TCW_HOOK_AXIS=<axis>` and `"axis": "<axis>"` in the
   payload's `hook` object; a work procedure's script sees `TCW_HOOK_AXIS=work`.
5. `tcw <axis> procedure nope` exits 2 and names `create`.
6. `tcw -C <other project> <axis> procedure create` prints the other project's
   text, not the current folder's.
7. A list set only in `.tcw/tcw-config.local.yaml` is used and stderr carries a
   `note:` line; set only in the user-wide file, likewise; set by
   `TCW_<AXIS>_PROCEDURES_CREATE__<ID>`, it is used.
8. A parent project setting the list under a link with `inherit: all` does not
   change the child's output.
9. `tcw validate` reports each malformed case of Design 1.6's first bullet with
   its key path (`nope` naming `create`; `when:` naming why), and while one is
   present `tcw <axis> list` exits 1; a `file:` naming a missing file passes
   `tcw validate` and makes the procedure command exit 1 naming the file; a
   valid list reports nothing.
10. `--no-exec` prints nothing on stdout and lists the bindings on stderr.
11. Neither command creates, changes or deletes a file (the project tree is
    byte-identical before and after).
12. The command works in a project whose store is declared under `repository:`
    and not provisioned, in one whose `work.backend` is `jira` with no
    credentials, and in one whose declared parent is not on this machine.
13. `tcw project config` shows both lists, each built-in entry with a comment
    naming its packaged file.
14. The built-in loader refuses a missing, empty or stray `.md` in
    `tcw/capabilities/procedures/` and `tcw/taxonomy/procedures/`, by name.
15. The two new skills exist with `dynamic_skill: true`, the injected command,
    the fallback summary (with `-C`) and the fixed rules of Design 4.
16. A test lists, for each "packaged text" and "fixed rule" row of Design 3.2
    and 3.3, a phrase that appears in the packaged text or the new skill and no
    longer in the axis skill; and each axis skill and every file in Design 5.3
    names its new skill.
17. Both setup references name the procedure command.
18. `skills/configure/references/stores.md` and `personal.md` document the keys,
    and `docs/guide/configuration.md` links to them.
19. `evals/evals.json` has a case for each new skill, and the tests in Design 7
    pass under bare `pytest`.
20. The records declared in `capabilities.yaml` exist with status `Supported`,
    and `tcw validate` passes.

### Coverage

Rows are criteria; columns the numbered design rules. A cell is `x` (the
criterion tests it) or blank. Rules no criterion reaches: none.

| #  | 1.1 | 1.2 | 1.3 | 1.4 | 1.5 | 1.6 | 1.7 | 1.8 | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 2.6 | 2.7 | 2.8 | 3.1 | 3.2 | 3.3 | 3.4 | 4 | 5.1 | 5.2 | 5.3 | 5.4 | 5.6 | 6 | 7 |
| -- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | - | --- | --- | --- | --- | --- | - | - |
| 1  |     | x   |     |     |     |     |     |     |     |     |     | x   |     |     |     | x   | x   |     |     |     |   |     |     |     |     |     |   |   |
| 2  |     |     |     |     |     |     |     |     |     |     | x   |     |     |     |     |     |     |     |     |     |   |     |     |     |     |     |   |   |
| 3  | x   | x   |     |     |     |     |     |     |     |     |     | x   |     |     |     |     |     |     |     |     |   |     |     |     |     |     |   |   |
| 4  | x   |     |     |     |     |     |     |     |     |     |     |     |     | x   |     |     |     |     |     |     |   |     |     |     |     |     |   |   |
| 5  |     |     |     |     |     |     |     |     | x   |     |     |     |     |     |     |     |     |     |     |     |   |     |     |     |     |     |   |   |
| 6  |     |     |     |     |     |     |     |     |     | x   |     |     |     |     |     |     |     |     |     |     |   |     |     |     |     |     |   |   |
| 7  |     | x   | x   | x   |     |     |     |     |     |     |     |     |     |     | x   |     |     |     |     |     |   |     |     |     |     |     |   |   |
| 8  |     |     |     |     | x   |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |   |     |     |     |     |     |   |   |
| 9  | x   | x   |     |     |     | x   |     |     |     |     |     |     |     |     |     |     |     |     |     |     |   |     |     |     |     |     |   |   |
| 10 |     |     |     |     |     |     |     |     |     |     |     |     | x   |     |     | x   |     |     |     |     |   |     |     |     |     |     |   |   |
| 11 |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     | x   |     |     |     |     |   |     |     |     |     |     |   |   |
| 12 |     |     |     |     |     |     | x   |     |     |     |     |     |     |     |     |     |     |     |     |     |   |     |     |     |     |     |   |   |
| 13 |     |     |     |     |     |     |     | x   |     |     |     |     |     |     |     |     |     |     |     |     |   |     |     |     |     |     |   |   |
| 14 |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     | x   |     |     |     |   |     |     |     |     |     |   |   |
| 15 |     |     |     |     |     |     |     |     |     | x   |     |     |     |     |     |     |     |     |     |     | x | x   |     |     |     |     |   |   |
| 16 |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     | x   | x   |     | x |     | x   | x   |     |     |   |   |
| 17 |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     | x   |   |     |     |     |     |     |   |   |
| 18 |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |   |     |     |     |     |     | x |   |
| 19 |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |   |     |     |     | x   | x   |   | x |
| 20 |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |     |   |     |     |     |     |     |   |   |

5.5 (no folder-map row) is checked by `tests/test_documentation_layout.py`
under criterion 19. Criterion 20 checks the records, which no design rule
numbers. Test names are filled in by the plan.

## Risks

- **Guidance reaches fewer agents.** An agent that loads only the axis skill no
  longer sees how to word a record. Mitigated by the REQUIRED SUB-SKILL lines
  and Design 5.3; the eval cases (5.6) are the only way to measure it, and they
  are written but not run here.
- **A typo in a project's house rules stops every command** (Design 1.6), as a
  typo in a work procedure does today. Accepted for consistency; `tcw validate`
  names the key.
- **An override that contradicts a fixed rule.** Design 4.3 says which wins;
  nothing enforces it mechanically.
- **Duplicate wording.** A fixed rule restating the axis skill would trip
  TCW-201's test; Design 4 links rather than restates, and criterion 16 checks
  the move.
- **`TCW_HOOK_AXIS` changes an existing contract**, additively.
- **Shared composition code.** `procedure_prompt`, `_personal_note` and
  `_print_resolution` live with the work axis; moving them somewhere shared must
  not change any work procedure's output (the existing procedure tests cover
  it).
- **Built-in values now hold `capabilities` and `taxonomy` mappings.** The
  readers checked at review (`tcw/store/fs.py:1102-1118`, `:454-456`, `:620`,
  `:4119`, `:4260`, `tcw/validate.py:195-201`, `tcw/migrate/config.py:1290`,
  `tcw/project_cli.py`, the variable decoder) test `path`/`repository` or read
  the raw file; the early return for an unreadable file in `load_config`
  (`tcw/config.py:908-910`) must parse the new lists too.

## Notes

Review round 1 (adversarial spec reviewer, 2026-12-11): all three blocking and
seven significant findings accepted; the reviewer's "smaller version" adopted
(no item argument, seeding guidance left in setup). Its "separate change" items
are listed under Non-goals.
