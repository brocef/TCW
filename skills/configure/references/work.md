# Configure the work axis

Everything under `work:` in `.tcw/tcw-config.yaml` is described here, except two
keys that have their own documents: the Jira connection, `work.jira`, is in
`jira.md`, and documentation entries, `work.documentation`, are in
`docs-sync.md`.

Each key below has its own heading, and the first line under the heading says
who may set it:

- **Shared** keys are the team's, set in `.tcw/tcw-config.yaml` only.
- **Overridable** keys may also be set by one person in their personal
  configuration, a file that is never shared (see `personal.md`).

`.tcw/tcw-config.yaml` is a file in the user's own repository, and TCW trusts it
exactly as much as any other file there: the commands it names run with the
user's permissions. This is not a sandbox.

After any change here, run `tcw validate`. It reports every key it does not
know, every value of the wrong shape, and which file each problem came from.
`tcw work lifecycle` then prints the stages and what is bound to each, and
`tcw project config --origin` prints the configuration every command actually
uses, with the project and the layer each value came from.

## The format line and key names

### `tcw-version`

Every `tcw-*.yaml` file TCW reads starts with a line naming the version of
TCW whose format it follows, written by `tcw project new` and by
`tcw migrate`:

```yaml
tcw-version: 4.0.0
id: my-app
```

It is not a setting. A configuration file without it stops every command:
`has no tcw-version: add 'tcw-version: 4.0.0' as its first line, or, for a TCW 3.x file, run 'tcw migrate' in this project`.
The guide [Configuration](../../../docs/guide/configuration.md) in the TCW
repository says how the line is read. The user-wide file is not a
`tcw-*.yaml` file and must not hold the line: one there stops every command
run in a project with exit 1, `<file>: tcw-version: the user-wide file takes no version, since every TCW on this machine reads it; remove this line`.

Every key follows one naming rule: lower-case letters and digits joined by
single hyphens. A key that breaks it is an error naming the file and the key,
so a binding's condition is written `not-tags`. A 3.x file writes it
`not_tags`, which 4.0 refuses with `write 'not-tags'`; `tcw migrate` renames
it.

## What a parent passes down

A parent link that passes `config` (`projects.md`) passes exactly two keys of
this document's: `work.tags`, and `work.jira` with every key under it, which a
project takes only when its own `work.backend` is `jira`. Every other key
here is each project's own: `work.backend`, the stages and their bindings,
hooks, procedures, choices, documentation entries and the store's location never
cross a parent link. A value the project sets itself wins over one a parent
passes. The guide [Configuration](../../../docs/guide/configuration.md) gives
the merge rules and what happens when that parent is not on this machine.

## Where the work store lives

### `work.path`

Shared: personal configuration cannot set it.

The folder holding the work items, by default `docs/work` inside the project:
a path relative to the project's folder, or a `.path` address such as
`tcw://planning.path/docs/work/my-project`. An absolute path, or one starting
with `~`, is refused. The folder may be inside another repository. Changing
the path moves nothing: items already in the old folder stay there and TCW
does not read them. `stores.md` has the rules shared by all three stores.

```yaml
work:
    path: ../planning/docs/work/my-project
```

### `work.repository`

Shared: personal configuration cannot set it.

Where the work store comes from when it is not on this machine: a repository
`url`, and optionally `ref`, the `path` of the store inside the repository,
and a local `checkout` folder. `tcw project provision` makes the copy. A store that is
already here always wins. The block is the same for all three stores and is
described in `stores.md`.

## The backend

### `work.backend`

Shared: personal configuration cannot set it.

Where an item's properties, stage, request and comments are kept: `filesystem`
(the default) keeps them in files in the item's folder, and `jira` keeps them
on a Jira ticket. In both, the item's documents (stage documents, rounds,
handoffs and declared record changes) are files in the item's folder.

```yaml
work:
    backend: jira
```

With `jira`, `work.jira` is required and every enabled stage needs a `status`;
both are described in `jira.md`. Changing the backend moves no items: a
command reads only the backend that is configured.

## Tags

### `work.tags`

Shared: personal configuration cannot set it.

The tags this project has registered, as a list. An item may carry only
registered tags. Tags are compared in lower case, so `CLI` and `cli` are the
same tag. Add and remove them with `tcw work tags add <tag>` and
`tcw work tags rm <tag>`, which change only this list in
`.tcw/tcw-config.yaml`.

```yaml
work:
    tags: [auth, billing, docs]
```

`work.tags` is one of the two keys a parent passes down. A list the project
writes replaces its parents' tags, unless it holds the entry
`- inherit: true`, which stands for the tags the parents passed, at that
position; `work.tags: null` takes none of them. `tcw work tags add` in a
child that has no `work.tags` of its own writes that entry first:

```yaml
work:
    tags:
        - inherit: true
        - mobile
```

## Stages

An item moves through a fixed table of stages: `inbox`, `request`, `spec`,
`plan`, `implement`, `review`, `qa`, then `completed` or `discarded`. One more
stage, `postmortem`, is a side stage: it is worked on beside a finished item,
and nothing ever moves into it. `tcw work lifecycle` prints the table. A
project cannot add a stage or rename one; it can turn some off, map them to
Jira statuses, and bind text and commands to each, under
`work.stages.<stage>`.

```yaml
work:
    stages:
        spec:
            enabled: false
        implement:
            prompt:
                - inherit: true
                - blob: Run the full test suite before you stop.
            pre:
                - command: test -f docs/plan-approved
        completed:
            post:
                - command: sh .tcw/hooks/notify-team.sh
```

A side stage takes only `enabled` and `prompt`.

### `work.stages.*.enabled`

Shared: personal configuration cannot set it.

`true` or `false`, `true` by default. Only `spec`, `plan`, `review`, `qa` and
`postmortem` can be turned off; turning off any other stage is reported. A
turned-off stage is skipped when an item moves on, and an item cannot be moved
into it.

### `work.stages.*.status`

Shared: personal configuration cannot set it.

The Jira status a stage maps to. It is read only with `backend: jira`, where
every enabled stage except the side stage needs one, and each stage needs its
own. With the filesystem backend a `status` is reported as a problem. `jira.md` describes how statuses are chosen.

### `work.stages.*.prompt`

Overridable: personal configuration may set it.

The text `tcw work stage prompt <stage>` prints: the instructions an agent
reads before it works the stage. It is a list of text bindings (see "Binding
kinds" below), composed in order and joined by a blank line.

TCW's own text for the stage is the list's starting value. A list written in
`.tcw/tcw-config.yaml` **replaces** it, unless the list holds an `inherit: true`
entry, which stands for TCW's own text at that position. Most projects want
`inherit: true`:

```yaml
work:
    stages:
        plan:
            prompt:
                - file: .tcw/prompts/lifecycle/planning-rules.md
                - inherit: true
```

`completed` and `discarded` have no text of their own.

### `work.stages.*.pre`

Shared: personal configuration cannot set it.

Checks that must pass before an item moves into this stage, as a list of
`command` bindings. They are part of the team's rules, so a person cannot
change them for themselves. How they run is under "How hooks run" below.

### `work.stages.*.post`

Overridable: personal configuration may set it.

What runs after an item has moved into this stage, as a list of `command`
bindings (run by TCW) or `skill` bindings (reported for the agent to run).
How they run is under "How hooks run" below. A person's own `post` list for a
stage replaces the team's for that stage unless it holds `inherit: true`.

## Binding kinds

Every entry of a `prompt`, `pre`, `post` or procedure list is a **binding**: a
mapping that names exactly one kind, plus an optional `when:`. A bare string
is refused, never guessed at.

| Kind       | Its value                                                                                               | `prompt` and procedures | `pre` | `post`                   |
| ---------- | ------------------------------------------------------------------------------------------------------- | ----------------------- | ----- | ------------------------ |
| `blob`     | text, used as written; an empty `blob` says nothing                                                     | yes                     | no    | no                       |
| `file`     | a path to a text file, read from the folder of the file that declares it, and never outside that folder | yes                     | no    | no                       |
| `generate` | a shell command whose output is the text                                                                | yes                     | no    | no                       |
| `skill`    | a skill name (`plugin:skill` is allowed); prints "Invoke the … skill."                                  | yes                     | no    | yes: reported, never run |
| `command`  | a shell command                                                                                         | no: use `generate`      | yes   | yes                      |

For `.tcw/tcw-config.yaml` and `.tcw/tcw-config.local.yaml`, "the folder of
the file that declares it" is the project's folder, not `.tcw/`, so
`file: .tcw/prompts/lifecycle/planning-rules.md` names a file from the
project's root. TCW recommends keeping the files a project binds in
`.tcw/prompts/` and the scripts it runs in `.tcw/hooks/`; the guide's
[Keeping your own files in `.tcw/`](../../../docs/guide/configuration.md#keeping-your-own-files-in-tcw)
says why, and that it is advice, not a rule.

A `skill` is refused in a `pre` list: TCW cannot run a skill, so a check that
is only reported would always pass. A `skill:` value is checked for its shape
(no spaces or path separators), never for whether the skill is installed.

TCW's own text is written by TCW itself, and `tcw project config` displays it as
a built-in entry. A file never writes that entry; it writes `inherit: true`.

### Conditions: `when:`

A binding with `when:` applies only to some items:

```yaml
- file: .tcw/prompts/lifecycle/spec-bug.md
  when: { tags: [bug], not-tags: [docs] }
```

It applies to an item that carries any of the `tags` and none of the
`not-tags`. Both are lists, and tags are read in lower case. One string
holding several tags (`"cli,docs"`) is reported, since it could never match.
When no item is named, a `when:` that lists `tags` never matches.

### Keeping the layer below: `inherit: true`

A `prompt`, `pre` or `post` list, and a procedure's list, starts from what the
layer below set: TCW's own text, for `.tcw/tcw-config.yaml` (TCW has no `pre`
or `post` entries of its own, so below those lists there is nothing), and the
team's list, for a personal file. A list that is written replaces it. The entry
`- inherit: true` keeps it, at that position. A list holds at most one such
entry, the entry has no other key, and it is accepted only in those lists, in
`work.tags` and in a [choice's list](#workchoices). The
same entry written twice in one list is reported.

## How hooks run

A **hook** is a `command` binding in a `pre` or `post` list. `tcw work advance`
runs them when it moves an item:

1. TCW's own checks for the target stage run first: the ledger check on any
   move into the stage after `implement` (`review`, or the next stage turned
   on) or past it from an earlier stage, and the completion check on the move into `completed`.
2. Then the target stage's `pre` hooks run, in order. Only the target's run,
   never those of a stage the move skips. The first one that fails (exits
   with any code but 0) refuses the move, with exit code 3. A forced move
   (`--force` with `--reason`) runs every check and moves anyway, recording
   what failed in the trace comment.
3. The item moves.
4. The target stage's `post` hooks run, in order. A `skill` binding is
   printed for the agent to act on. The first `command` that fails stops the
   rest; the move stands, the failure names the file that declared the hook,
   and `advance` exits with code 6.

**`pre` hooks must be safe to run again for the same move.**
`tcw work advance --dry-run` runs them, and in Jira mode the Jira workflow can
still refuse a move after they have run, so the next attempt runs them again.

Adopting a Jira ticket with `tcw work tickets adopt` runs the `request`
stage's `post` hooks, and no `pre` hooks. Creating an item with
`tcw work new` runs no hooks.

Each hook runs through the shell, from the project's root folder, with no
input, and anything it prints goes to TCW's standard error. The shell is
`sh`: `/bin/sh` on macOS and Linux, and on Windows
the `sh` that Git for Windows installs (cmd only where there is none, and
TCW then prints a warning that says so), so
write hooks for `sh` on every system. Under that `sh` on Windows, `$PWD`
reads `/c/…` or `C:/…`, while the `TCW_*` variables hold `C:\…`; each form
works there. Write a Windows path in a hook with `/`: a `\\` reaches a
program as `\`. A hook gets these environment variables:

| Variable           | Value                                                                                      |
| ------------------ | ------------------------------------------------------------------------------------------ |
| `TCW_SLUG`         | the item's full identifier, such as `my-app.work/2026-10-01-add-login`                     |
| `TCW_STAGE`        | the stage the item is moving into                                                          |
| `TCW_FROM_STAGE`   | the stage it is moving from (empty when it had none)                                       |
| `TCW_ITEM_PATH`    | the item's folder                                                                          |
| `TCW_PROJECT_ROOT` | the project's root folder                                                                  |
| `TCW_CONFIG_DIR`   | the folder of the file that declared the hook, so a personal hook can reach its own script |
| `TCW_FORCED`       | `1`, on a forced move only                                                                 |
| `TCW_REASON`       | the `--reason` text, on a forced move only                                                 |

`TCW_SLUG` keeps the name slug, a nickname for the full identifier. For a hook
declared in `.tcw/tcw-config.yaml`, `.tcw/tcw-config.local.yaml` or an
override variable, `TCW_CONFIG_DIR` is the project's folder; for one in the
user-wide file, that file's folder.

A hook that runs longer than `work.hooks.timeout` is stopped and counts as
failed.

## What a `generate:` binding gets

A `generate:` binding runs its command through the same shell as a hook,
from the project's root folder, when the text is composed. What it prints on
standard output becomes the text. It gets:

- `TCW_STAGE` (the stage whose prompt is being composed; absent for a
  procedure), and, when an item is named, `TCW_SLUG`, `TCW_ITEM_PATH`;
  always `TCW_PROJECT_ROOT` and `TCW_CONFIG_DIR`. `TCW_FROM_STAGE`,
  `TCW_FORCED` and `TCW_REASON` are absent: nothing is moving.
- Four more variables, so a short script needs no JSON reader:
  `TCW_HOOK_ROLE` (`prompt` or `procedure`), `TCW_HOOK_KIND` (`generate`),
  `TCW_HOOK_ID` (the stage or procedure name), `TCW_HOOK_PHASE` (`prompt`) and
  `TCW_HOOK_AXIS` (`work`, `capabilities` or `taxonomy`).
- On standard input, one JSON object:

    ```json
    {
        "schema": 2,
        "item": {
            "full-id": "my-app.work/2026-10-01-add-login",
            "owner": "my-app",
            "title": "Add login",
            "...": "..."
        },
        "request": "the item's request text",
        "hook": {
            "role": "prompt",
            "kind": "generate",
            "id": "spec",
            "phase": "prompt",
            "body_truncated": false,
            "axis": "work"
        }
    }
    ```

    `item` is the item's record, as `tcw work show --json` prints it under `item`
    (`full-id`, `owner`, `title`, `stage`, `created`, `priority`, `effort`,
    `complexity`, `tags`, `assignee`, `parent`, `blocked-by`, `blocks`,
    `children`, `path`, `untracked`, `key`), or `null` with no item. `key` is the
    item's ticket key in Jira mode, and `null` otherwise. `full-id` is the item's
    full identifier, and `owner` the ID of the project that owns it;
    `parent`, `blocked-by`, `blocks` and `children` hold full identifiers too.
    `request` is the item's request, cut to 64 KiB, in which case
    `body_truncated` is `true`, or `null`. `axis` is the same as
    `TCW_HOOK_AXIS`.

A script that runs longer than `work.hooks.timeout`, or prints more than
`work.hooks.output-cap` bytes, is stopped, and nothing it printed is used. A
script that exits with any code but 0 has its output thrown away too. In each
case the whole prompt or procedure fails with a message naming the script,
rather than being printed without that part.

A script is also stopped, together with anything it started, when `tcw`
itself is stopped while it waits on the script, by Ctrl-C or by SIGTERM
(`kill <pid>`, or a harness or job runner that times `tcw` out). `tcw` then
ends as it would have without the script: by the same signal, so a shell
shows status 130 or 143.

## The request in a prompt: `{{tcw:request}}…{{/tcw:request}}`

Text from any binding may hold the pair `{{tcw:request}}…{{/tcw:request}}`.
When the text is composed for an item, the whole span is replaced by the
item's request. When the item has no request, or no item is named, the span
is replaced by the text between the two markers, so that text is the
fallback:

```yaml
- blob: "The request: {{tcw:request}}(none was given){{/tcw:request}}"
```

An opening marker with no closing one is left as written.

## Hook limits

### `work.hooks.timeout`

Shared: personal configuration cannot set it.

How many seconds a hook or a `generate:` script may run before it is stopped:
a positive number, 300 by default.

### `work.hooks.output-cap`

Shared: personal configuration cannot set it.

The most a `generate:` script may print, in bytes: a positive whole number,
65536 (64 KiB) by default. It is separate from the 64 KiB limit on the
request the script receives.

```yaml
work:
    hooks:
        timeout: 120
        output-cap: 32768
```

## Procedures

### `work.procedures.*`

Overridable: personal configuration may set it.

Some of TCW's instructions are not stages: they are **procedures**, printed
by `tcw work procedure <id>`. Their ids are `unattended-work`,
`triage-issues`, `documentation-sync`, `create-work`, `audit-backlog`,
`search` and `pause-work`. A project cannot add its own.

Each id holds a list of text bindings, composed exactly as a stage's
`prompt` is: TCW's own text is the starting value, a written list replaces
it, and `inherit: true` keeps it.

```yaml
work:
    procedures:
        documentation-sync:
            - inherit: true
            - blob: Also update docs/guide/ when a command's options change.
        search:
            - file: .tcw/prompts/procedures/search.md
```

An empty list makes the procedure print nothing. An unknown id is reported,
and so is an id TCW has removed, with where its text went. Check the result
with `tcw work procedure <id>`, or `tcw work procedure <id> --no-exec` to see
which bindings would be used without running any.

A `generate:` binding in a procedure's list sees `TCW_HOOK_ROLE=procedure`,
`TCW_HOOK_ID=<id>` and `TCW_HOOK_AXIS=work`, and the same `axis` in its
payload's `hook` object, so one script can serve the lists below as well.

### `capabilities.procedures.*`

Overridable: personal configuration may set it.

The instructions for writing one capability record, printed by
`tcw capabilities procedure create` and read by the `capabilities-create`
skill. The only id is `create`. Its list takes the same bindings as a work
procedure's, layered the same way, except `when:`, which is refused: the
command takes no work item, so a condition could never match. A `generate:`
script sees `TCW_HOOK_AXIS=capabilities`.

```yaml
capabilities:
    procedures:
        create:
            - inherit: true
            - file: .tcw/prompts/procedures/create-capability.md
```

The text is the project's own: a parent's list never reaches a child. An
agent writing a record in another project reads that project's text, with
`tcw -C <folder> capabilities procedure create`. The rules that protect the
records stay in the skill whatever the text says.

### `taxonomy.procedures.*`

Overridable: personal configuration may set it.

The same for writing one taxonomy term: printed by
`tcw taxonomy procedure create`, read by the `taxonomy-create` skill, with
`create` as the only id, `when:` refused, and `TCW_HOOK_AXIS=taxonomy` for a
`generate:` script.

```yaml
taxonomy:
    procedures:
        create:
            - file: .tcw/prompts/procedures/create-term.md
```

## Choices

### `work.choices.*`

Shared: only `.tcw/tcw-config.yaml` may set it.

The options of a **choice**, a question TCW has an agent ask the user, printed
by `tcw work choice <choice>`. There are three choices: `pick-items`,
`run-stages` and `settle-audit`. A project cannot add its own, and cannot change
a question.

```yaml
work:
    choices:
        settle-audit:
            - inherit: true
            - id: keep
              label: Look at it next month
              description: Nothing changes now, and the next audit reports it again.
              instruction: Leave this item unchanged. Add a comment that the audit was put off.
```

Each entry is one option, with exactly these four keys, all required and all
text. The space around a value is left out.

| Key           | Its value                                                                                         |
| ------------- | ------------------------------------------------------------------------------------------------- |
| `id`          | lowercase letters and digits joined by single hyphens; used once in the list                      |
| `label`       | what the user picks: one line of at most 40 characters                                            |
| `description` | what picking it means: one line of at most 200 characters                                         |
| `instruction` | what the agent does then: at most 2,000 characters, on as many lines as it needs                   |

- **The default** is TCW's own options, which `tcw work choice <choice>` prints. A
  list that is written replaces them.
- **`- inherit: true`** keeps TCW's options, at that place in the list. An option
  whose `id` is that of one of TCW's then replaces that one where it stood, wherever
  it is written in the list.
- **An empty list** turns the choice off. The command then prints no options, and
  says to ask in the agent's own words.
- **An option runs nothing.** `command`, `file`, `generate`, `skill`, `blob` and
  `when` are refused with "an option is text". An instruction may name a command
  in words, and the agent runs it as it would any other.

Every mistake is an error that names the choice and the option's place in the
list, such as `work.choices.settle-audit[1]`, and stops every command that reads
the configuration. An older TCW, 4.4.2 included, does not know the key and
refuses a project that sets it.

When a user asks for an option, write its `instruction` so that an agent that knows
nothing of the request can follow it, and show the user the result of
`tcw work choice <choice>`.
