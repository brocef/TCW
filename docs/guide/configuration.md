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

- [Configuration Files](#configuration-files)
    - [The `.tcw/` Folder](#the-tcw-folder)
    - [Keeping your own files in `.tcw/`](#keeping-your-own-files-in-tcw)
    - [Format Version](#format-version)
- [Configuration Layers](#configuration-layers)
    - [Personal Configuration](#personal-configuration)
    - [Keeping your personal files out of the repository](#keeping-your-personal-files-out-of-the-repository)
    - [Inherited Configuration](#inherited-configuration)
    - [Effective Configuration](#effective-configuration)
    - [Missing Parents](#missing-parents)
    - [Configuration Errors](#configuration-errors)
- [Bindings](#bindings)
- [Work Lifecycle](#work-lifecycle)
    - [Turning stages on and off](#turning-stages-on-and-off)
    - [Lifecycle Hooks](#lifecycle-hooks)
- [Dynamic Prompting](#dynamic-prompting)
    - [Stage Prompts](#stage-prompts)
    - [Procedures](#procedures)
    - [Choices](#choices)
    - [Configurable Skills](#configurable-skills)
- [Documentation Entries](#documentation-entries)
- [Keeping git in step with each stage change](#keeping-git-in-step-with-each-stage-change)
    - [The commit hook](#the-commit-hook)
    - [The stage configuration](#the-stage-configuration)
    - [Pushing after each move](#pushing-after-each-move)
    - [Limits of the example](#limits-of-the-example)

## Configuration Files

### The `.tcw/` Folder

A **project** is a folder holding `.tcw/tcw-config.yaml`; that folder is the
project's root. The place is fixed: no setting moves
`.tcw/`, and every path the configuration holds is read from the project's
root, not from `.tcw/`. `tcw project new` creates the folder. It can hold:

- `.tcw/tcw-config.yaml`, the project's shared file, committed with the
  project, which everyone working on it reads;
- `.tcw/tcw-config.local.yaml`, your **personal file** for this project, holding
  settings that are yours alone (see
  [Configuration Layers](#configuration-layers));
- `.tcw/tcw-manifest.yaml` and `.tcw/tcw-manifest.local.yaml`, which say
  where other projects are on this machine, shared and personal. They are
  described in [Related projects](multi-repo.md);
- `.tcw/.gitignore`, which `tcw project new` writes so that the two personal
  files, `/tcw-config.local.yaml` and `/tcw-manifest.local.yaml`, are never
  committed;
- your project's own prompt files and hook scripts, if you keep them here
  as [recommended below](#keeping-your-own-files-in-tcw).

A project made by TCW 3.x keeps its configuration in a `tcw-config.yaml` at its
root instead, and TCW 4 refuses to work in it until it is converted; the
[migration guide](../upgrading/migration-guide-3.X-to-4.0.0.md) says how.

### Keeping your own files in `.tcw/`

Your configuration can name files of your own: text that a `file:`
[binding](#bindings) adds to an agent's instructions, and scripts that TCW
runs. TCW recommends
keeping them in two folders inside `.tcw/`:

- **`.tcw/prompts/`** for the text files you bind with `file:`: extra stage
  instructions, procedure text, and outlines (templates) for documents.
- **`.tcw/hooks/`** for the scripts TCW runs for you: the commands in a
  stage's `pre` and `post` lists, and `generate:` scripts, which print text for
  an agent. A `generate:` script is not a lifecycle hook, but it runs from the
  same folder and has the same time limit.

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

**Projects in a family.** Bindings are each project's own and are never
inherited (see [Inherited Configuration](#inherited-configuration)). So each
project keeps its own `.tcw/prompts/` and `.tcw/hooks/`, including each project
of a monorepo (one repository holding several projects). A child's `file:`
cannot name a file in its parent's folder, because a `file:` must stay inside
its own project; a symlink inside the child that points at the parent's file is
refused too, because TCW follows the link before it checks where the file is.
Text that several projects share is either copied into each, or printed by a
`generate:` script that reads the shared file: scripts are not confined to the
project, so one can read it by a relative path such as
`../../.tcw/prompts/shared.md`.

**Personal files** do not belong in these two folders, which hold the team's
committed files;
[Keeping your personal files out of the repository](#keeping-your-personal-files-out-of-the-repository)
says where they go instead.

### Format Version

Every `tcw-*.yaml` file TCW writes starts with a `tcw-version` line: the
shared and personal files, the manifests, and the state file each object keeps
in its folder, such as a work item's `tcw-work-item.yaml`. It names the version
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
minor numbers of `tcw-version` matter: a patch release never changes a format.
Your user-wide file (see [Configuration Layers](#configuration-layers)) is not a
`tcw-*.yaml` file and must not hold a `tcw-version` line: every TCW on the
machine reads that one file, and a 3.x TCW refuses the line too. One there stops
every command run in a project with exit 1 and says to remove it.

Keys follow
[one naming rule](../../skills/configure/references/work.md#tcw-version), which
3.x files may break; `tcw migrate` corrects those too.

## Configuration Layers

A command reads its project's configuration in **layers**, each a source of
settings whose values win over those of the one before it:

1. TCW's own defaults (shown as `built-in`);
2. the project's shared file, `.tcw/tcw-config.yaml`;
3. your **user-wide file**, which applies to every project you work in:
   `$XDG_CONFIG_HOME/tcw/config.yaml` when that variable holds an absolute
   path, and otherwise `~/.config/tcw/config.yaml`;
4. your personal file for this project, `.tcw/tcw-config.local.yaml`;
5. environment variables that override one key of one project (see
   [Personal Configuration](#personal-configuration)).

### Personal Configuration

**Personal configuration** is what belongs to you rather than to the team: your
user-wide file, your personal file for a project, the environment variables that
override one key, and your personal [manifest](multi-repo.md#manifests), which
says where projects are on your machine. The first three may set only the keys
TCW lists as personal: your name, the names of the variables holding your Jira
credentials, a stage's `prompt` and `post` lists, and procedures; the project's
personal file may also add to its `children`. The reference has the
[whole list](../../skills/configure/references/personal.md#who-may-set-each-key).
A personal value for any other key is refused with an error naming the file or
variable.

A personal `post` list for a stage **replaces** the project's `post` hooks for
that stage unless it holds `inherit: true`, so you can drop a hook for yourself.
`pre` hooks are shared, so the project's checks always run.

An **environment override**, a variable named `TCW_<KEY>__<PROJECT>`, sets one
of those keys for one project, such as `TCW_USER_NAME__APP` for `user.name` in
project `app`. `TCW_NO_PERSONAL_CONFIG=1` turns off both personal files and
every such variable. The name rule, how values are read and how the layers merge
are in [`personal.md`](../../skills/configure/references/personal.md), and what
a 3.x project's credential variable names need is in the
[migration guide](../upgrading/migration-guide-3.X-to-4.0.0.md).

Your personal configuration may name prompt files and scripts that are yours
alone. Here one person adds an instruction and a script to a stage, without
changing anything for the team; `inherit: true` keeps the team's own
[bindings](#bindings):

```yaml
# .tcw/tcw-config.local.yaml
tcw-version: 4.0.0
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

### Keeping your personal files out of the repository

Keep your personal prompt files and scripts out of `.tcw/prompts/` and
`.tcw/hooks/`, which hold the team's committed files (see
[Keeping your own files in `.tcw/`](#keeping-your-own-files-in-tcw)):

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

### Inherited Configuration

A project **inherits** configuration from its parents, the projects named in
its `parents:` list; the project is each parent's **child**. Each of those
parent links says in its
[`inherit`](../../skills/configure/references/projects.md#parents) what it
passes down, and only a link that passes `config` passes configuration. Parent
links, children and how TCW finds a parent on this machine are described in
[Related projects](multi-repo.md).

A link that passes `config` passes exactly these **inherited keys**:

- `work.tags`, the tags the project may apply;
- `work.jira`, with every key under it, which a project takes only when its
  own `work.backend` is `jira`. A project that keeps its items in files may
  hold it for the projects that inherit from it, and does not use it itself.

Everything else is each project's own. In particular **`work.backend` is
never inherited**: a project that keeps its items in Jira says
`work.backend: jira` in its own file, and takes the rest of `work.jira` from
its parent. Stages, hooks, procedures, choices, documentation entries and store
locations are never inherited either.

The parents come first: TCW reads each parent's layers, farthest first, then the
project's own five layers in the order above, so a value the project sets itself
wins. From a parent it takes only the inherited keys: from its shared file, from
its personal file (the Jira credential names), and from your user-wide file and
the variables naming that parent. A child of this project in turn receives the
inherited keys as this project's layers left them. Mappings merge key by key, so
a child can take `work.jira.site` from its parent and set its own
`work.jira.project`; a list or a single value set by a later project replaces
the earlier one whole. [Effective Configuration](#effective-configuration) shows
which project each value came from.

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

In a child, `tcw work tags rm` removes only the child's own tags. A tag a parent
registers is refused with exit code 3, as in `recipes-mobile`, the child in
[the simple-inheritance example](../../examples/simple-inheritance/README.md):

<!-- tcw-example: simple-inheritance/recipes-mobile -->

```console
$ tcw work tags rm bug
tcw work tags rm: tag 'bug' is inherited from 'recipes'; to drop it, list this project's tags under work.tags in .tcw/tcw-config.yaml without an 'inherit: true' entry
```

### Effective Configuration

The **effective configuration** is what every command uses once all the layers
are read. `tcw project config` prints it, and `--origin` adds where each value
came from. Here `app` inherits from `lib`:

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
exits 1. A setting a parent cannot give, because it is
[missing](#missing-parents) or [broken](#configuration-errors), stops it with
nothing printed.

### Missing Parents

A parent that passes `config` may not be on this machine, for example in a fresh
clone of a child. A command stops only when it reads a setting that missing
parent could have given and that no later project decides; it exits with code 7,
before it writes anything or contacts Jira, and names the key and the parent.
Here `recipes-mobile`, the child in
[the simple-inheritance example](../../examples/simple-inheritance/README.md),
lists its tags after its parent `recipes` is moved away in a copy of the example
([how the samples were run](../../examples/README.md#samples-in-the-guides));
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

In either kind of project, six commands never stop on a missing parent,
because they read nothing it could give: `tcw work path`, `tcw work lifecycle`,
`tcw work docs`, and `tcw work stage prompt`, `tcw work procedure` and
`tcw work choice` given no item. `tcw validate` never stops on it either: it reports the parent as
unresolved and exits 0.

### Configuration Errors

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

## Bindings

A **binding** is one entry in a list in your configuration that tells TCW where
to find some text, or what to run. A stage's prompt, its hooks and every
procedure are lists of bindings. Each one is a mapping that names one kind:

- `blob:` is text written in place;
- `file:` reads a text file, usually one in your project;
- `generate:` runs a script whose output is the text;
- `skill:` names an agent skill for the agent to use;
- `command:` runs a shell command.

[Dynamic Prompting](#dynamic-prompting) uses the kinds that give text, and
[Lifecycle Hooks](#lifecycle-hooks) those that run something. The reference has
a
[table of what each list accepts](../../skills/configure/references/work.md#binding-kinds),
and says which folder a `file:` path is read from.

Two more keys work in these lists, except that the two
[procedures](#procedures) named `create` do not accept `when:`:

- `when:` limits a binding to work items carrying any of its `tags` and none of
  its `not-tags`.
- `inherit: true`, an entry of its own, keeps the list from the
  [layer](#configuration-layers) below at that position. Without it, your list
  **replaces** that one.

Bindings are each project's own: a child never inherits them.

## Work Lifecycle

Every work item moves through the same table of stages, described in
[the work guide](work.md); `tcw work lifecycle` prints it for your project. Under
`work.stages.<stage>` a project can turn some stages off, attach checks and
commands to a stage, and add to what an agent is told there. That last part is
[Dynamic Prompting](#dynamic-prompting).

### Turning stages on and off

A stage your project does not need can be turned off, and items that reach it
afterwards skip it. An item already there has to be moved on, and `tcw validate`
names it. Here nothing goes through a separate plan:

```yaml
work:
    stages:
        plan:
            enabled: false
```

Only some stages are optional; the reference
[lists them](../../skills/configure/references/work.md#workstagesenabled).

### Lifecycle Hooks

A **lifecycle hook** is something TCW acts on when a work item moves into a
stage, listed as [bindings](#bindings) in one of two lists:

- `pre` holds checks that must pass before the item moves in. A check that fails
  refuses the move, unless the move is forced with a reason.
- `post` holds what happens after the item has moved in. A failure there never
  undoes the move.

```yaml
work:
    stages:
        implement:
            pre:
                - command: test -f docs/plan-approved
        completed:
            post:
                - command: sh .tcw/hooks/notify-team.sh
                - skill: release-notes
```

TCW runs each `command:` itself. A `skill:` in a `post` list is named for the
agent to run, never run by TCW, and one in a `pre` list is refused: a check that
is only reported would always pass.

**Write `pre` hooks so that running twice does no harm.** Asking whether a move
would be allowed, with `--dry-run`, runs them too. A move they allowed can also
still be refused afterwards, by Jira for example, and tried again.

A hook is told which item is moving, between which stages, and in which project,
and it is stopped if it runs too long. The reference has the
[order hooks run in, their folder and shell, on Windows too, and every variable they receive](../../skills/configure/references/work.md#how-hooks-run),
and their [time limit](../../skills/configure/references/work.md#hook-limits).

## Dynamic Prompting

**Dynamic Prompting** is how a project changes what its agents are told without
editing a skill. TCW builds the instructions an agent reads from its own text
and yours, at the moment they are needed. TCW ships its own text for every stage
an agent works and for every procedure, so a project that configures nothing
gets those; a project with its own way of working adds to them, or replaces
them, where it differs.

TCW encourages this. A rule kept in Dynamic Prompting reaches the agent at the
stage where it applies, while one kept in a general agent guide is read at the
start of a session and has to be remembered.

TCW builds the text the same way in every AI harness. How it reaches the agent
differs: Claude Code puts it into a skill as the skill loads, and in Codex and Pi
the agent runs the command the skill names. See
[Using TCW from an AI harness](ai-harness.md#harness-differences).

Your text is a list of [bindings](#bindings). In your project's file,
`inherit: true` stands for TCW's own text, so a list holding it adds to TCW's
instructions and a list without it replaces them. In a personal file it stands
for the project's list, in the same way.

- **Text can include the item's request**, wherever you put a pair of
  [request markers](../../skills/configure/references/work.md#the-request-in-a-prompt-tcwrequesttcwrequest).
- **A `generate:` script can decide what to say.** It is
  [given the item and its request](../../skills/configure/references/work.md#what-a-generate-binding-gets).
  When it fails, runs too long or prints too much
  ([the limits](../../skills/configure/references/work.md#hook-limits)), the
  whole prompt fails with a message naming the script, so an agent never works
  from half its instructions.
- **To see what an agent will read,** run the command its skill runs:
  `tcw work stage prompt <stage> [<item>]`, `tcw work procedure <id>`,
  `tcw capabilities procedure create` or `tcw taxonomy procedure create`. With
  `--no-exec`, each lists the bindings that would be used instead.

Some of the texts linked below hold paragraphs for both places work can be kept, the
filesystem and Jira. An agent gets only the ones for your project's backend.

### Stage Prompts

A **stage prompt** is what an agent reads before working a stage. This one adds
three things to TCW's own text for `spec`, one of them for bugs only:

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
```

TCW's default text for each stage: [`inbox`](../../tcw/work/prompts/inbox.md),
[`request`](../../tcw/work/prompts/request.md),
[`spec`](../../tcw/work/prompts/spec.md),
[`plan`](../../tcw/work/prompts/plan.md),
[`implement`](../../tcw/work/prompts/implement.md),
[`review`](../../tcw/work/prompts/review.md),
[`qa`](../../tcw/work/prompts/qa.md)
and [`postmortem`](../../tcw/work/prompts/postmortem.md).

### Procedures

A **procedure** is one of TCW's named sets of instructions that is not a stage,
such as how an idea becomes a work item. A project can add to a procedure or
replace it, but cannot add procedures of its own.

Procedures for work items go under `work.procedures`, named by their id. The two
for wording a capability and a taxonomy term go under `capabilities.procedures`
and `taxonomy.procedures`, where the only id is `create`:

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

Those two do not accept `when:`, because their commands take no work item. The
exact rules for each key are in the reference:
[`work.procedures`](../../skills/configure/references/work.md#workprocedures),
[`capabilities.procedures`](../../skills/configure/references/work.md#capabilitiesprocedures)
and
[`taxonomy.procedures`](../../skills/configure/references/work.md#taxonomyprocedures).

Two procedures have no skill of their own. The
[`work`](../../skills/work/SKILL.md) skill reads them when you ask for what they
cover: [`search`](../../tcw/work/procedures/search.md), for a question about the
board, and [`audit-backlog`](../../tcw/work/procedures/audit-backlog.md), for a
review of the unfinished items.

### Choices

A **choice** is a question TCW has an agent ask you, with options to pick from.
There are three, and a project can change what each one offers:

| Choice         | What it asks                                          | Asked by                                                                                                                     |
| -------------- | ----------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `pick-items`   | whether to work on an item in this run                | the [`extras-autonomous-work`](../../skills/extras-autonomous-work/SKILL.md) skill, once, at the start                       |
| `run-stages`   | who does an item's remaining stages                   | the [`commands-drive-work-to-completion`](../../skills/commands-drive-work-to-completion/SKILL.md) skill, before `implement` |
| `settle-audit` | what to do about each item a backlog audit reports on | the [`audit-backlog`](../../tcw/work/procedures/audit-backlog.md) procedure, after its report                                |

This project keeps TCW's two answers to `pick-items` and adds one of its own:

```yaml
work:
    choices:
        pick-items:
            - inherit: true
            - id: plan-only
              label: Only plan it
              description: Write its spec and plan, and stop there.
              instruction: Work this item to the end of its plan stage, then stop.
```

The `label` and the `description` are what you read when you are asked. The
`instruction` is what the agent does when you pick the option. Because your team
wrote it and not TCW, the agent shows it to you before you answer.

To change one of TCW's options, keep `inherit: true` and add an option with the
same `id`: yours takes its place. Without `inherit: true`, only your options are
offered. An empty list turns the choice off, and the agent asks in its own words
instead.

An option is only text. It cannot run a command or read a file, though an
instruction may tell the agent to run one. The options belong to the whole team,
so a personal file cannot set them. The exact rules are in the reference:
[`work.choices`](../../skills/configure/references/work.md#workchoices).

To see a choice as an agent does, run `tcw work choice <choice>`. Name items
after it to see the question asked about them, each with a note if you like:
`tcw work choice settle-audit '<item>=Tag: add billing'`. You can answer an
agent with an option's label, its `id` or your own words, and one reply can answer
for several items. In Claude Code you can also
[answer for several items from a list](ai-harness.md#answering-a-choice-about-several-items).

### Configurable Skills

These skills read text you can change. The last column is what each reads until
you configure something:

| Skill                                                                    | What your text changes                                              | Key to set                           | TCW's default text                                                      |
| ------------------------------------------------------------------------ | ------------------------------------------------------------------- | ------------------------------------ | ----------------------------------------------------------------------- |
| [`stage-prompt`](../../skills/stage-prompt/SKILL.md)                     | how an agent works one stage                                        | `work.stages.<stage>.prompt`         | one per stage, [listed above](#stage-prompts)                           |
| [`stage-subagent`](../../skills/stage-subagent/SKILL.md)                 | the same text, when a subagent works the stage                      | `work.stages.<stage>.prompt`         | one per stage, [listed above](#stage-prompts)                           |
| [`work-create`](../../skills/work-create/SKILL.md)                       | how an idea becomes a work item                                     | `work.procedures.create-work`        | [`create-work`](../../tcw/work/procedures/create-work.md)               |
| [`commands-pause-work`](../../skills/commands-pause-work/SKILL.md)       | how work is stopped, and what is saved for resuming it              | `work.procedures.pause-work`         | [`pause-work`](../../tcw/work/procedures/pause-work.md)                 |
| [`documentation-sync`](../../skills/documentation-sync/SKILL.md)         | how the documents a change must update are decided                  | `work.procedures.documentation-sync` | [`documentation-sync`](../../tcw/work/procedures/documentation-sync.md) |
| [`extras-autonomous-work`](../../skills/extras-autonomous-work/SKILL.md) | who advises the agent, and what it does where a person would decide | `work.procedures.unattended-work`    | [`unattended-work`](../../tcw/work/procedures/unattended-work.md)       |
| [`extras-triage-issues`](../../skills/extras-triage-issues/SKILL.md)     | how GitHub issues are sorted and answered                           | `work.procedures.triage-issues`      | [`triage-issues`](../../tcw/work/procedures/triage-issues.md)           |
| [`capabilities-create`](../../skills/capabilities-create/SKILL.md)       | how a capability is worded                                          | `capabilities.procedures.create`     | [`create`](../../tcw/capabilities/procedures/create.md)                 |
| [`taxonomy-create`](../../skills/taxonomy-create/SKILL.md)               | how a taxonomy term is worded                                       | `taxonomy.procedures.create`         | [`create`](../../tcw/taxonomy/procedures/create.md)                     |

The [`commands-process-inbox`](../../skills/commands-process-inbox/SKILL.md),
[`commands-plan-work`](../../skills/commands-plan-work/SKILL.md) and
[`commands-drive-work-to-completion`](../../skills/commands-drive-work-to-completion/SKILL.md)
skills have no row, but they work through the stages, so they follow your stage
prompts.

Most of these skills also hold rules your text cannot turn off, such as asking
you before anything is posted to a GitHub issue.

## Documentation Entries

A **documentation entry** names a document that must change along with a kind of
change to the project. A project lists its entries, so that an agent is shown
them at the right stage instead of having to remember to look:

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

Each entry gives the document's `path`, the `trigger` that says which kind of
change it answers to, and a `description` of what to write there. A project may
name triggers of its own, and an entry may name a file that does not exist yet.
The reference has the
[exact rules](../../skills/configure/references/docs-sync.md#workdocumentation).

One file may appear in several entries as long as their triggers differ, which
is how a large document whose sections answer to different changes is
expressed: a `README.md` entry under `Public-CLI-API` for its command
reference, and a second `README.md` entry under `Validation-Rules` for the
section listing what the validator rejects. Each trigger is evaluated on its
own, so a change that touches only one of them updates only that entry's
material.

`tcw work docs` prints the entries; `--json` adds `source`, which is `config`
when you have declared entries and `agent-guide` when you have not. In
`bookshelf`, of [the unary example](../../examples/unary/README.md):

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

## Keeping git in step with each stage change

TCW never changes git state: it writes an item's files and leaves recording
them to you. This example is one way a project can keep git in step with its
work items, using only a [stage prompt](#stage-prompts) and a `post`
[lifecycle hook](#lifecycle-hooks). It behaves
the same under Claude Code, Codex and Pi, and with either backend.

### The commit hook

The hook is a short script. TCW's repository ships it as
[`.tcw/hooks/commit-item-after-move.sh`](../../.tcw/hooks/commit-item-after-move.sh);
copy it into your own repository at the same path, `.tcw/hooks/`, where TCW
recommends keeping the scripts it runs (see
[Keeping your own files in `.tcw/`](#keeping-your-own-files-in-tcw)). It commits
whatever is in the item's folder when the hook runs, including a document that
is only half written, so it suits a project that moves an item on only when the
stage's work is in the folder. An item nested in the moved item's folder is left
out: its files are committed when that item is moved.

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

### The stage configuration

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

### Pushing after each move

Pushing is an optional second `post` entry:

```yaml
post: &commit-and-push
    - command: sh .tcw/hooks/commit-item-after-move.sh
    - command: git -C "$TCW_ITEM_PATH" push --quiet
```

A failed push, for example when you are offline, makes `tcw work advance` exit
with code 6: the item has moved, the commit is local, and your next push
carries it.

### Limits of the example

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

One person can also set this up for themselves alone;
[Keeping your personal files out of the repository](#keeping-your-personal-files-out-of-the-repository)
shows where the files go.
