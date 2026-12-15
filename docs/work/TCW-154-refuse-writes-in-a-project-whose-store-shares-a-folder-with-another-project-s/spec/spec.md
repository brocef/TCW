# Spec — Refuse writes in a project whose store shares a folder with another project's

## Capability changes

Changed (declared in `capabilities.yaml`; nothing new or removed):

- `tcw.capabilities/cli/change-objects-only-in-the-project-that-owns-them` —
  a command or web route that would write to, or delete from, a store that is
  the same folder as another store of the family, or lies inside one, or holds
  one, is refused before it changes anything (exit 3; on the web `409`), and
  the refusal names both projects, both stores and the folders, and which
  project's `.tcw/tcw-config.yaml` holds the setting that causes the overlap.
- `tcw.capabilities/capabilities/configure-the-capabilities-store-location`,
  `tcw.capabilities/taxonomy/configure-the-taxonomy-store-location` and
  `tcw.capabilities/work/configure-the-work-store-location` — each says today
  only that `tcw validate` fails a store that shares a folder; each gains that
  writes to such a store are refused too.

No taxonomy term changes.

## Reproduction

Run on 2026-12-15 with the checkout at `9590f123` (`tcw 4.3.0`, which imports
from this checkout), in two scratch git repositories side by side, `par` and
`chi`, each made with `tcw project new --id <id>`. `par` lists `children:
[chi]`; `chi` lists `parents: [par]` and sets
`capabilities.path: tcw://par.capabilities.path/`, so the child's
capabilities store is the parent's folder.

```
$ cd par && tcw capabilities add keep-me "Keep me"           # the parent's own record
wrote docs/capabilities/keep-me/tcw-capability.yaml
$ cd ../chi && tcw validate
error: .tcw/tcw-config.yaml: the capabilities store of project 'chi' (…/par/docs/capabilities) is the same folder as the capabilities store of project 'par' (…/par/docs/capabilities); stores never nest or share a folder
exit 1
$ tcw capabilities list
par.capabilities/keep-me
chi.capabilities/keep-me                  (the parent's record, listed as the child's own)
$ tcw capabilities add do-thing "Do thing"
wrote …/par/docs/capabilities/do-thing/tcw-capability.yaml
chi.capabilities/do-thing
exit 0
$ tcw -C ../par capabilities list
par.capabilities/do-thing                 (the child's write, now one of the parent's records)
par.capabilities/keep-me
$ tcw capabilities rm keep-me
removed …/par/docs/capabilities/keep-me/description.md
removed …/par/docs/capabilities/keep-me/tcw-capability.yaml
exit 0                                    (the parent's record is gone)
```

`tcw validate` in `par` reports the same error, from the other side. With
`children:` taken out of `par`'s configuration, `par`'s `tcw validate` passes,
since `par` no longer knows of `chi`; `chi`'s still fails.

Expected: the child's `add` and `rm` are each refused with exit 3, the message
naming both projects and the folder and saying that the setting to change is
`capabilities.path` in `chi`'s configuration, and neither project's files
change.

## Problem

A project's **store** is the folder that holds one kind of its records:
taxonomy, capabilities or work. The rule that no two stores of a family (a
project, the projects its registry connects, and every project one of their
store locations names) are the same folder, or one inside the other, is
written once, in `_store_overlaps` (`tcw/validate.py:995-1065`), and only
`tcw validate` calls it (`tcw/validate.py:674`). Every command that writes opens
its store through `resolve_store` (`tcw/store/fs.py:4081`) and
`store_location` (`tcw/store/fs.py:4027`), neither of which compares the
folder with any other project's, and then writes. For example,
`tcw capabilities add` calls `_store()` and `st.add(...)`
(`tcw/capabilities/cli.py:97-107`), and `tcw capabilities rm` calls
`find_tree_writable` and `st.remove(...)` (`tcw/capabilities/cli.py:166-176`).
The ownership refusal (`check_owned`, `tcw/ownership.py:46`) does not catch it,
because a record written into the shared folder is read back as the active
project's own: the folder is the active project's store, so everything in it
is the active project's.

The same holds for every other path that writes a store:

- the taxonomy and capabilities commands `add`, `set`, `reset`, `rm`
  (`tcw/taxonomy/cli.py`, `tcw/capabilities/cli.py`);
- `rename` and `move` on all three axes, which also rewrite references in all
  three of the active project's stores (`rewrite_references` and `_stores`,
  `tcw/rewrite.py:81-103, 371-436`), so a rename of a capability can write
  into a shared work store;
- `tcw work new`, `edit`, `advance`, `discard`, `comment`, `tickets adopt`
  (`tcw/work/cli.py`, through the backends in `tcw/work/fs_backend.py` and
  `tcw/work/jira/backend.py`);
- `tcw project convert-records`, which rewrites every taxonomy and capability
  record (`tcw/convert_records.py:300-320`);
- the web app's write routes: taxonomy and capability create and edit
  (`tcw/serve/records.py:388-394`), work create, edit, comment and adopt
  (`tcw/serve/work.py:788-793`), and an item's files and declaration
  (`tcw/serve/files.py:398-401`). The router already runs one check before
  every write route, the ownership check (`check_writes`,
  `tcw/serve/server.py:233-242`, called at `:355`); nothing compares stores.

Since writes are spread over many functions in several modules (a sweep of
`_atomic_write_all`, `mkdir`, `rename`, `unlink` and `rmtree` calls across
`tcw/` finds them in `tcw/store/fs.py`, `tcw/move.py`, `tcw/rewrite.py`,
`tcw/convert_records.py`, `tcw/object_folders.py`, `tcw/work/fs_backend.py`,
`tcw/work/jira/backend.py`, `tcw/work/cli.py` and `tcw/serve/files.py`), no
single low-level write function is a place every write passes through. Nor is
there a single "open for writing" step: `find_tree_writable`
(`tcw/locate.py:188`) is called by `set`, `reset`, `rm` and `move`, but not by
`add` (`tcw/capabilities/cli.py:97-107` opens the store with `_store()` and
calls `st.add`), and the work backend is opened by one function,
`open_backend` (`tcw/work/open.py:121`), for reads and writes alike. So the
main check sits where every command passes (the CLI dispatcher and the web
router), and a second, narrower check sits in the store layer's own write
methods to catch a command whose declaration is wrong (Design 5).

## Goals

1. Every command, and every web route, that writes to or deletes from one of
   the active project's stores refuses, before anything is written or deleted,
   when that store is the same folder as another store of the family, lies
   inside one, or holds one — by exactly the rule `tcw validate` applies.
2. The refusal names both projects, both stores and both folders, says that
   nothing was changed, and says how to fix it: it names the project whose
   `.tcw/tcw-config.yaml` holds the address or outside path that makes the
   two stores meet, and the key in it, since that is usually the one to
   change. It reads sensibly when both stores are the same project's.
3. Commands that only read are unchanged, and pay nothing for the check.
4. A command that writes is slowed by one scan of the family's configuration
   at most, once per command.
5. Every command declares which stores it writes, including an explicit
   declaration that it writes none; a test fails any command with no
   declaration at all, and any web write route that names no store.
6. A command whose declaration leaves out a store it then writes is still
   refused, by a second check in the store layer, before that write.

## Non-goals

- Repairing records an earlier command has already written into the wrong
  project's folder (the request's Out of scope).
- Changing what counts as a shared folder. The rule stays `tcw validate`'s,
  moved so both can call it, and `tcw validate`'s findings stay word for word
  the same.
- A store shared with a folder outside the family (one `tcw validate` cannot
  see either).
- Refusing a command for a shared store it does not write. A child whose
  capabilities store is shared can still run `tcw work new`.
- **Commands that write only configuration, or clone a store**: `tcw work
  tags add|rm`, `tcw project new`, `tcw project provision`. Changing the
  configuration is how the user fixes a shared folder, so it must stay
  possible. `tcw project new` with a `--<axis>-path` into another project's
  store makes that folder (and its `.gitkeep`) only when it is missing, so it
  adds nothing to an existing store; the next write is refused.
- **`tcw migrate`.** It runs in a TCW 3.x project, before the configuration
  that names the 4.0 family exists, and skips every check a 4.0 command makes
  (`skips_checks`, `tcw/cli.py:645`). Its own check after the run is
  `tcw validate`'s, which reports a shared folder. The exemption is written
  down, not left as a gap: `migrate` declares `stores_written=()`, and the
  store-layer check (Design 5) takes a named argument,
  `exempt="migrate"`, which only code under `tcw/migrate/` may pass. Today
  `tcw/migrate/` calls none of the store-layer write methods (it writes
  through its own code in `tcw/migrate/execute.py`), so there is no call
  site to mark yet; a test keeps the argument confined to `tcw/migrate/`,
  and the guide says that `tcw migrate`'s writes are not checked.
- Hooks bound to a stage (`pre` and `post` commands): they are the project's
  own commands, not TCW's writes.
- A family member that cannot be reached: it is left out, as `tcw validate`
  leaves it out (`locate`, `tcw/validate.py:1015-1021`), so a write is not
  refused because a related project is not on this machine.

## Design

### 1. One rule, two callers

The body of `_store_overlaps` moves to a function both `tcw validate` and the
write check call, returning each shared pair as data (the two projects, their
two store names, their two folders, and whether they are the same folder or
one lies inside the other) instead of as a finding. `tcw validate` turns each
pair into the finding it prints today, unchanged. The function's input stays
the command's one `Locator`, and the family it compares stays the one it
compares today: the active project, its ancestors and descendants in the
registry, and every project a store location names, each once by ID, so a
git worktree and its main checkout are one project.

It lives beside the ownership check, in `tcw/ownership.py`, since both answer
"may this command change these files", and that module is already what both
the CLI and the web router consult.

### 2. The check

`refuse_shared_store(active_root, stores)` takes the active project's root and
the names of the stores the command writes (`taxonomy`, `capabilities`,
`work`). It computes the shared pairs, keeps those in which one side is the
active project's store of one of the named kinds, and raises `Refused`
(exit 3, "a legal request that a rule turned down; nothing changed",
`tcw/exit.py:13`) for the first, after sorting so the answer does not depend
on the order of a folder listing. The message, on one line, as run in `chi`
or in `par` of the reproduction:

```
the capabilities store of project 'chi' (<folder>) is the same folder as the capabilities store of project 'par' (<folder>); stores never nest or share a folder, so nothing was changed: the overlap comes from 'capabilities.path: tcw://par.capabilities.path/' in project 'chi''s configuration (<chi>/.tcw/tcw-config.yaml); give that store its own folder there ('tcw validate' lists every shared folder)
```

The first part is `tcw validate`'s sentence for that pair, with the active
project's store first: word for word when the active store is the inner one
or the two are the same folder, and with `lies inside` turned round to
`holds` when the active store is the one that holds the other.

**Which configuration the message names.** The second part names the
project whose configuration causes the overlap, whichever side the command
runs in. A store's location is the cause when its `<kind>.path` is set to a
folder address (`tcw://…`) or to a plain path whose folder is not inside its
own project's root; a store at its default `docs/<kind>`, or at a plain path
inside its own project, is not. For each pair:

- exactly one side is the cause: the message names that project, the key
  and its value, and the path of that project's `.tcw/tcw-config.yaml`, as
  above. When that is not the active project, the user learns that the fix
  is in the other project, which is the common case for the parent side of
  the reproduction;
- both stores belong to one project (its own stores nest): `both stores are
  project 'x''s; give one of them its own folder with 'taxonomy.path' or
  'capabilities.path' in <x>/.tcw/tcw-config.yaml`, naming the two keys;
- both sides, or neither, are a cause (two siblings both pointing at a third
  folder, or two stores whose plain paths happen to meet): `give one of them
  its own folder with '<kind>.path' in project 'a''s configuration
  (<path>) or '<kind>.path' in project 'b''s (<path>)`.

`SharedStore` (Design 1) carries, for each side, the project root and the
configured value as read, so the message is built from the same reading the
rule made, with no second read.

Both sides are refused: the project whose configuration points into another's
folder, and the project whose folder is pointed into, when that project knows
of the other (lists it as a child or parent, or one of its store locations
names it). The rule cannot tell which of the two owns the folder (two
siblings may both point at a third folder), and `tcw validate` already
reports it from both sides.

The pairs are the ones `tcw validate` counts, which includes two stores of
the active project itself (its taxonomy store inside its own capabilities
store, say). A write to either is refused too.

### 3. Where the check runs in the CLI

Every leaf command declares, in its parser's defaults, the stores it may
write: `stores_written`, a tuple of store names. A command that writes no
store declares the empty tuple, `stores_written=()`, in so many words; a
leaf with no `stores_written` default at all is a mistake the parser test
catches (below). The commands that write a store:

| Command | `stores_written` |
| --- | --- |
| `taxonomy add`, `set`, `rm` | taxonomy |
| `capabilities add`, `set`, `reset`, `rm` | capabilities |
| `taxonomy rename`, `move`; `capabilities rename`, `move`; `work rename`, `move` | taxonomy, capabilities, work (each rewrites references in all three) |
| `work new`, `edit`, `advance`, `discard`, `comment`, `tickets adopt` | work |
| `project convert-records` | taxonomy, capabilities |

`_dispatch` (`tcw/cli.py:632-647`) calls `refuse_shared_store` after
`_check_here` and before `args.func`, when the command declares stores and
was not given `--dry-run` (`tcw work advance --dry-run` and `tcw project
convert-records --dry-run` move or write nothing). It runs after `tcw -C` has
changed folder, so the project checked is the one the command acts on. It is
not called from `_check_here` itself, because `_enter` (`tcw/cli.py:587`)
calls `_check_here` for the project an address is found from, which is not
the one the command acts on.

Every other command — every read, and the configuration and clone commands of
the Non-goals, `migrate`, and `serve` (checked per route) — declares
`stores_written=()`, and the check is never called for it.

A test walks the parser and fails:

- any leaf with no `stores_written` default;
- any leaf whose `Writes:` line is not `nothing` and that declares `()`,
  unless it is in one explicit list in the test (`work tags add`, `work tags
  rm`, `project new`, `project provision`, `migrate`, `serve`).

A test of declarations can only check that a declaration exists and agrees
with the help text; it cannot see a command that writes a store but says it
writes none. That case is the store-layer check's (Design 5).

### 4. Where the check runs in the web app

`Route` (`tcw/serve/server.py:209-220`) gains `stores`, the store names a
write route may write; every route with `writes` set names at least one. The
records routes name their own axis (`/api/taxonomy` taxonomy, `/api/capabilities`
capabilities), and every work, ticket and item-file route names `work`.
`_api` calls `refuse_shared_store(request.root, route.stores)` beside
`check_writes`, before the handler, on every write request, so a
configuration changed while the server runs is seen by the next write.
`POST /api/resolve`, which has no `writes`, is a read and is not checked.

The refusal is `Refused`, which `error_answer` already answers as `409`
with code `refused` and the message (`tcw/serve/server.py:83-87`).

A test asserts every route with `writes` names at least one store.

### 5. A second check where a store is written

The dispatcher's check trusts each command's declaration. To catch a
declaration that leaves out a store the command writes, the store layer
checks again at the moment of writing.

`require_clear(project_root, store, *, exempt=None)`, in
`tcw/ownership.py`, is called by each store-layer method that writes or
deletes records:

- the tree stores (taxonomy and capabilities): `find_tree_writable`
  (`tcw/locate.py:188`, before `set`, `reset`, `rm` and `move` act), and the
  two methods every record write and removal of `FsTreeStore` passes
  through, `_write_files` (`tcw/store/fs.py:1578`, called from `_write_meta`
  and `_write_entry`) and `_rm` (`:1610`). `_write_files` is also how
  `_write_project_config` (`:1562`) writes the configuration file; that call
  is not a store write and is not checked;
- the work backends: `FsWorkBackend`'s `_write`, `_write_comment` and
  `move` (`tcw/work/fs_backend.py:310, 414, 474`), and the item-folder
  writes of `JiraBackend` (`tcw/work/jira/backend.py`: `create`, `update`,
  `comment`, `move`). Neither backend knows its project's root today
  (`FsWorkBackend` is built from a project ID and a work path); `open_backend`
  (`tcw/work/open.py:121`) passes the root it already has.

The check remembers, for the command in hand, which `(project root, store)`
pairs it has already cleared. `refuse_shared_store` records every store it
cleared, so when the dispatcher's check has run, `require_clear` finds the
store cleared and does nothing more (no second scan). When it finds the
store not cleared, it runs the same rule for that one store and either
records it as cleared or raises the same `Refused`, with the same message,
before the write. The record lives in a context variable that the CLI sets
once per command and the web router sets once per request, so a
long-running `tcw serve` re-reads the configuration for each write request.

`exempt` is a named reason. The only reason accepted is `"migrate"`, and a
test fails if any module outside `tcw/migrate/` passes it. No call passes it
today (Non-goals).

This narrows, but does not close, the gap the Problem describes: a write
made by code that does not go through these methods (a direct
`_atomic_write_all`, a rewrite in `tcw/rewrite.py` or
`tcw/convert_records.py`) is covered only by the dispatcher's check. The
plan lists the remaining direct writers and confirms each belongs to a
command whose declaration names its store. Python code that calls the
store methods directly, without the CLI, meets the store-layer check.

### 6. Cost

The check reads the configuration of each project in the family once. In the
reproduction's two-project family it took 36 ms in a fresh process and 5 ms
when the registry was already loaded; a command run there takes about 300 ms.
Reads never call it.

## Abstraction litmus test

- **No new operation on the backend interface** (`tcw/work/backend.py`). The
  check reads no item and asks no backend anything.
- **The check, "is a store this command writes also another family project's
  store?"** — model level, in the command layer (`tcw/ownership.py`, called
  from `_dispatch` and the web router). Any kind of store can answer whether
  two projects' stores are the same place: a database would compare its
  address and namespace. The question is asked in model terms: project,
  store name, store location.
- **The store-layer check** (Design 5) is called from inside the filesystem
  adapter's write methods and the work backends' write methods, but asks
  the same model-level question by project and store name; a database store
  would call it from its own write operations.
- **"The same folder, or one inside the other"** — the filesystem's answer to
  that question: `store_location` and `_in_folder` (`tcw/store/fs.py:504`),
  already private to the filesystem adapter, used as `tcw validate` uses them
  today.
- **The Jira backend.** Who owns the item folders is a repository fact: they
  are files in both modes, so a Jira-mode project's work folder is compared
  as a file-mode one is, as `tcw validate` does (and asks Jira nothing,
  `test_ac16_a_jira_projects_work_store_counts_and_jira_is_not_asked`). The
  Jira project shared by several TCW projects (UC-5) is not a shared store:
  each project's item folders are its own.

## Use cases

- **UC-1, a single project.** Its own three stores are compared with each
  other, as `tcw validate` does; a project whose stores do not nest sees no
  change in output, and a write pays one read of its own configuration.
- **UC-2 and UC-7, a library other projects read.** A reader inherits the
  library's records through parent links, not by pointing a store at the
  library's folder; a reader that points a store at it is now refused on
  write, which is the bug fixed. The library itself is refused only if it
  lists that reader as a child.
- **UC-3, a monorepo.** Each package's stores are siblings, not nested
  (`docs/development/use-cases.md:211-280`); unchanged. A package pointed at
  the root's folder is refused on write.
- **UC-4, a planning workspace.** The workspace holds the children's work
  stores as siblings of its own (`docs/work/` beside `docs/app/work/`), which
  the rule allows
  (`test_ac16_a_sibling_of_another_projects_store_is_allowed`); writes from
  `app` into `tcw://workspace.path/docs/app/work` keep working
  (`test_ac14_a_work_store_in_a_workspace_folder`). A child work store
  configured *inside* the workspace's own `docs/work/` is refused on write, as
  `tcw validate` already fails it
  (`test_ac15_a_store_inside_another_projects_store_fails_validate`). This
  item makes UC-4's requirement "No command writes into two projects' stores"
  true by a check, and adds that to the case.
- **UC-5, a shared Jira project.** Unaffected: sharing a Jira project is not
  sharing a store folder.
- **UC-6, a related project not on this machine.** Left out of the comparison,
  as in `tcw validate`; a write is not refused because of it. A collision with
  it is found only where both are present (accepted, as for `tcw validate`).
- **UC-8, several families on one machine.** Only the active project's family
  is compared.
- **S-3, backends.** The same for files and Jira (above).
- **S-4, worktrees.** A worktree and its main checkout are one project by ID
  and are not compared with each other
  (`test_a_worktree_of_this_project_is_not_compared_with_itself`).
- **S-6, unattended runs.** An agent gets exit 3 and a message naming the
  configuration key to change, instead of silently writing into another
  project.
- **S-8, partial failure.** The refusal comes before any write, so there is
  no half-done state to describe.

Checklist (`docs/development/use-cases.md:808`): 1. It locates stores only
through `store_location` and the registry, as `tcw validate` does. 2. It
stops a command changing another project's records; it writes nothing. 3. It
reads the family's configuration, not their records. 4. Litmus above; same
for files and Jira. 5. No person assumed. 6. Carried by the CLI, so every
harness gets it. 7. Refuses before writing. 8. A UC-1 project pays one
configuration read per write command. 9. No file format or key changes.
10. The tests use two real git repositories, as the existing overlap tests do
(`tests/test_store_addresses.py`).

## Acceptance criteria

Fixture F: two git repositories side by side, `par` and `chi`, made as
`tests/test_store_addresses.py` makes them; `par` lists `children: [chi]`,
`chi` lists `parents: [par]`; `par` holds a capability `keep-me`. In F-caps,
`chi` sets `capabilities.path: tcw://par.capabilities.path/`; in F-work,
`chi` sets `work.path: ../par/docs/work` and `par` holds one work item.
"Unchanged" means every file under both repositories (`.git` excluded) has
the same path and bytes before and after.

1. In F-caps, `tcw capabilities add do-thing` in `chi` exits 3, prints nothing
   on standard output, and both repositories are unchanged. Its standard error
   is one line, starting `tcw capabilities add: the capabilities store of
   project 'chi' (`, containing `is the same folder as the capabilities store
   of project 'par'`, both folders as absolute paths, `nothing was changed`,
   and `the overlap comes from 'capabilities.path: tcw://par.capabilities.path/'
   in project 'chi''s configuration` followed by the absolute path of `chi`'s
   `.tcw/tcw-config.yaml`. Fails today (exit 0, a record written in `par`).
2. In F-caps, `tcw capabilities rm keep-me` in `chi` exits 3, and `par`'s
   `keep-me` folder is unchanged. Fails today (exit 0, the folder deleted).
3. In F-caps, each of these in `chi` exits 3 with both repositories
   unchanged: `capabilities set`, `capabilities reset`, `capabilities rename`,
   `capabilities move`, `taxonomy rename`, `work rename`, `project
   convert-records`. The test parametrizes over the commands with
   `capabilities` in their `stores_written`, so a command added to the table
   is tested by it.
4. In F-work, `tcw work new "x"`, `work edit`, `work advance`, `work discard`,
   `work comment` on `par`'s item through `chi`'s view, and `work rename` in
   `chi` each exit 3 with both repositories unchanged.
5. In F-caps, in `chi`, `tcw work new "x"` succeeds (exit 0): a store the
   command does not write does not refuse it. `tcw taxonomy add t` succeeds
   too.
6. In F-caps, `tcw capabilities add other` in `par` exits 3 with the message
   naming `par`'s store first, and naming `chi`'s configuration (not `par`'s)
   as where the overlap comes from. With `children:` removed from `par`'s
   configuration, the same command in `par` succeeds (exit 0), as `par`'s
   `tcw validate` passes then.
7. In F-caps, in `chi`, every read exits as it does today: `capabilities
   list`, `show keep-me`, `path`, `search`, `drift`, `work list`, `taxonomy
   list`, and `tcw validate`, whose output is byte-identical to what it
   prints at `9590f123`.
8. In F-caps, `tcw work advance <item> --dry-run` and `tcw project
   convert-records --dry-run` in `chi` are not refused by this check.
9. With `refuse_shared_store` replaced by a function that fails the test when
   called, every leaf command whose `Writes:` line is `nothing` runs in a
   plain project without calling it.
10. A test walks the parser: every leaf command has a `stores_written`
    default (the empty tuple for one that writes no store), and every leaf
    whose `Writes:` line is not `nothing` declares at least one store or is
    in the test's list of `work tags add`, `work tags rm`, `project new`,
    `project provision`, `migrate`, `serve`. Adding a command with no
    declaration fails it, and so does adding a writing command that declares
    `()` and is not in the list.
11. Web app, in F-caps served from `chi`: `POST /api/capabilities` and
    `PATCH /api/capabilities/<keep-me>` answer `409` with code `refused` and
    the same sentence as criterion 1, and `par` is unchanged. In F-work, `POST
    /api/work`, `PATCH /api/work/<id>`, `POST /api/work/<id>/comments` and
    `PUT` of an item file answer `409` and change nothing. `GET` routes in
    both fixtures answer as today.
12. Every route with `writes` set names at least one store, and the test
    asserting this fails if one is added without.
13. A project whose taxonomy store is set inside its own capabilities store
    (as `test_ac16_two_stores_of_one_project_may_not_nest` sets it) has
    `tcw capabilities add x` and `tcw taxonomy add t` each refused with exit 3,
    the message saying `both stores are project '<id>''s` and naming
    `taxonomy.path` and `capabilities.path` in that project's configuration.
14. UC-4: in two repositories, `workspace` and `app`, with `app`'s
    `work.path` set to `tcw://workspace.path/docs/app/work` (a sibling of the
    workspace's `docs/work`), `tcw work new "x"` in `app` and in `workspace`
    both succeed.
15. A parent that is not on this machine: `chi` names `parents: [par]` with no
    `par` found; `tcw capabilities add x` in `chi`, with its own default store,
    is not refused by this check.
16. Every existing test in `tests/test_store_addresses.py` and
    `tests/work/test_validate_work.py` that checks a shared-folder finding
    passes unchanged.
17. The store-layer check catches a wrong declaration: in F-caps, with
    `capabilities add`'s declaration patched to `stores_written=()`,
    `tcw capabilities add do-thing` in `chi` still exits 3 with the same
    message and both repositories unchanged; the same holds in F-work for
    `work new` patched to `()`. With the dispatcher's check left in place and
    the declaration correct, the store-layer check runs no second scan (a
    counter on the rule's function reads 1 after the command).
18. Two repositories side by side, `a` listing `children: [b]` and `b`
    listing `parents: [a]`, each with `capabilities.path: ../shared` (one
    folder beside both, outside each project's root): `tcw capabilities add
    x` in `a` exits 3, and the message names both `a`'s and `b`'s
    configuration.
19. A test fails if any module outside `tcw/migrate/` passes `exempt=` to
    `require_clear`, or passes a reason other than `"migrate"`.
20. Web app: in F-caps served from `chi`, a write refused, then `chi`'s
    `capabilities` block removed while the server runs, then the same write
    succeeds (the cleared stores are remembered per request, not per
    server).

## Risks

- **A write refused that was fine before.** Any family that `tcw validate`
  already fails for a shared folder now has its writes to that store refused.
  That is the point, but a family that has lived with the error will meet it
  on its next write. The message names the key to change.
- **The healthy side is refused too** (Design 2). A parent pointed into by a
  misconfigured child cannot write that store until one of them is fixed.
  Accepted: TCW cannot tell which project is the folder's rightful one, and
  the fix is one line in either configuration.
- **The registry cannot be built** (a broken parent link): today a write
  command meets that error when it opens its store; the check meets it first,
  with the same error, since both read the registry the same way. The plan
  confirms the error and exit code a write command gives is unchanged.
- **A missed writer.** A command with no declaration fails the parser test.
  A command that declares `()` but writes a store is caught at run time by
  the store-layer check, if its write goes through one of the methods
  Design 5 lists; a write made around those methods (a direct file write in
  `tcw/rewrite.py`, `tcw/convert_records.py` or `tcw/move.py`) is caught only
  by a correct declaration. The plan lists those direct writers.
- **The message names the wrong project to fix.** The rule for "the cause"
  (Design 2) is a guess from the configuration: a store deliberately kept in
  a separate repository (`repository` key) lies outside its project and so
  counts as a cause. Where the guess does not settle it, the message names
  both configurations rather than one.
- **Cost on a large family.** One configuration read per project per write
  command. The plan measures it on a parent with five children.

## Notes

- The finding (TCW-118 round 1, slice 2, finding 2) asked for a test of a
  child whose capabilities path is its parent's: criteria 1 and 2.
- Exit 3 matches the ownership refusal of the same family of problems
  (`change-objects-only-in-the-project-that-owns-them`). The web answer is
  `409`, the existing answer for `Refused`, not the ownership check's `403`:
  the request is refused by a fixable configuration, not by who owns the
  object.

## Autonomous decisions

Each question was put to two read-only advisors: advisor 1, a separate Opus
agent, and advisor 2, Codex.

- **Q1 — Refuse the parent side too, not only the project that points into
  another's folder?** / Advisor 1: yes / Advisor 2: yes / Chosen: refuse
  both sides (Design 2) / Why: the rule cannot tell which project rightly
  owns the folder, `tcw validate` already reports it from both sides, and
  the message now names the configuration to fix, so the healthy side is
  told where to look.
- **Q2 — Refuse writes when a project's own stores nest inside each other?**
  / Advisor 1: yes / Advisor 2: yes / Chosen: refuse (Design 2, AC 13) /
  Why: it is the same rule `tcw validate` applies, and a write into a nested
  store mixes two kinds of records in one folder.
- **Q3 — Put the check in the CLI dispatcher, before any write?** / Advisor
  1: accepts, and asks for a second check in the store layer to catch a
  command whose declaration is wrong / Advisor 2: accepts, and asks that
  every command declare its stores explicitly, including "writes no store",
  since a test that only checks writers declared something cannot catch a
  writer labelled as writing nothing / Chosen: both adopted — every leaf
  declares `stores_written` (Design 3), and `require_clear` checks again in
  the store layer's write methods (Design 5), with `tcw migrate`'s
  exemption a named argument confined to `tcw/migrate/` / Why: the
  dispatcher gives one early refusal for every command; the explicit
  declarations make a forgotten one visible; the store-layer check catches
  a wrong declaration and Python calls that bypass the dispatcher. Advisor 1
  also asked that the message name which project's configuration causes the
  overlap (Design 2); adopted.

## QA plan (to post)

QA plan

What changes: when two related TCW projects are set up so that one of them
keeps its records in the other's folder, TCW now refuses to add, change or
delete records there, instead of quietly changing the other project's records.
Commands that only read are unchanged.

Environment: a machine with this version of `tcw` installed, `git`, and two
scratch folders side by side, `par` and `chi`, each turned into a project with
`git init` and `tcw project new --id par` (or `chi`). In `par/.tcw/tcw-config.yaml`
add `children: [chi]`; in `chi/.tcw/tcw-config.yaml` add `parents: [par]` and
`capabilities:` with `path: tcw://par.capabilities.path/`. In `par`, run
`tcw capabilities add keep-me "Keep me"`. No accounts or Jira needed.

Scenario 1 — adding a record in the misconfigured project is refused. In
`chi`, run `tcw capabilities add do-thing "Do thing"`. Expected: exit code 3, a
message naming project 'chi', project 'par' and the shared folder, and saying
the overlap comes from the `capabilities.path` setting in `chi`'s
configuration file (with that file's path); no new folder appears in
`par/docs/capabilities`.

Scenario 2 — deleting is refused. In `chi`, run `tcw capabilities rm keep-me`.
Expected: exit code 3, the same kind of message, and `par/docs/capabilities/keep-me`
still exists.

Scenario 3 — the other project is refused too. In `par`, run
`tcw capabilities add other "Other"`. Expected: exit code 3, a message naming
'par' first, and still pointing to `chi`'s configuration as the place to fix
it. Then remove the `children:` line from `par`'s configuration and run it
again: it succeeds.

Scenario 3b — one project's own folders nested. In a third scratch project,
set `taxonomy:` with `path: docs/capabilities/terms` in its configuration and
run `tcw taxonomy add t`. Expected: exit code 3, a message saying both stores
are that project's and naming `taxonomy.path` and `capabilities.path` in its
configuration.

Scenario 4 — other kinds of records still work. In `chi`, run
`tcw work new "Try it"`. Expected: it succeeds, since the work folder is not
shared.

Scenario 5 — reading still works. In `chi`, run `tcw capabilities list` and
`tcw validate`. Expected: the list prints as before; `tcw validate` reports the
shared folder as an error, exactly as before this change.

Scenario 6 — the web viewer. In `chi`, run `tcw serve`, open a capability and
try to save a change. Expected: the save is refused with a message naming both
projects; nothing in `par` changes. Viewing pages works as before.

Scenario 7 — fixing the setting lifts the refusal. Remove the
`capabilities:` block from `chi`'s configuration and run Scenario 1 again.
Expected: it succeeds and writes into `chi/docs/capabilities`.

Not tested here: a project on another machine, and a Jira-backed work store
(covered by automated tests).
