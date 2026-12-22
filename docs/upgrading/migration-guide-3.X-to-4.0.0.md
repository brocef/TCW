# Migrating from TCW 3.x to 4.0.0

This guide moves a project, or a family of related projects, from TCW 3.x to
TCW 4.0. It is written for a person and for an AI agent acting for one: the
steps are in order, and every command is written out.

TCW 4.0 does most of the work itself. One command, `tcw migrate`, converts a
3.x project's files to the 4.0 format and, when the project's work is kept in
Jira, converts its tickets. This guide says what to do before you run it, how
to run it, how to read what it prints, and what replaces each command, flag,
setting and file that 3.x had and 4.0 does not.

TCW 4.0 changes how projects are laid out and how they relate to each other:
where configuration lives, how one project finds and inherits from another, how
every object is named, and which project may change an object. It does not
change the work lifecycle, or what Jira mode asks of a Jira project. The
stages, what is checked at each move, and `tcw work advance` work as in 3.x;
the stage prompts and the checks change only where they name 4.0's commands and
identifiers (the plan prompt's step for splitting an item, for example, uses
`--parent`, which now puts a part's folder inside its epic's, and `tcw -C`).
Jira mode still needs the TCW Project and TCW Item
fields, one configured issue type for the project's items (a part made under
another item takes the child type Jira's hierarchy gives it, as in 3.x), and
its own status for every stage that is turned on. Work items change where the
new layout reaches them: their names (full identifiers, below), their state
file, the entries of their `capabilities.yaml`, and folders nested inside a
parent's. A parent or blocker that Jira cannot link, such as an epic kept in
files or one on another Jira site, is recorded in the item's state file instead
of being refused. The work commands that 4.0 removes or replaces are listed in
"What each 3.x name becomes". An overhaul of the work system is planned for TCW
5.0.

A **migration**, in this guide and in TCW, means converting a project's files
to a newer format. Every file TCW 4.0 writes starts with a `tcw-version` line
saying the version it was made or last migrated with; a file with no such line
is a 3.x file, and TCW 4.0 reads only 4.0 files.

## Before you start

1. **Check that the project is a 3.x project.** TCW 4.0 migrates 3.x projects
   only. A project still in 2.x form first follows the
   [2.8 to 3.0.0 guide](migration-guide-2.8-to-3.0.0.md) with a 3.x `tcw`, and
   then this one. A 3.x project has its configuration file, `tcw-config.yaml`,
   at its root and no `.tcw/tcw-config.yaml`. After a run of `tcw migrate`
   that stopped, a `.tcw/` folder holding its progress record may already be
   there: the project is still 3.x until the run finishes.
2. **Commit the project, or back it up.** `tcw migrate` rewrites, moves and
   deletes files. Inside git, a commit made just before the run is your way
   back. A folder that is not in git has no way back unless you copy it first.

    To try the migration on a copy before the real run, make the copy with
    `git clone`, or by copying the folders, keeping each repository in the
    same place inside the others as it is now (a child project's repository
    inside the planning workspace's folder, say). In such a copy a relative
    store path, such as `work.path: ../docs/app/work`, is read from the copy's
    own folders, so the run changes only the copy. A copy made with
    `git worktree add` works too, with the worktrees made one inside another
    in the same way (a child repository's worktree placed inside the
    workspace's worktree): a relative store path that leaves the child's
    worktree is read as written when it lands in a checkout of the repository
    the store declares in `repository`, or of any repository when it declares
    none, so the run changes only the copy. A checkout's remote names the
    declared repository in any of its usual forms: `https://` or `git@`, an
    SSH host alias for the same owner and name, or a URL that a
    `url.<base>.insteadOf` rule in git's configuration rewrites. When the path
    lands on a checkout none of whose remotes names it, one with no remote
    included, the run's summary says so, naming both folders: add or correct
    that checkout's remote and run again. A worktree made anywhere else has
    no such folder where the path leads, so the store is read beside its main
    checkout, as TCW 3 read it, and converted there. If a run would change
    files in another checkout of a repository the copy sits in, such as the
    main checkout the copy's worktrees were made from (when the store declares
    a repository the copy's checkout does not have as a remote, say), it
    refuses with blocker **B19**, naming that folder, and writes nothing. A
    single worktree whose stores are all inside it migrates in place.

3. **Upgrade together with everyone who works on the project.** TCW 4.0 reads
   only 4.0 files and refuses a 3.x project it reaches, and TCW 3.x cannot read
   a migrated project. So everyone working on the project, and every agent,
   upgrades both the `tcw` command and the TCW plugin at the same time, and the
   project is migrated once, by one person, who then shares the result.
4. **Install TCW 4.0.** The command is installed from PyPI, the Python package
   index, as `tcw-cli`:

    ```sh
    pipx upgrade tcw-cli
    ```

    or, where it is not installed yet, `pipx install tcw-cli`. The plugin is
    updated the way it was installed (the [README's Installation](../../README.md#installation)
    section has the commands for Claude Code, Codex and Pi); in Claude Code the
    plugin then installs the matching `tcw` at the start of the next session.
    `tcw --version` prints `tcw 4.0.0`, or a later version, once it is in
    place. When it still prints a 3.x version, the computer has a second
    install that comes first on `PATH`, the list of folders a command is looked
    for in. `which -a tcw` (`where.exe tcw` on Windows) lists every one, the one
    that runs first. Remove the old one with the tool that installed it, such
    as `python3 -m pip uninstall tcw-cli` for that Python, or put pipx's folder
    before it on `PATH`. When only one is listed, both installs use the same
    folder, as pip and pipx can on Linux, and the old one kept its place there:
    remove it, then run `pipx reinstall tcw-cli`, which puts the new one there.

5. **Have the Jira credentials at hand, or plan to convert the tickets later.**
   A project whose work is kept in Jira has its tickets converted too, which
   needs the Jira credentials the project names. Without them, run with
   `--no-jira` (below) and convert the tickets later.
6. **Hold automation back until the project is migrated.** Continuous
   integration (CI) jobs and other scripts that install `tcw-cli` without a
   version limit get 4.0 as soon as it is published, and then fail on a project
   that is still 3.x. Limit them below 4 until the project is migrated, for
   example:

    ```sh
    pipx install 'tcw-cli<4'
    ```

    and raise the limit in the same change that commits the migrated project.

## Migrating one project

**If the project has parents or children, read
[Migrating related projects](#migrating-related-projects) before you run
anything:** the order matters there. A project with no related projects needs
only this section.

### 1. See what would change: `tcw migrate --dry-run`

Run this from the project's folder:

```sh
tcw migrate --dry-run
```

It lists every file and ticket the migration would change and changes nothing:
no file, no folder, no ticket. Everything it prints goes to standard error.
For a small 3.x project it prints, for example:

```text
would write .tcw/tcw-migration.yaml: C10
would write .tcw/.gitignore: C1
would write docs/taxonomy/invoice/tcw-taxonomy.yaml: C9
would delete docs/taxonomy/invoice/meta.yaml: C9
would write docs/capabilities/pay-an-invoice/tcw-capability.yaml: C9, C10
would delete docs/capabilities/pay-an-invoice/meta.yaml: C9
would write docs/work/2026-10-24-add-export/tcw-work-item.yaml: C9
would delete docs/work/2026-10-24-add-export/item.yaml: C9
would write .tcw/tcw-config.yaml: C1
would delete tcw-config.yaml: C1
needs attention:
  A4 .gitignore:1: /tcw-config.local.yaml now ignores nothing: the personal file is .tcw/tcw-config.local.yaml, which .tcw/.gitignore ignores
  A5 /home/me/.config/tcw/config.yaml:7: work.stages.spec.prompt[0].when.not_tags: TCW 4 refuses not_tags; write not-tags (this file is shared with any TCW 3.x on this machine, which needs not_tags, so tcw migrate leaves it)
reads differently in TCW 4:
  D5 tcw-config.yaml: work.tags: null now removes the value a parent project passes down
would change: 6 files written, 0 moved, 4 deleted; 0 tickets edited
tcw validate's findings on the converted project are known only after a real run
```

In a project whose work is kept in Jira, the dry run also reads Jira, to list
the tickets it would edit, so it needs the Jira credentials. Without them it
still lists the file changes, then prints the error and
`the tickets to edit could not be listed`, and exits 1.
`tcw migrate --dry-run --no-jira` shows the file changes alone and needs no
credentials.

### 2. Read what it prints

**The change lines** come first, one per change, each naming the file and the
conversion that makes it (`C1` to `C17`, the code TCW uses for each kind of
conversion):

- `write <path>: <codes>`: a file written, new or rewritten. A file the run
  writes twice, such as `.tcw/.gitignore`, is one line, at its first write,
  with the codes of both;
- `move <old> -> <new>: <codes>`: a file or folder moved;
- `delete <path>: <codes>`: a file deleted, once its 4.0 copy is written and
  read back;
- `edit <KEY>: C17 TCW Item: <old> -> <new>`: a Jira ticket whose `TCW Item`
  field is converted.

In a dry run each line starts with `would `. Then come up to three lists:

- `needs attention:` lines, `<An> <where>: <text>`. TCW 4.0 reads the project,
  but something should be fixed by hand; `tcw validate` would say the same.
  These do not stop the run.
- `reads differently in TCW 4:` lines, `<Dn> <where>: <text>`. Nothing is
  wrong, but the converted project behaves differently from the 3.x one here
  (for example, a value a parent now passes down). Read each one.
- `refused:` lines, `<Bn> <where>: <why>; <what to do>`. A **blocker**: something
  `tcw migrate` cannot convert without guessing. A run with any blocker
  refuses the whole migration and writes nothing. Each line says what to do; do
  it, in 3.x or by hand, and run `tcw migrate --dry-run` again. For example:

    ```text
    refused:
      B8 docs/capabilities/Pay an invoice: the id-part 'Pay an invoice' breaks the rule: letters, digits, '-' and '_', starting with a letter or digit, at most 128 characters; rename the folder by hand, then run 'tcw migrate' again
    ```

When the run is in a family, each related project still in 3.x form is an
A8 line under `needs attention:`, parents first, with the command that
migrates it.

Then comes the count of the changes (`would change: …` in a dry run,
`changed: …` after a real one), and after it a few lines with no code, in
this order, each only when it applies:

- `a comment is dropped from <file>: <comment>`, for a comment in the 3.x
  configuration on a part the conversion removes. A comment on an entry of
  `projects:` is kept, above the item under `parents:` or `children:` that
  the entry becomes, unless that list is there already and does not change;
- `a comment that stood above 'projects' stands above '<key>' now; check that
it still holds: <comment>`, for a comment directly above `projects:`, which
  goes with it to `parents:` or `children:`;
- `<axis>.extends: '<id>' is already inherited through parents`, for an
  `extends` naming a project the parent links already pass that axis down
  from (see item 6 of
  [Migrating related projects](#migrating-related-projects));
- `left in another repository: <folder>`, then each file the run changes
  there (item 4 of
  [Migrating related projects](#migrating-related-projects));
- in a dry run, `the files written in <folder> were not checked against git's
ignore rules: <git's message>`, when git cannot answer about a repository
  (see B18 below); a real run says it before its first step instead;
- with `--no-jira` in a project whose work is kept in Jira,
  `tickets not converted (--no-jira): …`;
- last, the lines about the check after the run. A dry run, which makes no
  check, ends with the first line below; a real run ends with the second
  when a related project is still in 3.x form, then the third when
  `--no-jira` left the work store out:

    ```text
    tcw validate's findings on the converted project are known only after a real run
    check after the run stopped: a related project is still TCW 3.x; run 'tcw validate' once it is migrated
    work store not checked after the run (--no-jira): run 'tcw validate' to check it
    ```

    The findings of the check itself are A12 lines, under `needs attention:`
    above the count.

Some of the reports need a word more:

- **A5** names `not_tags` in your user-wide file
  (`~/.config/tcw/config.yaml`, or `$XDG_CONFIG_HOME/tcw/config.yaml` where that
  variable is set). TCW 4.0 spells that key `not-tags`, but the user-wide file
  is shared with any TCW 3.x on the same machine, which needs `not_tags`, so
  `tcw migrate` reports it and leaves it as written. Change the line it names
  to `not-tags` once no TCW 3.x is used on that machine; until then
  `tcw validate` reports it as an error in every project.
- **A12**, after a real run, lists the findings `tcw validate` gives on the
  converted project that no other report of the run explains, such as a
  capability with no `Status`. They are not caused by a conversion, but not
  all of them are findings 3.x gave: some come from a check 4.0 makes and 3.x
  did not. For example, 3.x checked only an override's references, while 4.0
  checks the override combined with what it overrides, so an override 3.x
  accepted can be listed here as `Partial requires Gaps`. A dry run cannot
  list them.
- **A14** names an absolute or `~` path that your 3.x shared
  `tcw-config.yaml` held for everyone. TCW 4.0 allows such a path only in the
  personal file, so `tcw migrate` moves it to your
  `.tcw/tcw-manifest.local.yaml`, which is not shared. Everyone else who works
  in the project must add their own `.tcw/tcw-manifest.local.yaml` entry for
  the project it names; their own `tcw migrate` cannot do it for them.
  It also names the folder of a project that only a reference names, when the
  shared entry for it could not be written.
- **B10** is a reference 3.x gave no single owner, including a
  `capabilities.yaml` entry 3.x could not route: one in a project that keeps no
  capabilities ledger, naming no child project. It is also an entry under
  `taxonomy:` in an item's `capabilities.yaml` that starts with the ID of a
  child project this project lists, such as `b/turn`, when `b` is also a
  folder of this project's taxonomy or of one it inherits, and the whole path
  is not a term there: it could mean either. The line names the projects
  that have the folder and offers a full identifier for each meaning, such
  as `'b.taxonomy/turn' or 'a.taxonomy/b/turn'`. Fix the entry by hand.
  Last, it is a reference such as `wide/till` when a project you extend has a
  term folder `wide`, and a project `wide` with the term `till` is further up,
  above one that is already on TCW 4. That one's file no longer says whether
  it extended `wide`, so the run cannot know which term 3.x read. Write the
  project in front: `hub/wide/till`, or `wide.taxonomy/till`.
- **B18** names the files the run would write that git would ignore, on one
  line for each rule that ignores any, and that rule, as
  `<file>:<line>:<pattern>`. A file is named only when what it comes from is
  tracked by git: for a file moved, the file
  itself; for a file converted or replaced, the file it is converted from or
  replaces; for a new file in the project's folder or its `.tcw/`, such as
  `.tcw/.gitignore`, the project's 3.x configuration file (the root
  `tcw-config.yaml`, or `.tcw/tcw-config.yaml` where the 3.x text is kept
  there); and for a new file anywhere else, such as the empty
  `description.md` written in a store object's folder, the files already in
  that folder, among them the object's 3.x state file; where the folder holds
  only subfolders, the files anywhere below it; and where there is no file
  below it at all, the project's 3.x configuration file. The commonest cause is
  a root `.gitignore` that ignores everything and then re-includes, with `!`
  lines, only what is tracked: under it all of `.tcw/` would be ignored
  while the tracked `tcw-config.yaml` is deleted, so committing what git
  shows would remove the project's configuration. Add the lines the blocker
  names after that rule, in the order given, and run again:

    ```text
    refused:
      B18 .tcw/.gitignore and .tcw/tcw-config.yaml: git would ignore them, by .gitignore:1:/*, so committing what git shows would leave them out; add the line '!/.tcw/' after that line of .gitignore, then run 'tcw migrate' again
    ```

    A file can be re-included only once every folder above it is, so the lines
    re-include each folder the rule ignores first, then the file if the rule
    still ignores it. A rule of `/*` matches only what is at the top, so
    `!/.tcw/` is enough; a rule of `*` matches at every depth, so it is
    `!/.tcw/` and then `!/.tcw/tcw-config.yaml`. A rule outside a
    `.gitignore`, such as one in `.git/info/exclude` or your own user-wide
    ignore file, is named without a line to add. A file that comes only from
    files git does not track, such as a `.DS_Store` or a `.log` moved with its
    folder, was never committed, so it is not named; neither is anything in a
    project that keeps its TCW files out of git on purpose, its configuration
    and its stores alike, nor a new file in a store the project keeps out of
    git while its configuration is tracked. The personal files
    `.tcw/.gitignore` ignores on purpose are never named, and a project
    outside git is not checked. When git cannot answer about a repository,
    the run says so, naming the repository's folder and giving git's message:
    a real run before it writes anything, a dry run among the lines after the
    count. A run refused for another reason, or one Jira fails while it is
    planned, says so too, before the refusal or the error. Nothing in that
    repository is named.

- **B19** names a folder the run would change files in that is another
  checkout of a repository the project sits in, such as the main checkout a
  linked worktree was made from (see step 2 of
  [Before you start](#before-you-start)). Run `tcw migrate` in that folder
  itself, or in a copy made by cloning or copying.
- **B20** names a related project that the manifests of two
  already-migrated projects place in two different folders, each holding a
  copy of it, where neither is the manifest of the project that names it.
  Which copy TCW 4 then uses depends on the order it happens to read those
  projects in, so the run does not guess. The line names both folders and
  both manifests; add an entry for the project to the `.tcw/tcw-manifest.yaml`
  of the folder the line names (or remove one of the two entries), and run
  `tcw migrate` again. It also names one that such a manifest places in one
  folder while the search, from the project that names it, finds it in
  another: TCW 4 refuses to choose, and the same entry settles it.
- **B21** names a migration record, `.tcw/tcw-migration.yaml`, that this TCW
  cannot read: a newer TCW wrote it, or the file is damaged, such as one
  that holds a section twice after a merge. The record is
  this project's, when the run has something to add to it, or that of a
  project this one extends, when this project overrides or names one of that
  project's capabilities. Nothing is written over it, since nothing else
  keeps the old capability ids it holds. Upgrade TCW, or repair the file or
  restore it from version control, as the line says.
- **D8** says that, once converted, no order of the family's projects keeps
  every project's own order of parents. The **load order** is the order a
  project's parents are read in, a later one winning over an earlier one (the
  [Related projects guide](../guide/multi-repo.md#the-load-order) explains it);
  the order of each `parents:` list sets it. TCW 4.0 then uses another order
  and `tcw validate` warns, in this project and every project below it.
  When a converted `parents:` list would warn, `tcw migrate` tries moving
  each parent before the first earlier parent that inherits it (such as an
  upstream listed after a parent that itself names that upstream, when both
  pass it on; one that passes nothing causes no conflict), and
  writes that order only when, for each of taxonomy, capabilities and
  configuration, the projects that pass it on are loaded in exactly the
  depth-first order TCW 4.0 would use for the list as written, for this
  project and for every project below it that is on this machine.
  It never changes a value there: when the moved order would load those
  projects in another order for any of them, the list is written as
  converted and D8 is reported. A project below it that is not on this
  machine is not checked, so run `tcw validate` in it once it is migrated.
  D8 is also left for
  parents whose own lists disagree, such as `x` listing `a` before `b` and
  `y` listing `b` before `a`, both parents of `app`:

    ```text
    reads differently in TCW 4:
      D8 tcw-config.yaml: load order: no order keeps every project's own order of parents (at 'app': 'a', 'b' cannot be placed); using depth-first order a, b, x, y, app; the order of each project's parents: list sets the load order, and listing the parents of 'y' as a, b instead gives an order that keeps every other project's own order; to choose a configuration value yourself, set the value in 'app' itself, which loads last and wins
    ```

    Reorder the `parents:` list it names once that project is migrated, or set
    the value you want in the project itself; `tcw validate` then gives no
    load-order warning.

### 3. Run it: `tcw migrate`

```sh
tcw migrate
```

It prints the same lines without `would `, and ends with
`changed: <n> files written, <n> moved, <n> deleted; <n> tickets edited`
(`file` and `ticket` when the count is 1).
Running it again on a finished project prints `nothing to migrate`, changes
nothing and exits 0. In a project whose work is kept in Jira, a run that finds
nothing left in the files ends otherwise when it does not check the tickets:
with `--no-jira` it prints
`nothing to migrate in the files; tickets not checked (--no-jira)` and exits 0;
when Jira fails, it prints the error and
`nothing to migrate in the files; the tickets could not be checked`, and exits
with Jira's code ([Exit codes](#exit-codes)).

Then run `tcw validate`. It should end `0 errors, 0 warnings, 0 unresolved`;
each finding it gives says what to fix. A `README.md` directly in a store's
root or in a folder that only groups objects, as a 3.x ledger may keep, is no
finding; any other file there is a warning. Read every changed file
(`git status` and `git diff` inside git), then commit the project, CI's
version limit raised in the same change (step 6 of
[Before you start](#before-you-start)). TCW writes its files in its own
YAML style, two spaces to an indent, so a formatter or linter that checks
the project's YAML, such as `prettier --check`, may now fail on the new
`.tcw/tcw-manifest.yaml` and `.tcw/tcw-migration.yaml`: leave `.tcw/` out of
its checks, as a 3.x project left out its root `tcw-config.yaml`.

In a project whose work is kept in Jira, `tcw validate` without `--remote`,
and the check `tcw migrate` runs after a real run, do not check the terms
and capabilities each item's `capabilities.yaml` declares, because an item's
stage is kept in Jira and the check needs it. Once the tickets are converted
(below), run `tcw validate --remote`: it checks those files for each item
not yet `completed` or `discarded`, except an item whose ticket is at a
status no stage uses. An entry naming a term or capability
that is not made yet is not reported then; it is reported when the item
moves past implementation. See
[Linking and validation](../guide/linking-and-validation.md).

`tcw migrate` does not check git and commits nothing. It runs whether or not
the working tree has changes, and leaves committing to you.

**What it writes**, besides the converted files:

- **`.tcw/tcw-migration.yaml`**, the migration record, written only when
  there is something to record. It holds what the migration removed that has
  no 4.0 place of its own: every 3.x capability id with the capability's path
  now, every override it moved, and every removed value. A project with no
  capabilities, no overrides and no removed values gets no record. Commit it
  when it is written. Only `tcw migrate` reads it: a project that reads this one
  as a parent uses it when it migrates later, to find what this one's 3.x
  names became. Keep it through TCW 4.x. A library that other projects read
  must keep it; a project whose every reader has migrated may delete it.
- **`.tcw/tcw-migration-progress.yaml`**, the progress record, only while a
  run is unfinished (below).

### Jira: `--no-jira`, and converting the tickets last

For a project whose work is kept in Jira, `tcw migrate` also edits each of the
project's tickets whose `TCW Item` field holds a 3.x value, writing the 4.0
value (the item's full identifier, below), and changes no other field: status,
links, comments and labels stay as they were. The Jira settings it uses are
the project's own `work.jira`, in its 3.x or 4.0 files, never a parent's; a
problem elsewhere in the configuration does not stop the ticket conversion.

**Converting the tickets is not local to a copy.** Running `tcw migrate`
without `--no-jira` from any copy of the project rewrites the shared tickets,
which every 3.x user of that Jira project then stops seeing, so convert the
tickets only when everyone sharing that Jira project upgrades together.

**`--no-jira` converts the files only.** It never builds a Jira client, so it
needs no credentials and cannot reach Jira, whatever the configuration says.
It is the way to keep a run off a live board, and to convert the files when
Jira cannot be reached:

```sh
tcw migrate --no-jira
```

Its summary says what it left, for example:

```text
tickets not converted (--no-jira): the TCW Item of every ticket of Jira project APP whose TCW Project is 'app' and that holds a 3.x value; run 'tcw migrate' to convert them
work store not checked after the run (--no-jira): run 'tcw validate' to check it
```

A later `tcw migrate`, without the flag, finds the files already converted and
converts only the tickets. **Until it does, the board looks emptier than it
is:** 4.0's `tcw work list` leaves out every ticket that still holds a 3.x
value, with one warning naming their keys and `tcw migrate`.

A dry run, with or without `--no-jira`, cannot edit a ticket: without the flag
it searches Jira to list the tickets it would edit, through a connection that
can only read.

**A run whose Jira step fails while it is planning writes nothing.** It lists
the local changes it would have made, the Jira error, and

```text
nothing was written; 'tcw migrate --no-jira' converts the files without Jira
```

**The way back.** The commit or copy of step 2 of
[Before you start](#before-you-start) brings the files back at any time, but
restoring it is not enough on its own: a run also adds files that the commit
does not know about, and they must be removed as well. The run adds the
`.tcw/` folder, holding `.tcw/tcw-config.yaml`, `.tcw/.gitignore`,
`.tcw/tcw-migration.yaml` and whatever else the run wrote there, and a state
file in the folder of each taxonomy entry, capability and work item
(`tcw-taxonomy.yaml`, `tcw-capability.yaml`, `tcw-work-item.yaml`). It also moves the personal file
`tcw-config.local.yaml` into `.tcw/` and adds a `tcw-version` line to it;
that file is never committed, so no commit brings it back. In git, from the
project's folder, with nothing uncommitted before the run:

```sh
mv .tcw/tcw-config.local.yaml tcw-config.local.yaml   # only if you have a personal file
rm -rf .tcw
git restore --staged --worktree -- .
git clean -fd
```

Then delete the `tcw-version` line from `tcw-config.local.yaml`, which 3.x
refuses in a personal file. `git clean -fd` deletes every file git does not
track, including any you made yourself since the commit, so run
`git clean -nd` first to see the list. For a folder you copied instead,
delete the folder and put the copy in its place; copying the copy over it
leaves the added files. Either way, 3.x `tcw validate` then reads the project
as before. None of this brings the tickets back: once a run has converted
them, no command puts a ticket's 3.x `TCW Item` back. So a project whose work
is kept in Jira migrates in this order:

1. `tcw migrate --no-jira`;
2. `tcw validate`, and read the changes;
3. `tcw migrate`, which now converts only the tickets;
4. `tcw validate --remote`, which also checks what each item's
   `capabilities.yaml` declares.

### Exit codes

| Exit | Meaning                                                                                                                                                                                           |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0    | finished, or nothing to migrate; with `--no-jira`, the files finished and Jira not contacted; for `--dry-run`, a plan with no blocker                                                             |
| 1    | a step failed partway (run it again, below); or Jira refused the credentials, they are not set, or Jira gave another error that is not "cannot be reached"; or there is no project in this folder |
| 2    | an argument was given (`tcw migrate` takes none)                                                                                                                                                  |
| 3    | refused: one or more blockers; nothing was written                                                                                                                                                |
| 5    | Jira could not be reached, or limited requests                                                                                                                                                    |

A Jira failure keeps the code every TCW command gives it: 5 when Jira cannot be
reached or limits requests, 1 when the credentials are missing or refused.

### When a run stops partway

A run can stop partway: a refused permission, a full disk, an interrupted
command. **It is finished by running `tcw migrate` again**, which never
repeats a change it already made. A stopped run says what it did, what it did
not do, and ends:

```text
run 'tcw migrate' again to finish
do not save these files in version control until 'tcw migrate' finishes
```

While a run is unfinished, the project holds a **progress record**,
`.tcw/tcw-migration-progress.yaml`: every step the run planned, so that the
next run finishes the plan instead of working it out again from half-converted
files. It holds personal values, so it is never committed; inside git,
`.tcw/.gitignore` ignores it. The run that finishes deletes it. Do not commit
the project while it is there. While it is there, `tcw validate` reports it as
an error, `an unfinished 'tcw migrate': run 'tcw migrate' again in this project
to finish it`, and leaves out its warning about the 3.x `tcw-config.yaml` still
at the root, which the run that finishes deletes. When a file was changed after
the run stopped, so that running again would be refused (below), the error
says so instead, `an unfinished 'tcw migrate' whose progress record does not
match the project:`, followed by the file and the same advice `tcw migrate`
gives, word for word.

- **Finish with the same TCW, or a later one.** A progress record a newer TCW
  wrote stops an older one with blocker **B17**, and nothing is written:
  upgrade TCW, and run `tcw migrate` again.
- **Do not delete the progress record** while a run is unfinished. If it is
  deleted, first copy the whole project folder, including files version
  control does not track, outside it, so that nothing changed since the run
  stopped is lost; then restore the project from the commit or backup of step
  2 of [Before you start](#before-you-start), run `tcw migrate` again, and
  re-apply your later changes by editing the files the migration made.
- **Do not edit the files between a stopped run and its re-run.** A file the
  run still has to read, rewrite, move or delete that was changed meanwhile
  stops the re-run with blocker **B17**, naming the file; nothing is written.
  The advice that follows keeps your change, and is safe to follow word for
  word:
    1. Copy the changed file outside the project first, keeping its path within
       the project (for example under a folder beside the project), and keep
       every copy until the migration and your re-applied changes are finished.
       If you deleted the file, note that you did.
    2. Put back what the progress record expects there, which the message
       names: the file as it was before the first run, from the commit or copy
       of step 2 of [Before you start](#before-you-start); no file at all, when
       the run created it; the moved files as they were before the run, when the
       run had already moved them; or, for a file the run wrote that it cannot
       write again (one written before the progress record, or one whose 3.x
       file the run has since deleted), the text the record holds for that
       write. The record keeps that text as a YAML string, which is easy to
       copy out wrong by hand, so the message gives a one-line command that
       writes the file back exactly. It names the Python tcw itself runs
       under, which has PyYAML (a plain `python3` usually does not), and is
       quoted for a POSIX shell: run it from the project folder. On Windows,
       copy the text out of the record by hand instead.
    3. Run `tcw migrate` again.
    4. Re-apply your change by editing the file the migration made, never by
       copying your kept copy over it: when step 2 put back a file as it was
       before the first run, that copy is in the 3.x format, and in every case
       the migration may have changed the file since. If your change was
       deleting a file, delete the file the migration made from it; when the
       message says the folder a move goes to does not exist either and your
       change was deleting it, delete it once the run finishes.

    Restoring the whole project or deleting the progress record would lose every
    change made since the run stopped, so the advice does that only as a last
    resort, and then first tells you to copy the whole project folder, including
    files version control does not track, outside it; the same goes for a
    progress record `tcw migrate` cannot read. The record holds only digests of
    the files the run read, not their contents: if the advice needs a file as it
    was before the run and no commit or copy holds it, it says to stop, and
    running `tcw migrate` again will not bring it back. What is left then is to
    finish the remaining steps by hand, from `tcw validate`'s findings.

- **A store with a mount point inside it.** `tcw migrate` moves folders by
  renaming them, and does not copy across two filesystems. A move between two
  filesystems stops the run with
  `<old> and <new> are on different filesystems; tcw migrate does not copy across them: move it by hand, keeping its contents, then run 'tcw migrate' again`.
  Do that; the next run finds the move done and carries on.
- **A stopped run, run again while Jira cannot be reached**, writes nothing
  more, exits with Jira's code (above), and says
  `nothing more was written; 'tcw migrate --no-jira' finishes the files without Jira`.

### After the project is migrated: the second person, and old branches

**Everyone else**, after pulling the migrated project, runs `tcw migrate`
once too. It converts the files that are theirs alone and never committed,
such as a personal `tcw-config.local.yaml`, and changes a tracked file only
where one is still in 3.x form.

**A branch made before the migration** brings 3.x files back when it is
merged. Run `tcw migrate` again after merging it; it converts what the branch
brought.

## Migrating related projects

Projects are **related** when one names another as its parent; a **family** is
a project with every project related to it. A 3.x family was connected under
the `projects:` key; `tcw migrate` converts that into 4.0's parent links
(`parents:` and `children:`) and manifests, which say where each related
project is on this machine. The [Related projects guide](../guide/multi-repo.md)
explains them. The run writes no manifest entry for a related project that
TCW 4's search from the project finds in the folder 3.x used anyway, unless
an already-migrated parent's manifest, or that of an already-migrated
project below it, places that project somewhere else: TCW 4 reads those
manifests before it searches, so the entry is written to keep the folder
3.x used. It does write one for a project that only your references name,
such as a parent's parent whose term one of your terms relates to, when
TCW 4 would not find that project from yours.

1. **Each project is migrated by running `tcw migrate` in it**, from its own
   folder, or from anywhere with `-C`, which runs a command as if it were
   started in that folder: `tcw -C <folder> migrate`. A run changes only that
   project's files, never another project's.

2. **Migrate parents before children.** TCW 4.0 refuses a related project
   still in 3.x form before it reads anything from it. So in a migrated
   project whose parent is still 3.x, almost every command stops with exit 1
   and a line naming the parent:

    ```text
    tcw work list: /home/me/src/mono: is a TCW 3.x project (tcw-config.yaml at its root, no .tcw/tcw-config.yaml); run 'tcw migrate' in it to move it to TCW 4
    ```

    Migrating a child first is allowed, but its commands stop until its parent
    is migrated, and a `parents:` list can be written in another order. The run
    chooses an order that gives no load-order warning where it can, and reads
    the related projects for that as they are at that moment. This concerns
    only projects whose upstreams pass something on (3.x's `extends`). Parents
    first gives the order that the D8 reports describe. In either order, a run
    can also list a parent that another parent already passes on, when it did
    not read a project far above; `tcw validate` may then warn of the load order
    once all are migrated, and the parent that is not needed can be taken out.
    The check `tcw migrate` makes
    after a real run stops there too, so the run lists none of the child's
    own A12 findings, and its summary ends:

    ```text
    check after the run stopped: a related project is still TCW 3.x; run 'tcw validate' once it is migrated
    ```

    Migrating each parent first leaves no 4.0 project below a 3.x one at any
    moment. It does not keep the check from stopping everywhere: the check
    reads the project's parents and their parents, and its children and
    theirs, but never a sibling, and it stops at any of them still in 3.x
    form. So, parents first, a run in a project that has children still ends
    with that line, because its children are still 3.x, while a run in a
    project with no children lists its own A12 findings even when other
    projects of the family are still 3.x. Once every project is migrated,
    run `tcw validate` in each project that has children.

3. **Each run's summary lists the family's projects still in 3.x form**, the
   parents first, each with the command that migrates it:

    ```text
    needs attention:
      A8 /home/me/src/mono: 'mono' is still a TCW 3.x project; migrate it with 'tcw -C /home/me/src/mono migrate'
    ```

    Work down the list until a run lists none.

4. **A planning workspace that holds other projects' stores.** When a
   project's work store (the folder holding its work items) sits in another
   project's repository, such as a planning workspace, the project's own
   migration converts that store, and the files it changed there are listed
   under `left in another repository: <folder>`, for whoever commits in that
   repository. The workspace's own migration converts only its own stores.
   A file inside a repository the project sits in, such as the workspace's,
   is named relative to the project (`../docs/app/work/...`); one anywhere
   else, such as in a clone of a store's repository, by its absolute path.

5. **A related project that is not on this machine.** Most related projects
   are converted from what this project's own files say about them, without
   reading them. When a conversion must read one that is not here, the run
   stops with blocker B5, naming the project and the command that fetches it,
   such as
   `fetch it with 'git clone <repository> <folder>'`; then run `tcw migrate`
   again. Once the project is migrated, `tcw project provision` fetches every
   related project its manifests name (see
   [Where provisioning may place a clone](#where-provisioning-may-place-a-clone)).
   B5 also names a manifest, when a parent or child that is already migrated
   names other projects, and one of its two manifests, or of its family's,
   has a problem. TCW 4 uses neither of the two then, so the run cannot know where
   those others are. Mend the file and run `tcw migrate` again. The same
   holds for a single entry there that places one of those others at a folder
   holding another project, or files that are no project, when TCW 4 would use
   that entry to follow this project's parents or children, or when the
   conversion needs the project and nothing else places it.

6. **What 3.x inheritance becomes.** The links are converted as below. A
   conversion is printed under `reads differently in TCW 4:` where the
   converted project reads differently from the 3.x one:

    - a 3.x parent becomes a parent link that passes everything down, and D1
      lists what the child now inherits that 3.x did not pass it. 3.x passed
      a project the terms of each project its `taxonomy.extends` named, and
      of each project those extended in turn, but the capabilities only of
      the projects its own `capabilities.extends` named; D1 counts the same.
      A project migrated before this one no longer says which of its parents
      its `taxonomy.extends` named, or which projects above those, so for the
      projects above it D1 says that
      whether 3.x passed their terms is not known.
      A project with no terms, or no capabilities, is not named for them,
      since inheriting nothing changes nothing;
    - an `extends` that named a sibling or another project becomes one more
      parent link, inheriting only the axes the `extends` named;
    - an `extends` that named one of the project's own listed children is
      turned around: that child becomes the parent, and D6 lists the link
      dropped;
    - an upstream project becomes a parent link inheriting the axes an
      `extends` named, or nothing.

    One case is never under that heading. An `extends` naming a project the
    child already inherits that axis from through its parent links, such as
    a child whose `projects.parent` is `plat` with `taxonomy.extends: [plat]`,
    the usual 3.x family, adds nothing: the parent link already passes that
    axis down, so the `extends` is dropped, and the only line about it comes
    after the count, with no code:

    ```text
    taxonomy.extends: 'plat' is already inherited through parents
    ```

## What each 3.x name becomes

The tables below name every 3.x command, flag, setting, file and name that 4.0
removes or renames, and what replaces it. The first column is 3.x; none of its
commands works in 4.0.

### Commands

| 3.x command                         | In 4.0                                                                                                                              |
| ----------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `tcw init`                          | `tcw project new --id <id>`, which writes `.tcw/tcw-config.yaml`                                                                    |
| `tcw projects list`                 | `tcw project list`                                                                                                                  |
| `tcw config show`                   | `tcw project config`; `--origin` says where each value comes from                                                                   |
| `tcw provision`                     | `tcw project provision`                                                                                                             |
| `tcw taxonomy extends add <id>`     | a parent link to `<id>` whose `inherit` includes `taxonomy`, in `.tcw/tcw-config.yaml` ([Related projects](../guide/multi-repo.md)) |
| `tcw taxonomy extends rm <id>`      | `taxonomy` left out of that parent link's `inherit`, or the link removed                                                            |
| `tcw capabilities extends add <id>` | a parent link to `<id>` whose `inherit` includes `capabilities`                                                                     |
| `tcw capabilities extends rm <id>`  | `capabilities` left out of that parent link's `inherit`, or the link removed                                                        |

### Flags

| 3.x flag                                                                 | In 4.0                                                                                                                                                   |
| ------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tcw work new --project <id>`, as in `tcw work new "<t>" --project <id>` | the item is made in its own project: `tcw -C <folder> work new "<t>"`, where `tcw project path <id>` prints the folder                                   |
| `tcw work edit --blocks <b>`, as in `tcw work edit <a> --blocks <b>`     | the blocked item records it, in its own project: `tcw -C <b-folder> work edit <b> --blocked-by <a>`, where `<b-folder>` is the folder of `<b>`'s project |
| `--local` on `tcw taxonomy list` or `tcw capabilities list`              | not needed: a plain listing shows only the project's own entries; `--scope up` adds inherited ones                                                       |

### Configuration

| 3.x setting                                                                                | In 4.0                                                                                                                                                   |
| ------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tcw-config.yaml` at the project's root                                                    | `.tcw/tcw-config.yaml`, starting with `tcw-version: 4.0.0`                                                                                               |
| `tcw-config.local.yaml` at the project's root                                              | `.tcw/tcw-config.local.yaml`, never committed                                                                                                            |
| `not_tags` (in a binding's `when:` or a documentation entry)                               | `not-tags`                                                                                                                                               |
| `projects.parent`                                                                          | `parents:`, a list of project IDs, each passing everything down unless it gives `inherit`                                                                |
| `projects.children`                                                                        | `children:`, a list of project IDs, in the shared or the personal file                                                                                   |
| `projects.upstream` (`upstream:` under `projects:`), an upstream project                   | a parent link with `inherit` naming the axes it passed, or `none`; the library does not list its readers                                                 |
| `extends:` under `taxonomy` or `capabilities` (`taxonomy.extends`, `capabilities.extends`) | `inherit` on a parent link                                                                                                                               |
| a path under `projects.<id>`                                                               | an entry in `.tcw/tcw-manifest.yaml` (shared) or `.tcw/tcw-manifest.local.yaml` (personal), which says where a project is                                |
| `projects.<id>.repository`                                                                 | the manifest entry's `repository`, written `<url>` or `<url>#<branch>`, with `subfolder` for a folder inside it                                          |
| `projects.<id>.jira`                                                                       | removed: an item for another project is made in that project; the value is kept in `.tcw/tcw-migration.yaml`                                             |
| `work.path: /abs/path` or another absolute store location                                  | a path relative to the project, or a `.path` address such as `tcw://workspace.path/docs/app/work`; an absolute path is allowed only in the personal file |
| `work.path: ~/docs/work`                                                                   | the same: relative, or a `.path` address                                                                                                                 |
| `<component>.repository`, a store's own repository                                         | unchanged: it stays on the store                                                                                                                         |

### Files

| 3.x file                                                  | In 4.0                                                                                                               |
| --------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `meta.yaml` in a taxonomy entry's folder                  | `tcw-taxonomy.yaml`, starting with `tcw-version`                                                                     |
| `meta.yaml` in a capability's folder                      | `tcw-capability.yaml`, starting with `tcw-version`                                                                   |
| `item.yaml` in a work item's folder                       | `tcw-work-item.yaml`, starting with `tcw-version`; other loose files of the folder move into its `resources/` folder |
| `overrides: core/cap-1a2b3c` in a capability's state file | no pointer: an override is an object at the same path as the one it overrides, holding only what it changes          |
| `cap-1a2b3c`, a capability's id                           | none: a capability is named by its path; the old ids are kept in `.tcw/tcw-migration.yaml`                           |

A `tcw-config.yaml` at a folder's root that names no `id` belongs to some other
tool. TCW's commands do not take the folder for a 3.x project, and `tcw migrate`,
run there on purpose, refuses it.

In a project whose work is kept in Jira, an `item.yaml` line
`ticket: <site>/browse/<KEY>`, where `<site>` is the project's
`work.jira.site` and `<KEY>` the key the folder's name starts with, is
written as `ticket: <KEY>` by TCW 4.1 and later (TCW 4.0.0 carried the link
over); any other `ticket:` value is carried over as it is.

### Names and addresses

| 3.x name                                                  | In 4.0                                                                                                           |
| --------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `<project>/<folder>`, an item's slug                      | `<project>.work/<folder>`, its full identifier                                                                   |
| `tcw://C/<id-path>`, `tcw://W/<folder>`, `tcw://T/<term>` | `tcw://<project>.capabilities/<id-path>`, `tcw://<project>.work/<id-path>`, `tcw://<project>.taxonomy/<id-path>` |
| `tcw://core/T/<term>`, a link into another project        | `tcw://core.taxonomy/<term>`, which may name any project TCW can locate                                          |
| a ticket's `TCW Item` value `tcw/TCW-12-add-export`       | `tcw.work/TCW-12-add-export`, converted by `tcw migrate`                                                         |

A link written with its scheme in another case, such as
a link to `TCW://C/<id-path>`, is converted the same way, and the new address is
written with `tcw://` in lower case.

An entry in an item's `capabilities.yaml` that starts with the ID of a
child project the project lists, `<child>/<path>`, becomes
`<child>.capabilities/<path>`, and under `taxonomy:` `<child>.taxonomy/<path>`.
Under `taxonomy:`, a path that the project's own or an inherited taxonomy has
as a whole keeps naming that term, while a capability entry of that shape is
refused (B10) whenever the child's ID is also a folder of the ledger. The
difference is deliberate: each list is read as 3.x read it, and 3.x read
every term entry in the project's own taxonomy, so a term found there stays
the one it found.

A **full identifier** names one object in any project:
`<project>.<namespace>/<id-path>`, such as `app.work/2026-10-24-add-export` or
`core.taxonomy/invoice`. "Slug" is a nickname for it. Every command prints full
identifiers, and accepts one, its `tcw://` address, a ticket key, or an
id-path in the active project. The
[Linking and validation guide](../guide/linking-and-validation.md) has the
grammar.

### Output a script reads

| 3.x output                                                                                  | In 4.0                                                                                                                                                                                         |
| ------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `"schema": 1` in `--json` output                                                            | `"schema": 2`; each record carries `full-id` and `owner`                                                                                                                                       |
| the `--origin` comment `# <layer>: <file>`                                                  | `# <project>, <layer> <file>`, such as `# app, project .tcw/tcw-config.yaml` or `# my-proj, environment TCW_USER_NAME__MY_PROJ`                                                                |
| `TCW_SLUG`, given to stage hooks and `generate:` scripts, `app/2026-10-24-add-export`       | `app.work/2026-10-24-add-export`, the item's full identifier; the name is unchanged, so a script that splits it at `/` or writes it into commit messages changes what it does without an error |
| the JSON a `generate:` script reads on standard input, `{"schema": 1, "item": {"slug": …}}` | `"schema": 2`; the item carries `full-id` and `owner` in place of `slug`, and its `parent`, `blocked-by`, `blocks` and `children` hold full identifiers                                        |

### What reads differently with no name change

- **Plain listings show only the project's own entries.**
  `tcw taxonomy list` and `tcw capabilities list` list what this project
  declares; `--scope up` adds what it inherits. `tcw capabilities show <id-path>`
  of an inherited capability needs `--scope up` too.
- **A plain listing carries no override mark and no status summary.** Both are
  in `--json` and in `show`.
- **A related project that is not on this machine gives exit 5 or exit 7,
  depending on what the command needed from it.** A command that names that
  project, or reaches its objects or its folder, exits 5: reading one of its
  objects by full identifier (`tcw work show core.work/<item>`), running a
  command with `tcw -C tcw://core.path/`, `tcw project path core`, and
  `tcw project provision core` when no manifest entry gives the repository to
  fetch it from. A command that needs something the active project inherits
  from a parent that is not here exits 7: a taxonomy or capabilities `list` or
  `show` with `--scope up`, `tcw project config`, and the commands that read
  or register tags. Either message says where TCW looked, and how to fetch the
  project when a manifest entry gives its repository.
- **Only the project that owns an object changes it.** A change to another
  project's item, term or capability is refused with exit 3, naming the
  folder to run it in; run it there with `tcw -C <folder>`. A blocker in
  another project is the one exception: an item may name one with
  `--blocked-by`.

### New in 4.0

| Command or option                                  | What it does                                         | Where it is explained                                              |
| -------------------------------------------------- | ---------------------------------------------------- | ------------------------------------------------------------------ |
| `tcw project path <id>`                            | prints a related project's folder on this machine    | [Related projects](../guide/multi-repo.md)                         |
| `tcw project info`                                 | shows the project's parents, children and load order | [Related projects](../guide/multi-repo.md)                         |
| `tcw -C <folder>`                                  | runs any command as if started in that folder        | [The command line](../guide/cli.md)                                |
| `--scope own\|up\|down\|all`                       | how much of the family a listing or `show` covers    | [The command line](../guide/cli.md)                                |
| `--project <id>`                                   | keeps one project's results                          | [The command line](../guide/cli.md)                                |
| `tcw work move`                                    | moves an item to another place in its store          | [The Work component](../guide/work.md)                             |
| `tcw taxonomy rename`, `tcw taxonomy move`         | renames or moves a taxonomy entry                    | [Taxonomy and Capabilities](../guide/taxonomy-and-capabilities.md) |
| `tcw capabilities rename`, `tcw capabilities move` | renames or moves a capability                        | [Taxonomy and Capabilities](../guide/taxonomy-and-capabilities.md) |
| `--parent` on `work new` and the two `add`s        | puts the new folder inside its parent's folder       | [The command line](../guide/cli.md)                                |
| `--flat` on `work new` and the two `add`s          | keeps the new folder out of its parent's folder      | [The command line](../guide/cli.md)                                |

## The epic-parts flow, step by step

In 3.x, an epic, a large item split into parts, could have a part filed into
another project's inbox from the epic's project. In 4.0, **an agent taught the
3.0.1 or 3.0.2 flow changes one thing: it runs each part's command in the
part's own project, with `tcw -C`.** The part names its epic with `--parent`
and the epic's full identifier, and because the command runs as the part's
project, every option, that project's own stages and settings apply.

| #   | 3.x step                                                                                                               | 4.0                                                                                                      |
| --- | ---------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| a   | `tcw work new "<t>" --project <id>`                                                                                    | `tcw -C tcw://<id>.path/ work new "<t>" --parent <epic>`                                                 |
| b   | a ticket key printed instead of a slug, because no item exists there yet                                               | does not happen: the command runs in the part's project, which makes its item as any `tcw work new` does |
| c   | record the other project's changes before filing there again, or the next filing is refused or stays in the Jira inbox | not required by TCW; record changes the way that project does                                            |
| d   | from inside that project, `tcw work edit <part> --parent <epic>`                                                       | part of step a                                                                                           |
| e   | from inside that project, `tcw work edit <part> --blocked-by <ref>`                                                    | `tcw -C tcw://<id>.path/ work edit <part> --blocked-by <ref>`, or `--blocked-by` on step a               |
| f   | `tcw work edit <a> --blocks <b>`                                                                                       | `tcw -C <b-folder> work edit <b> --blocked-by <a>`, run in the folder of `<b>`'s project                 |

`tcw://<id>.path/` is the address of project `<id>`'s folder on this machine;
`tcw project path <id>` prints the same folder. `--parent` puts a new item's
folder inside its parent's only when the parent is in the same project; across
projects TCW makes the part at the top of its own project's work folder and
says so. Within one project, `--flat` keeps a part at the top instead.

## Personal settings and environment variables

- **The personal files** are `.tcw/tcw-config.local.yaml` (settings) and
  `.tcw/tcw-manifest.local.yaml` (where related projects are on this machine).
  Both are yours alone and never committed: `.tcw/.gitignore` ignores them.
- **An environment variable can override a setting for one project**, named
  `TCW_<KEY>__<PROJECT>`: the key's path in capitals with each `.` and `-`
  written `_`, two underscores, then the project's ID the same way. For
  example:

    ```sh
    # user.name, for the project whose ID is my-proj
    export TCW_USER_NAME__MY_PROJ="Sam Example"
    # work.jira.credentials.token-env, for the project whose ID is app
    export TCW_WORK_JIRA_CREDENTIALS_TOKEN_ENV__APP=MY_OWN_TOKEN
    ```

    `tcw project config --origin` shows where each value came from, such as
    `name: Sam Example  # my-proj, environment TCW_USER_NAME__MY_PROJ`.

- **How variables combine.** A variable whose value is a mapping merges into
  the setting key by key; a list or a single value replaces it. Where two
  variables set the same value, the more specific one wins.
- **Only the personal keys.** A personal file or a variable may set only the
  keys a person may choose for themselves; a shared key, such as
  `work.jira.site` or a store's location, is refused with
  `work.jira.site is a shared key; an environment variable cannot set it`. The
  [personal settings reference](../../skills/configure/references/personal.md)
  lists the allowed keys.
- **`TCW_NO_PERSONAL_CONFIG=1`** turns off the variables as well as the
  personal files.
- **Unchanged:** `TCW_PROJECT_<ID>`, `TCW_CONFIG_DIR`, and the credential
  variables a project names (such as `TCW_JIRA_EMAIL`), which hold no `__`,
  work as in 3.x.
- **A credential variable whose name starts with `TCW_` and holds `__`** is
  read by 4.0 as an override of a setting, so it must be renamed; `tcw migrate`
  reports each one (A9).

## Where provisioning may place a clone

`tcw project provision` fetches related projects and stores that are not on
this machine, by cloning their repositories into the folders the manifests
give. A manifest fetched from someone else's repository could otherwise place
a clone anywhere, so 4.0 limits where each manifest may place one. The
[Related projects guide](../guide/multi-repo.md#where-a-clone-may-be-placed)
states the rules in full; in short:

1. The active project's own two manifests, `.tcw/tcw-manifest.yaml` and
   `.tcw/tcw-manifest.local.yaml`, are trusted: an entry there may place a
   clone anywhere.
2. Any other manifest may place a clone only in a folder directly inside the
   folder holding its owner's repository, whose name does not start with `.`,
   and never when that folder is the home folder or a folder above it.
3. A hidden folder below the home folder (one with a part of its path starting
   with `.`) is refused like the home folder.
4. A manifest whose owner has a `.git` that git cannot read is refused until
   that is fixed, or the way out below is taken.
5. In a git submodule, a manifest may place a clone beside the submodule,
   inside the enclosing repository.
6. In a linked git worktree, the limit is beside the main checkout, not beside
   the worktree.
7. **The way out**: run the command as the owning project,
   `tcw -C <folder> project provision <id>`, or add an entry for the project,
   with its `repository` as well as its `path`, to the active project's own
   manifests or the owning project's `.tcw/tcw-manifest.local.yaml`, then run
   the command as that project.
8. A folder holding only `.git`, which a clone that stopped early leaves, is
   refused; finish it or remove it with git, then run again.
9. A `.tcw-staging-<hex>` folder is where a clone is made before it is moved
   into place; a run that was stopped can leave one behind. Nothing reads it,
   and it is safe to delete.

## Scripts, hooks and agent instructions

1. **Look for removed commands and flags** in the project's own instructions
   and automation: `CLAUDE.md`, `AGENTS.md`, agent memories, CI jobs, and the
   commands bound to stages, hooks and procedures in `.tcw/tcw-config.yaml`.
   `tcw migrate` names each binding that uses one (A13) and leaves it as
   written, but it reads only the configuration: instruction files and
   scripts are left to you. This search, run from the project's folder,
   lists every line that uses a command or flag of the
   [Commands](#commands) and [Flags](#flags) tables, and no 4.0 command:

    ```sh
    grep -rnE --exclude-dir=.git 'tcw (init|projects|config|provision)([^a-z-]|$)|(taxonomy|capabilities) extends (add|rm)|tcw work new .*--project([^a-z-]|$)|--blocks([^a-z-]|$)|(taxonomy|capabilities) list .*--local([^a-z-]|$)' .
    ```

    A second search lists every line that uses a 3.x file name or name form
    of the [Files](#files) and [Names and addresses](#names-and-addresses)
    tables, or the 3.x root `tcw-config.yaml` and `tcw-config.local.yaml`:
    instructions such as "an item's stage is in its `item.yaml`" or "name
    another project's item as `<project>/<folder>`":

    ```sh
    grep -rnE --exclude-dir=.git --exclude=tcw-migration.yaml '(^|[^/]|(^|[^w])/|(^|[^c])w/|(^|[^t])cw/|(^|[^.])tcw/)tcw-config(\.local)?\.yaml|(^|[^-])item\.yaml|meta\.yaml|cap-[0-9a-f]{6}|tcw://([a-z0-9-]+/)?[CWT]/|(^|[^a-zA-Z0-9./_-])[a-z0-9-]+/([0-9]{4}-[0-9]{2}-[0-9]{2}|[A-Z][A-Z0-9_]*-[0-9]+)-|>/<folder>' .
    ```

    It leaves out the 4.0 forms, such as `.tcw/tcw-config.yaml`,
    `tcw-work-item.yaml` and `app.work/2026-10-24-add-export`, and
    `.tcw/tcw-migration.yaml`, whose lines name the 3.x capability IDs on
    purpose. One hit in every migrated project is 4.0's own: the line
    `/tcw-config.local.yaml` in `.tcw/.gitignore`, which names the personal
    file beside `.tcw/tcw-config.yaml`. Each other hit still needs reading:
    text that names a 3.x form on purpose, such as a
    changelog, an old work item's documents or this guide, matches too, as
    can a path that only looks like an item's slug, and a `meta.yaml` some
    other tool uses.

    Run either search again with another folder in place of the final `.` for
    instructions kept outside the project, such as an agent's memories. The
    tables above give each replacement.

2. **A script that reads `--json` output** reads `"schema": 2` and full
   identifiers (`full-id`, `owner`). One that reads `tcw project config --origin`
   comments reads their new shape. **A stage hook or `generate:` script**
   gets one environment variable whose value changed: `TCW_SLUG` is the
   item's full identifier, `app.work/2026-10-24-add-export` where 3.x gave
   `app/2026-10-24-add-export`. A script that parses it, or puts it in a
   commit message, changes what it does with no error; one that needs the
   item's folder reads `TCW_ITEM_PATH`. `TCW_STAGE`, `TCW_FROM_STAGE`,
   `TCW_ITEM_PATH`, `TCW_PROJECT_ROOT`, `TCW_CONFIG_DIR`, `TCW_FORCED`,
   `TCW_REASON` and the `TCW_HOOK_*` variables hold what they held in 3.x.
   A `generate:` script's standard input changes too, as
   [Output a script reads](#output-a-script-reads) says.
3. **A script that checks the exit code for a related project that is not on
   this machine** checks both 5 and 7: 5 when the command named or reached
   that project's own object or folder, 7 when the command needed something
   the active project inherits from it (both are described under
   [What reads differently with no name change](#what-reads-differently-with-no-name-change)).
   A full identifier or address naming a project ID that nothing here knows
   exits 1, with a message ending `check the spelling`.
4. **A 3.x command typed into 4.0 is refused** with exit 2 and a line naming
   its replacement, printed after the usual usage error. Each line, split at
   the command, is in the table after this list. Typing the first word alone,
   or with other words after it, gives the same line. A command word on its
   own that belongs to a group gets a suggestion instead: typing new straight
   after tcw prints "did you mean `tcw work new` or `tcw project new`?".
5. **Automation that installs `tcw-cli`** keeps the version limit of step 6
   of [Before you start](#before-you-start) until the project is migrated.

| 3.x command typed   | the rest of the line           |
| ------------------- | ------------------------------ |
| `tcw init`          | is now `tcw project new`       |
| `tcw projects list` | is now `tcw project list`      |
| `tcw config show`   | is now `tcw project config`    |
| `tcw provision`     | is now `tcw project provision` |
