# Configuration

A project's configuration is the file `.tcw/tcw-config.yaml`: its ID, its
parent links, where its stores live, its tags, how its stages behave, and its
documentation entries. It is a file in your own repository, trusted exactly as
much as any other file there: the commands it names run with your
permissions. This is not a sandbox.

This guide explains how the parts fit together, with short examples. Every key
is described once, with its exact rules, in the `configure` skill's reference
documents, which this guide links to:

- [`work.md`](../../skills/configure/references/work.md): stages, bindings,
  hooks, procedures and tags;
- [`jira.md`](../../skills/configure/references/jira.md): the Jira backend;
- [`stores.md`](../../skills/configure/references/stores.md): where stores live;
- [`projects.md`](../../skills/configure/references/projects.md): the
  project's ID, its parent links and its children;
- [`docs-sync.md`](../../skills/configure/references/docs-sync.md):
  documentation entries;
- [`personal.md`](../../skills/configure/references/personal.md): personal
  configuration, environment overrides, and one table of every key with who
  may set it.

See also [The Work component](work.md) and [Related projects](multi-repo.md).
After any change, run `tcw validate`; `tcw project config --origin` prints the
configuration commands actually use, and where each value came from.

## Contents

- [The `.tcw/` folder](#the-tcw-folder)
    - [Your own files in `.tcw/`](#your-own-files-in-tcw)
- [Every file says its format: `tcw-version`](#every-file-says-its-format-tcw-version)
- [Layers: the project's file and your own](#layers-the-projects-file-and-your-own)
- [What a project takes from its parents](#what-a-project-takes-from-its-parents)
- [When a parent is not on this machine](#when-a-parent-is-not-on-this-machine)
- [Whose problem a mistake is](#whose-problem-a-mistake-is)
- [Stages and their bindings](#stages-and-their-bindings)
- [Skills that read your project's instructions](#skills-that-read-your-projects-instructions)
- [How hooks run](#how-hooks-run)
- [Declaring which documents track which changes](#declaring-which-documents-track-which-changes)
- [Example: keeping git in step with each stage change (something your project adds)](#example-keeping-git-in-step-with-each-stage-change-something-your-project-adds)
    - [The commit hook](#the-commit-hook)
    - [The configuration](#the-configuration)
    - [Pushing, if you want it](#pushing-if-you-want-it)
    - [What the example does not do](#what-the-example-does-not-do)
    - [Keeping it to yourself](#keeping-it-to-yourself)

## The `.tcw/` folder

A **project** is a folder holding `.tcw/tcw-config.yaml`; that folder is the
project's root. The place is fixed: no setting moves
`.tcw/`, and every path the configuration holds is read from the project's
root, not from `.tcw/`. `tcw project new` creates the folder. It can hold:

- `.tcw/tcw-config.yaml`, the project's shared file, committed with the
  project, which everyone working on it reads;
- `.tcw/tcw-config.local.yaml`, your **personal file** for this project,
  holding settings that are yours alone (see [Layers](#layers-the-projects-file-and-your-own));
- `.tcw/tcw-manifest.yaml` and `.tcw/tcw-manifest.local.yaml`, which say
  where other projects are on this machine, shared and personal. They are
  described in [Related projects](multi-repo.md);
- `.tcw/.gitignore`, which `tcw project new` writes so that the two personal
  files, `/tcw-config.local.yaml` and `/tcw-manifest.local.yaml`, are never
  committed.
- your project's own prompt files and hook scripts, if you keep them here
  as [recommended below](#your-own-files-in-tcw).

A 3.x project keeps its configuration in a `tcw-config.yaml` at its root,
naming the project's `id`, and has no `.tcw/tcw-config.yaml` (a `.tcw/`
folder may already hold the progress record of a `tcw migrate` run that
stopped). TCW 4.0 refuses to work
in such a project, naming `tcw migrate`, which converts the project in place:

```text
tcw work list: <folder> is a TCW 3.x project (tcw-config.yaml at its root, no .tcw/tcw-config.yaml); run 'tcw migrate' in it to move it to TCW 4
```

A root `tcw-config.yaml` that names no `id` belongs to some other tool, not
to TCW: TCW's commands do not take it for a 3.x project, and only
`tcw migrate`, run in that folder on purpose, reads it (and refuses, saying it
has no `id`).

The [migration guide](../upgrading/migration-guide-3.X-to-4.0.0.md) explains what
`tcw migrate` changes and how to run it.

### Your own files in `.tcw/`

Your configuration can name files of your own: text that a `file:` binding
adds to a stage's instructions or to a procedure, and scripts that TCW runs
(see [Stages and their bindings](#stages-and-their-bindings)). TCW recommends
keeping them in two folders inside `.tcw/`:

- **`.tcw/prompts/`** for the text files you bind with `file:`: extra stage
  instructions, procedure text, and outlines (templates) for documents.
- **`.tcw/hooks/`** for the scripts TCW runs for you: the commands in a
  stage's `pre` and `post` lists, and `generate:` scripts. TCW already treats
  a `generate:` script as a hook: it receives the `TCW_HOOK_*` variables and
  the `work.hooks` limits apply to it (see [How hooks run](#how-hooks-run)).

A layout for `.tcw/prompts/` that works well, as a suggestion and not a rule,
is `.tcw/prompts/lifecycle/` for text bound to stages (with
`.tcw/prompts/lifecycle/templates/` for outlines) and
`.tcw/prompts/procedures/` for procedure text. TCW's example project
[`examples/unary/bookshelf`](../../examples/unary/README.md) uses it:

```yaml
work:
    stages:
        spec:
            prompt:
                - inherit: true
                - file: .tcw/prompts/lifecycle/spec.md
        plan:
            prompt:
                - inherit: true
                - generate: sh .tcw/hooks/plan-context.sh
    procedures:
        create-work:
            - inherit: true
            - file: .tcw/prompts/procedures/create-work.md
```

**Why there.** These files change how TCW, and the agents working in your
project, behave. Keeping them in `.tcw/` shows a reader that, and keeps them
apart from documentation that only people read. A project's `.tcw/` folder is
for the people developing that project and the projects related to it (its
parents, siblings and children), not for people who install TCW and use it as
a tool, so it is the natural home for the files that shape how that project
is developed. Four facts make the layout work:

- **They are committed by default.** The `.tcw/.gitignore` that TCW writes
  ignores only your personal files and, in a project converted by
  `tcw migrate`, its migration progress file; each rule names one file, so
  nothing else in `.tcw/` is ignored.
- **The paths are short.** A `file:` in `.tcw/tcw-config.yaml` is read from
  the project's root, not from `.tcw/`, so it is written
  `file: .tcw/prompts/…`, and a `file:` must stay inside the project, which
  `.tcw/` is.
- **Scripts run from the project's root**, so
  `command: sh .tcw/hooks/notify-team.sh` works as written.
- **Nothing in TCW objects to extra files there.** `tcw validate` checks your
  configuration and the stores, and does not look at files you add to
  `.tcw/`; TCW never lists what `.tcw/` holds.

**It is a recommendation, not a rule.** Where to keep these files is the
choice of the people who maintain the project; TCW encourages `.tcw/` and
never requires it. A `file:` may name any file inside the project's folder,
and a command may run anything, inside the project or outside it. A project
that keeps its prompt files somewhere else, such as under `docs/`, keeps
working unchanged, and nothing warns about it. `tcw project new` does not
create the two folders, because git does not record an empty folder; make
them when you add the first file. TCW itself never creates, reads or lists
anything under `.tcw/prompts/` or `.tcw/hooks/`: it reads only the files your
configuration names, so the two folders are yours.

**Projects in a family.** Stage and procedure bindings are each project's
own; they never cross a parent link (see
[What a project takes from its parents](#what-a-project-takes-from-its-parents)).
So each project keeps its own `.tcw/prompts/` and `.tcw/hooks/`, including
each project of a monorepo (one repository holding several projects). A
child's `file:` cannot name a file in its parent's folder, because a `file:`
must stay inside its own project; a symlink inside the child that points at
the parent's file is refused too, because TCW follows the link before it
checks where the file is. Text that several projects share is either copied
into each, or printed by a `generate:` script that reads the shared file:
scripts are not confined to the project, so one can read it by a relative
path such as `../../.tcw/prompts/shared.md`.

**Personal files** do not belong in these two folders, which hold the team's
committed files; [Keeping it to yourself](#keeping-it-to-yourself) says where
they go instead.

## Every file says its format: `tcw-version`

Every `tcw-*.yaml` file TCW writes starts with a `tcw-version` line: the
shared and personal files, the manifests, and the file each object keeps in
its folder, such as a work item's `tcw-work-item.yaml`. It names the version
of TCW that created the file or last converted it, so a reader knows which
format the file follows:

```yaml
tcw-version: 4.0.0
id: app
```

A file with no `tcw-version` is read as a TCW 3.x file. A command that reads
such a file stops and says what to do, as does one that reads a file written
by a newer TCW:

```text
.tcw/tcw-config.local.yaml: has no tcw-version: add 'tcw-version: 4.0.0' as its first line, or, for a TCW 3.x file, run 'tcw migrate' in this project
.tcw/tcw-config.yaml: was written by TCW 4.9 (tcw-version 4.9.0), newer than this TCW (4.0.0); upgrade TCW
```

Converting a file to a newer format is called **migration**; `tcw migrate`
migrates a whole project, its files and its Jira tickets. Only the major and
minor numbers of `tcw-version` matter: a patch release never changes a
format. Your user-wide file (below) is not a `tcw-*.yaml` file and must not
hold a `tcw-version` line: every TCW on the machine reads that one file, and a
3.x TCW refuses the line too. One there stops every command run in a project
with exit 1 and says to remove it.

Every key follows one naming rule: lowercase letters and digits joined by
single hyphens, and a key that breaks it is refused, naming the file and the
key. So a binding's condition is written `not-tags`. A 3.x file writes it
`not_tags`, which 4.0 refuses with `write 'not-tags'` and `tcw migrate`
renames.

## Layers: the project's file and your own

A command reads its project's configuration in **layers**, each a source of
settings that overrides the one before it:

1. TCW's own defaults (shown as `built-in`);
2. the project's shared file, `.tcw/tcw-config.yaml`;
3. your **user-wide file**, which applies to every project you work in:
   `$XDG_CONFIG_HOME/tcw/config.yaml` when that variable holds an absolute
   path, and otherwise `~/.config/tcw/config.yaml`;
4. your personal file for this project, `.tcw/tcw-config.local.yaml`;
5. environment variables that override one key of one project (below).

Your files and the variables may set only a few keys: your name, the names of
the variables holding your Jira credentials, a stage's `prompt` and `post`
lists, and procedures; the project's personal file may also add to its
`children`. That set is the **allowed list**, and a personal value for any
other key is refused with an error naming the file or variable. A personal `post` list for
a stage **replaces** the project's `post` hooks for that stage unless it holds
`inherit: true`, so you can drop a hook for yourself; `pre` hooks are shared,
so the project's checks always run. The merge rules and the full table of the
allowed list are in
[`personal.md`](../../skills/configure/references/personal.md).

**Environment overrides.** A variable named `TCW_<KEY>__<PROJECT>` sets one
key of the allowed list for one project, such as `TCW_USER_NAME__APP` for
`user.name` in project `app`, and `TCW_NO_PERSONAL_CONFIG=1` turns off both
personal files and every such variable; the name rule, how values are read,
and the examples are in
[`personal.md`](../../skills/configure/references/personal.md), and what a
3.x project's credential variable names need is in the
[migration guide](../upgrading/migration-guide-3.X-to-4.0.0.md).

## What a project takes from its parents

A **parent link** is an entry in a project's `parents:` list naming another
project it takes things from; the project is that parent's **child**. Each
link's `inherit` says what it passes: `taxonomy`, `capabilities`, `config`,
any list of them, `all` (the default) or `none`. Parent links, children and
how TCW finds a parent on this machine are described in
[Related projects](multi-repo.md).

A link that passes `config` passes exactly these **inherited keys**:

- `work.tags`, the tags the project may apply;
- `work.jira`, with every key under it, which a project takes only when its
  own `work.backend` is `jira`. A project that keeps its items in files may
  hold it for the projects that inherit from it, and does not use it itself.

Everything else is each project's own. In particular **`work.backend` is
never inherited**: a project that keeps its items in Jira says
`work.backend: jira` in its own file, and takes the rest of `work.jira` from
its parent. Stages, hooks, procedures, documentation entries and store
locations never cross a parent link either.

The parents come first: TCW reads each parent's layers, farthest first, then
the project's own five layers in the order above, so a value the project sets
itself wins. From a parent it takes only the inherited keys: from its shared
file, from its personal file (the Jira credential names), and from your
user-wide file and the variables naming that parent. A child of this project
in turn receives the inherited keys as this project's layers left them.
Mappings merge key by key, so a child can take `work.jira.site` from its
parent and set its own `work.jira.project`; a list or a single value set by a
later project replaces the earlier one whole. `tcw project config --origin`
shows which project each value came from:

```text
work:
  backend: jira  # app, project .tcw/tcw-config.yaml
  tags:
    - security  # lib, project <parent folder>/lib/.tcw/tcw-config.yaml
  jira:
    site: "https://example.atlassian.net"  # lib, project <parent folder>/lib/.tcw/tcw-config.yaml
    project: APP  # app, project .tcw/tcw-config.yaml
```

Each comment has one shape: the project that declared the value, then the
layer (`project`, `user` or `local`) and its file, as in
`# app, local .tcw/tcw-config.local.yaml`; or the project and the variable,
as in `# app, environment TCW_USER_NAME__APP`; or `# built-in`, followed by
TCW's own file for a built-in text. A file inside the project is named from
its root, and one outside it by its whole path. After the values, a
`# skipped:` or `# refused:` line names each personal value that was not
used, and why. With `--origin` the command prints even when one of the
project's own files has a problem, so you can find the line to fix, and still
exits 1. A setting a parent cannot give, because it is missing or broken
(below), stops it with nothing printed.

Two forms change what is inherited:

- **`inherit: true` in `work.tags`** stands for the tags the parents passed,
  at that position, so a child adds to them instead of replacing them.
  `tcw work tags add` in a child that has no `work.tags` of its own writes
  that entry first:

    ```yaml
    # .tcw/tcw-config.yaml in a child of lib
    work:
        tags:
            - inherit: true
            - mobile
    ```

- **`null` removes an inherited value.** In a project's shared file,
  `work.tags: null`, or `null` at any key under `work.jira`, means the key has
  no value from any parent; where TCW has a default for that key, the default
  applies. `null` in a personal file is refused.

## When a parent is not on this machine

A parent that passes `config` may not be on this machine, for example in a
fresh clone of a child. A command stops only when it reads a setting that
missing parent could have given and that no later project decides; it exits
with code 7, before it writes anything or contacts Jira, and names the key and
the parent. Here `recipes-mobile`, the child in
[the simple-inheritance example](../../examples/simple-inheritance/README.md),
lists its tags after its parent `recipes` is moved away in a copy of the
example ([how the samples were run](../../examples/README.md#samples-in-the-guides));
`<clone>` stands for the folder TCW was cloned into:

<!-- tcw-example: simple-inheritance/recipes-mobile -->

```console
$ mkdir ../elsewhere
$ mv ../recipes ../elsewhere/
$ tcw work tags list
tcw work tags list: 'recipes-mobile' inherits its configuration (work.tags) from project 'recipes', which is not on this machine: no manifest lists it, and no folder next to <clone>/examples/simple-inheritance/recipes-mobile or enclosing it declares it; add it to .tcw/tcw-manifest.yaml or .tcw/tcw-manifest.local.yaml
```

There are two remedies:

- **fetch the parent**: add it to a manifest, as the message says, when it is
  already on this machine somewhere TCW does not look, or run
  `tcw project provision recipes` when a manifest entry gives the repository
  it comes from;
- **leave `config` out of that link's `inherit`**, such as
  `inherit: [taxonomy, capabilities]`, when the project should not take its
  configuration from that parent; it then sets its own `work.tags` and
  `work.jira`.

A project that sets `work.tags` itself, without `inherit: true`, has decided
its tags whatever its parents' state. What still works with a parent missing
depends on where the project keeps its items:

- **A filesystem project** lists, reads, creates, changes and moves its own
  items as usual. Only a command that applies, checks or lists tags stops:
  `tcw work tags list`, `tcw work tags add` and `tcw work tags rm`,
  `tcw work list --tag`, and `tcw work new` or `tcw work edit` given `--tag`.
- **A Jira-mode project whose link to the missing parent passes `config`**
  cannot open its work store at all, even when it sets some `work.jira` keys
  itself, since the parent could set any of the others. `tcw work list`,
  `tcw work show`, `tcw work advance`, `tcw work stage prompt` given an item
  and `tcw project config` all exit 7.

In either kind of project, five commands never stop on a missing parent,
because they read nothing it could give: `tcw work path`, `tcw work lifecycle`,
`tcw work docs`, and `tcw work stage prompt` and `tcw work procedure` given no
item. `tcw validate` never stops on it either: it reports the parent as
unresolved and exits 0.

## Whose problem a mistake is

A mistake is reported to whoever can fix it:

- **In your user-wide file**, it is your own: it is reported once, as an
  error, in every project you run a command in, and the command stops
  (exit 1).
- **In a parent's shared file**, it is that parent's. In a child, only a
  command that reads the broken inherited value stops, with exit 1 and the
  parent's file and key named; other commands run as usual. `tcw validate` in
  a child reports the broken inherited value as a warning at the parent's
  file, and fails only in the parent, where it is an error:

    ```text
    warning: <parent folder>/lib/.tcw/tcw-config.yaml: work.tags[1]: 12 is not a tag
    ```

- **In a child's file that cannot be read**, it is an error in the project
  that lists that child under `children:`.

## Stages and their bindings

Every work item moves through the same table of stages (`tcw work lifecycle`
prints it). Under `work.stages.<stage>`, a project can turn optional stages
off and attach three lists to a stage:

- `prompt`: the text `tcw work stage prompt <stage>` prints, the instructions
  an agent reads before working the stage;
- `pre`: checks that must pass before an item moves into the stage;
- `post`: what runs after an item has moved into the stage.

Each entry of those lists is a **binding**, a mapping naming one kind:

```yaml
work:
    stages:
        spec:
            prompt:
                - inherit: true
                - blob: "In this repository, specs name the options they rejected."
                - file: .tcw/prompts/lifecycle/spec-for-bugs.md
                  when: { tags: [bug] }
                - generate: sh .tcw/hooks/spec-notes.sh
        implement:
            pre:
                - command: test -f docs/plan-approved
        completed:
            post:
                - command: sh .tcw/hooks/notify-team.sh
                - skill: release-notes
```

- `blob:` is text written in place; `file:` reads a file, relative to the
  project's root when the declaring file is in `.tcw/`, and otherwise to the
  folder of the file that declares it; `generate:` runs a script whose output
  is the text; `skill:` names an agent skill; `command:` runs a shell command,
  in a `pre` or `post` list only. Which kinds each list accepts is a table in
  [`work.md`](../../skills/configure/references/work.md#binding-kinds).
- `when:` limits a binding to items carrying any of its `tags` and none of its
  `not-tags`.
- `inherit: true` keeps the list from the layer below at that position. In
  `.tcw/tcw-config.yaml` that is TCW's own text for the stage, so a `prompt`
  list without it **replaces** TCW's instructions instead of adding to them.
  These lists are each project's own: a parent's stages never reach its
  children.

A `skill:` in a `post` list is reported for the agent to run, never run by
TCW. A `skill:` in a `pre` list is refused: a check that is only reported would
always pass.

## Skills that read your project's instructions

Some of TCW's skills hold only part of their instructions. The rest is text
`tcw` composes from your configuration when the skill starts, so you can change
what the skill does without editing the skill. Claude Code puts that text into
the skill as it loads, which it calls **dynamic context injection**; in Codex
and Pi the agent runs the command the skill names and reads the same text.

These are the skills that read it, and TCW's own text for each, which is what
they read until you configure something:

| Skill                                                                    | What your text changes                                              | Key to set                           | TCW's default text                                                      |
| ------------------------------------------------------------------------ | ------------------------------------------------------------------- | ------------------------------------ | ----------------------------------------------------------------------- |
| [`stage-prompt`](../../skills/stage-prompt/SKILL.md)                     | how an agent works one stage                                        | `work.stages.<stage>.prompt`         | one per stage, listed below                                             |
| [`stage-subagent`](../../skills/stage-subagent/SKILL.md)                 | the same text, when a subagent works the stage                      | `work.stages.<stage>.prompt`         | one per stage, listed below                                             |
| [`work-create`](../../skills/work-create/SKILL.md)                       | how an idea becomes a work item                                     | `work.procedures.create-work`        | [`create-work`](../../tcw/work/procedures/create-work.md)               |
| [`commands-pause-work`](../../skills/commands-pause-work/SKILL.md)       | how work is stopped, and what is saved for resuming it              | `work.procedures.pause-work`         | [`pause-work`](../../tcw/work/procedures/pause-work.md)                 |
| [`documentation-sync`](../../skills/documentation-sync/SKILL.md)         | how the documents a change must update are decided                  | `work.procedures.documentation-sync` | [`documentation-sync`](../../tcw/work/procedures/documentation-sync.md) |
| [`extras-autonomous-work`](../../skills/extras-autonomous-work/SKILL.md) | who advises the agent, and what it does where a person would decide | `work.procedures.unattended-work`    | [`unattended-work`](../../tcw/work/procedures/unattended-work.md)       |
| [`extras-triage-issues`](../../skills/extras-triage-issues/SKILL.md)     | how GitHub issues are sorted and answered                           | `work.procedures.triage-issues`      | [`triage-issues`](../../tcw/work/procedures/triage-issues.md)           |
| [`capabilities-create`](../../skills/capabilities-create/SKILL.md)       | how a capability record is worded                                   | `capabilities.procedures.create`     | [`create`](../../tcw/capabilities/procedures/create.md)                 |
| [`taxonomy-create`](../../skills/taxonomy-create/SKILL.md)               | how a taxonomy term is worded                                       | `taxonomy.procedures.create`         | [`create`](../../tcw/taxonomy/procedures/create.md)                     |

The default text of each stage: [`inbox`](../../tcw/work/prompts/inbox.md),
[`request`](../../tcw/work/prompts/request.md),
[`spec`](../../tcw/work/prompts/spec.md),
[`plan`](../../tcw/work/prompts/plan.md),
[`implement`](../../tcw/work/prompts/implement.md),
[`review`](../../tcw/work/prompts/review.md),
[`qa`](../../tcw/work/prompts/qa.md)
and [`postmortem`](../../tcw/work/prompts/postmortem.md).

Some of these files hold paragraphs for both places work can be kept, the
filesystem and Jira. An agent gets only the ones for your project's backend.

`work.stages.<stage>.prompt` is described under
[Stages and their bindings](#stages-and-their-bindings). The other keys name
**procedures**: TCW's instructions that are not stages. Each takes a list of the
same text bindings, composed the same way, so `inherit: true` adds your text to
TCW's and a list without it replaces TCW's. The two `create` procedures do not
accept `when:`, because their commands take no work item:

```yaml
work:
    procedures:
        create-work:
            - inherit: true
            - blob: Give every new item a priority.
capabilities:
    procedures:
        create:
            - inherit: true
            - file: .tcw/prompts/procedures/create-capability.md
```

To see the text a skill will read, run the command it runs:
`tcw work stage prompt <stage> [<item>]`, `tcw work procedure <id>`,
`tcw capabilities procedure create` or `tcw taxonomy procedure create`. With
`--no-exec`, each lists the bindings that would be used instead.

- **Some rules stay TCW's.** Most of these skills also hold rules your text
  cannot turn off, such as asking you before anything is posted to a GitHub issue.
- **Skills without a row can still follow your text.** The
  [`commands-process-inbox`](../../skills/commands-process-inbox/SKILL.md),
  [`commands-plan-work`](../../skills/commands-plan-work/SKILL.md) and
  [`commands-drive-work-to-completion`](../../skills/commands-drive-work-to-completion/SKILL.md)
  skills work through the stages, so they follow your stage instructions. The
  [`work`](../../skills/work/SKILL.md) skill reads two more procedures when
  you ask for what they cover: [`search`](../../tcw/work/procedures/search.md), for
  a question about the board, and
  [`audit-backlog`](../../tcw/work/procedures/audit-backlog.md), for a review of the
  unfinished items.
- **They are each project's own.** Like a stage's bindings, a procedure's text
  never reaches a child project.

The exact rules for each key are in the reference:
[`work.procedures`](../../skills/configure/references/work.md#workprocedures),
[`capabilities.procedures`](../../skills/configure/references/work.md#capabilitiesprocedures)
and
[`taxonomy.procedures`](../../skills/configure/references/work.md#taxonomyprocedures).

## How hooks run

A **hook** is a `command` binding in a `pre` or `post` list.
`tcw work advance` runs them when it moves an item:

- **`pre` hooks run only for the target stage**, after TCW's own checks for
  that stage, in the order written.
- **A failing `pre` hook refuses the move** (exit code 3), unless the move is
  forced with `--force` and `--reason`, which runs every check, moves anyway,
  and records what failed in the trace comment.
- **`pre` hooks may run again for the same move.** `--dry-run` runs them, and
  in Jira mode the Jira workflow can refuse a move after they ran, so the next
  attempt runs them again. Write them so that running twice does no harm.
- **`post` hooks run after the move.** A failure keeps the move, stops the
  remaining `post` hooks, names the file that declared the failed one, and
  makes `advance` exit with code 6.
- **They run from the project's root folder**, through the shell, with no
  input; what they print goes to TCW's standard error. The shell is `sh`:
  `/bin/sh` on macOS and Linux, and on Windows the `sh` that Git for Windows
  installs (cmd only where there is none, and TCW then prints a warning that
  says so), so one hook works on all three.
  Under Git's `sh` on Windows, `$PWD` reads `/c/…` or `C:/…`, while the
  `TCW_*` variables hold `C:\…`; each form works there. Write a Windows path
  in a hook with `/`: a `\\` reaches a program as `\`.
- **They get these environment variables:** `TCW_SLUG` (the item's **full
  identifier**, its project, component and folder, such as
  `app.work/2026-10-24-add-login`; "slug" is a nickname for the full
  identifier), `TCW_STAGE` (the stage being moved into),
  `TCW_FROM_STAGE`, `TCW_ITEM_PATH` (the item's folder), `TCW_PROJECT_ROOT`,
  `TCW_CONFIG_DIR` (the folder a `file:` binding in the declaring file is read
  from, so the project's root for a file in `.tcw/`), and, on a
  forced move, `TCW_FORCED` and `TCW_REASON`.
- **A `generate:` script gets the same variables**, except that `TCW_STAGE`
  is the stage whose prompt is being composed and `TCW_FROM_STAGE`,
  `TCW_FORCED` and `TCW_REASON` are absent, plus `TCW_HOOK_ROLE`,
  `TCW_HOOK_KIND`, `TCW_HOOK_ID` and `TCW_HOOK_PHASE`. On standard input it
  reads one JSON object, `{"schema": 2, "item": …, "request": …, "hook": {…}}`.
- **Text can carry the item's request.** The pair
  `{{tcw:request}}…{{/tcw:request}}` in any prompt text is replaced by the
  item's request, or by the text between the markers when there is none.
- **Each has limits:** a hook or script that runs longer than
  `work.hooks.timeout` (300 seconds by default) is stopped and fails, and a
  script that prints more than `work.hooks.output-cap` (64 KiB by default)
  contributes nothing. A `generate:` script, and anything it started, is
  also stopped when `tcw` is stopped by Ctrl-C or SIGTERM while waiting on
  it.

The full rules, with every variable and the stdin object, are in
[`work.md`](../../skills/configure/references/work.md#how-hooks-run).

## Declaring which documents track which changes

A project can list the documents that must move with its code, so the
lifecycle puts them in front of the agent instead of hoping it goes looking:

```yaml
# .tcw/tcw-config.yaml
work:
    documentation:
        - path: README.md
          trigger: Public-API
          description: >-
              Public-facing overview and CLI usage. Update when the public
              surface or user-facing behavior changes.
        - path: docs/changelogs/upcoming/<folder>.md
          trigger: Any-Code-Change
          description: >-
              Developer changelog; technical, grouped by category. One file
              per work item, named after the item's folder name, never its
              full identifier, whose `/` would make a path.
```

Three keys per entry, all required. `tcw validate` checks their shape: a blank
field, an absolute path, a path that leaves the project, whitespace inside a
trigger, and the same path declared twice under the _same_ trigger. It
deliberately does **not** check that `path` exists (an entry routinely names a
file you intend to create, or a pattern such as
`docs/changelogs/upcoming/<folder>.md`, where each change adds its own file
named after its work item's folder) or that `trigger` is one of the common
names (the names are yours to extend).

One file may appear in several entries as long as their triggers differ, which
is how a large document whose sections answer to different changes is
expressed: a `README.md` entry under `Public-CLI-API` for its command
reference, and a second `README.md` entry under `Validation-Rules` for the
section listing what the validator rejects. Each trigger is evaluated on its
own, so a change that touches only one of them updates only that entry's
material.

`tcw work docs` prints them; `--json` adds `source`, which is `config` when you
have declared entries and `agent-guide` when you have not. In `bookshelf`, of
[the unary example](../../examples/unary/README.md):

<!-- tcw-example: unary/bookshelf -->

```console
$ tcw work docs
README.md          [Public-API]       What the library system does for members and librarians. Update when what a member or librarian can do changes.
docs/changelog.md  [Any-Code-Change]  One line per change, newest first, under the date it shipped.
$ tcw work docs --json
{
  "schema": 2,
  "source": "config",
  "entries": [
    {
      "path": "README.md",
      "trigger": "Public-API",
      "description": "What the library system does for members and librarians. Update when what a member or librarian can do changes."
    },
    {
      "path": "docs/changelog.md",
      "trigger": "Any-Code-Change",
      "description": "One line per change, newest first, under the date it shipped."
    }
  ]
}
```

`tcw work stage prompt plan` and `tcw work stage prompt implement` include the
entries inline, so checking the documentation is part of the stage's
instructions rather than a convention an agent has to remember. A project that
declares nothing gets the stages' own wording, and the `documentation-sync`
skill reads a `## Documentation Sync` section from the agent guide instead.
The rules are in
[`docs-sync.md`](../../skills/configure/references/docs-sync.md).

## Example: keeping git in step with each stage change (something your project adds)

TCW never changes git state: it writes an item's files and leaves recording
them to you. This example is one way a project can keep git in step with its
work items, using only a stage's `prompt` text and a `post` hook. It behaves
the same under Claude Code, Codex and Pi, and with either backend.

### The commit hook

The hook is a short script. TCW's repository ships it as
[`.tcw/hooks/commit-item-after-move.sh`](../../.tcw/hooks/commit-item-after-move.sh);
copy it into your own repository at the same path, `.tcw/hooks/`,
where TCW recommends keeping the scripts it runs (see
[Your own files in `.tcw/`](#your-own-files-in-tcw)). It commits whatever is in the item's folder when
the hook runs, including a document that is only half written, so it suits a
project that moves an item on only when the stage's work is in the folder. An
item nested in the moved item's folder is left out: its files are committed
when that item is moved.

```sh
#!/bin/sh
# Commit this work item's files after TCW moves it to a new stage.
# An opt-in example: TCW itself never changes git state.
set -eu
cd "$TCW_ITEM_PATH"
# Items nested in this one's folder are theirs to commit, so each folder
# below holding tcw-work-item.yaml is left out. The search skips what TCW
# never looks in for items: hidden folders, resources/, comments/ and the
# stage folders, whose names are the stages of STAGES in tcw/work/model.py.
# A folder it cannot read stops the hook before anything is staged.
found=$(find . \( -type d ! -path . \( -name '.*' -o -name resources \
    -o -name comments -o -name inbox -o -name request -o -name spec \
    -o -name plan -o -name implement -o -name review -o -name qa \
    -o -name completed -o -name discarded -o -name postmortem \) -prune \) \
    -o \( -type f -name tcw-work-item.yaml ! -path ./tcw-work-item.yaml -print \))
set -- .
while IFS= read -r state; do
    if [ -n "$state" ]; then
        set -- "$@" ":(exclude)${state%/tcw-work-item.yaml}"
    fi
done <<FOUND
$found
FOUND
git add -A -- "$@"
if git diff --cached --quiet -- "$@"; then
    exit 0   # nothing to commit: normal in Jira mode, where a move may change no file
fi
git commit --quiet -m "Move $TCW_SLUG to $TCW_STAGE" -- "$@"
```

- **It works from the item's folder, `TCW_ITEM_PATH`**, not the project root
  that hooks start in. A work store kept in another repository has to be
  committed in that repository, and git finds the repository from the current
  folder, so changing to the item's folder first makes the script right in
  both layouts.
- **The commit message names the project as well as the item**, because
  `TCW_SLUG` is the item's full identifier, such as
  `app.work/2026-10-24-add-login`.
- **It commits only the item's folder.** `-- .` limits both the staging and the
  commit to that folder, so your other changes, staged or not, are left alone.
- **It succeeds without a commit when nothing in the folder changed**, which is
  the usual case in Jira mode, where a move changes the ticket rather than a
  file.

### The configuration

Pulling is **prompt text**, an instruction to the agent rather than a hook, so
a failed pull never blocks a move. The instruction pulls the project's own
checkout and, when the work store is kept in another repository, that
repository too, since the project's checkout does not contain it:

```yaml
work:
    stages:
        request:
            prompt: &pull-first
                - blob: >-
                      Before you start, bring this checkout up to date with
                      `git pull --ff-only`. If the folder that
                      `tcw work path <item>` prints is inside a different
                      git repository, also run
                      `git -C <that folder> pull --ff-only`. If either
                      pull fails, tell the user and carry on with what
                      you have.
                - inherit: true
            post: &commit-after-move
                - command: sh .tcw/hooks/commit-item-after-move.sh
        spec: { prompt: *pull-first, post: *commit-after-move }
        plan: { prompt: *pull-first, post: *commit-after-move }
        implement: { prompt: *pull-first, post: *commit-after-move }
        review: { prompt: *pull-first, post: *commit-after-move }
        qa: { prompt: *pull-first, post: *commit-after-move }
        completed: { post: *commit-after-move }
        discarded: { post: *commit-after-move }
        postmortem: { prompt: *pull-first }
```

- `&pull-first` and `*pull-first` are a YAML **anchor** and **alias**: the
  list is written once, under `request`, and reused by name. TCW's own edits to
  `.tcw/tcw-config.yaml`, such as `tcw work tags add`, keep them intact, or
  refuse and say what to change by hand.
- `- inherit: true` keeps TCW's own instructions after the pull instruction.
  Without it, the stage would print only the pull instruction.
- `postmortem` has no `post`, because nothing ever moves into it.
- Leave out the lines for any stage your project has turned off.
- In Jira mode, each stage also carries its `status`, as
  [`jira.md`](../../skills/configure/references/jira.md#stages-and-statuses)
  describes.
- A work store kept in another repository is brought up to date **only** by
  this instruction, when an agent starts a stage. Nothing refreshes it between
  stages, and `tcw project provision` never updates a copy that already exists.

### Pushing, if you want it

Pushing is an optional second `post` entry:

```yaml
post: &commit-and-push
    - command: sh .tcw/hooks/commit-item-after-move.sh
    - command: git -C "$TCW_ITEM_PATH" push --quiet
```

A failed push, for example when you are offline, makes `tcw work advance` exit
with code 6: the item has moved, the commit is local, and your next push
carries it.

### What the example does not do

- **It does not commit a new item when it is created.** Creating an item is
  not a move, so `tcw work new` runs no hooks,
  and a new item's folder stays uncommitted until the item's first move, when
  the example commits it along with that move's changes. Adopting a Jira
  ticket is different: `tcw work tickets adopt` runs the `request` stage's
  `post` hooks, so the example commits an adopted item's folder straight away.
- **It does not commit a rename in full.** `tcw work rename` is not a move
  either, so it runs no hooks. At the item's next move, the example commits
  the files in the item's new folder only, since it commits nothing outside
  that folder. The old folder's removal, and the `parent` and `blocked-by`
  lines the rename rewrote in other items, are left uncommitted, and until you
  commit them the repository's history holds both the old folder and the new
  one. Commit the rest of a rename yourself.
- **It does not get past your own git hooks.** A check your repository runs on
  every commit can fail the commit. That is a failed `post` hook: `advance`
  exits with code 6, and the move stands.

### Keeping it to yourself

`prompt` and `post` may be set in personal configuration, so one person can
put the same bindings in `.tcw/tcw-config.local.yaml` without changing
anything for the team. A personal `post` list replaces the team's `post` list for that
stage, so write `- inherit: true` in it to keep the team's hooks as well; `pre`
hooks cannot be changed personally:

```yaml
# .tcw/tcw-config.local.yaml
work:
    stages:
        plan:
            prompt:
                - blob: Before you start, run `git pull --ff-only`.
                - inherit: true
            post:
                - inherit: true
                - command: sh ~/bin/tcw-commit-item.sh
```

The script lives outside the project, in your home folder: a command is not
confined to the project, so `sh ~/bin/tcw-commit-item.sh` works from every
checkout and worktree of it, and your copy is never committed.

Keep your personal prompt files and scripts out of `.tcw/prompts/` and
`.tcw/hooks/`, which hold the team's committed files (see
[Your own files in `.tcw/`](#your-own-files-in-tcw)):

- **If a personal file must sit inside the project**, list it in
  `.git/info/exclude` rather than in `.tcw/.gitignore`. `.git/info/exclude`
  is git's own list of files to ignore in this copy of the repository: it is
  never committed, and every linked worktree of the repository shares it.
  `.tcw/.gitignore` is committed, so a line there would put your file's name
  into the team's file.
- **A linked git worktree** that has no personal file of its own uses the
  main checkout's, but reads that file's `file:` paths and runs its commands
  from the worktree. A file that is not committed must therefore exist in the
  worktree too.
- **Text that applies to every project you work in** goes in your user-wide
  file: a `file:` there is read from that file's own folder, so the text can
  sit beside it.

[`personal.md`](../../skills/configure/references/personal.md) has the rules
for personal files.
