# Spec — List the projects that are here when a --scope view covers a missing parent

## Capability changes

Changed: the six records that describe `list`, `search` and `show` on the two axes, and `tcw.capabilities/web`.

## Reproduction

Checked on 2026-12-18 on main (`dfff08322`). `app` has `parents: [core]` and `children: [kid]`; `kid` has `parents: [app]`; `core` is not on this machine. In `app`:

- `tcw capabilities list --scope up`, `down` and `all` print nothing and exit 7, naming `core`. So does `tcw taxonomy list`.
- `tcw capabilities list --scope down --project kid` exits 0, prints nothing, and warns that `kid` is unavailable, though `kid`'s files are here and the same command without `--scope`, run in `kid`, lists them.

## Problem

There are two, and the ticket names the first.

1. `docs/development/use-cases.md`, UC-6, says that a view with `--scope` that covers a project that is not here exits 0. TCW-113 Design 4.9 chose exit 7 for the one case where the missing project is a parent of the project the command runs in. The document never took that in, and it contradicts itself: its requirement on inherited objects says exit 7.
2. The ticket's reason for the work is that "someone without the parent checked out cannot list a child project's capabilities from the project above it, even when the child is on the machine". `--project` exists for that, and it answers with an empty list.

## Goals

- `--scope down --project <child>` lists the child's own entries when what it inherits is missing.
- UC-6 says what the wider views do when the project's own parent is missing, and why.

## Non-goals

- Listing partial rows under `up`, `down` or `all` without `--project`. See "The choice".

## Design

**The choice.** The views without `--project` keep exit 7. Such a view says more than which entries exist: which are the same entry (one row for an entry and its overrides), which override which, and what status each project gives. All three come from views that cannot be built. Read from the declarations alone, some rows would be wrong, not only incomplete:

- `app` has a complete `abc` with the status Missing. `kid` overrides it with a description. With `core` here, `--scope down` prints one row, `app`'s, overridden by `kid`'s, and says that `kid` inherits the status Missing. From the declarations alone it prints two rows, says that nothing overrides `app`'s, and gives `kid` no status, though all the facts are on this machine.
- `--scope up` would print what `--scope own` prints, with the parents' entries left out, and exit 0. A person or an agent that looks there for an entry that already exists would conclude that there is none.

**D1.** When `--project` keeps one project and that project's view cannot be built because something it inherits is missing, its own entries are read from their own declarations alone, marked `partial`, with the warning `--scope own` gives in that project: "showing only the declarations of project 'kid' itself". Exit 0. Nothing is grouped under `--project`, so no row can be wrong. An entry whose file cannot be read still makes the project unavailable, as now.

**D2.** `show` with the same `--project` prints such an entry, marked partial, with the same warning. In the web app, the same list shows the rows, and the page of one of them, opened from that list, is marked partial with the reason, as TCW-247 makes the project's own. It stays read-only, as every other project's. Without `--project`, `show` of another project's entry by its full identifier still exits 7, which TCW-112 chose (its acceptance criterion 26): there it answers with the entry as its owner sees it, or not at all.

**D3.** UC-6 states the exception and the reason, names `--scope own` and `--project` as what still works, and loses its known gap. The guides say the same where they speak of `--scope up` alone.

## Abstraction litmus test

No new operation. Any store that keeps declarations per project can list one project's own.

## Use cases

- **UC-6** is the case, changed as D3 says.
- **UC-4** (several repositories, nobody has all): the person with `app` and `kid` but not `core` can now list `kid` from `app`.
- **UC-3** (one repository with several projects): the missing parent is rarer there; the same rule holds.
- **S-4** (a fresh clone in CI): a script that checks exit codes sees one change, a list where an empty one was, still with exit 0 and a warning.

## Acceptance criteria

With `app`, `kid` and the missing `core` above, on both axes:

1. `list --scope down --project kid` prints `kid`'s own entries, warns once that only the declarations of project `kid` are shown, naming `core`, and exits 0. With `--json` each record is `partial` and has no `overrides`, and `projects` does not call `kid` unavailable.
2. `search` with the same options finds them, and `show` prints one, marked partial. `show` by full identifier without `--project` still exits 7.
3. `--status`, `--namespace` and `--label` still filter such a list.
4. `list --scope up`, `down` and `all` without `--project` still exit 7 and print nothing.
5. A `kid` with an entry file that cannot be read is still called unavailable, with the file named.
6. In the web app, the same list and the page of one of its entries show them, the page marked partial with the reason and with no Edit button.
7. UC-6 and the guides say the above and no longer contradict themselves.

## Risks

- The ticket's first wish, a wider view of what is here, is not granted. The ticket names this alternative itself. Brian can ask for it; its smallest sound form would be separate partial rows that leave out `statuses` and `overridden-by`, for `down` only.
