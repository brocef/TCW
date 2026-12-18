# Spec — tcw work show of an epic prints no children when all of them are in other projects

## Capability changes

Changed: `tcw.capabilities/work/read-a-work-item`.

## Problem

`tcw work show <epic>` works out `children` and `blocks` from the items of the projects its scope covers, and the default scope is the project itself. When every part of an epic is in another project, it prints `children:` with nothing after it, and nothing says that other projects were not looked at (`_show` in `tcw/work/cli.py`). A planning workspace, whose epics have all their parts elsewhere, meets this on every one of them.

The request suggests "2 more in other projects: --scope down". A number needs the other projects' items to be read. For a child project that keeps its work in Jira that is a network request, and UC-6 says that reading another project's records over the network is never implicit.

## Goals

- `show` under the default scope says when there are child projects it did not look in, and how to include them.

## Non-goals

- Counting what is there, or reading another project under `own`.
- `tcw work list`, and the web app's item page, which has a scope control in view.

## Design

**D1.** When the scope is `own`, with no `--project`, and the item is the active project's, and that project names children, `show` prints one line on standard error:

`note: blocks and children count only the items of 'shop'; --scope down adds its child projects: shop-web, shop-mobile`

The names come from the project's own configuration. No child's items are read and nothing is asked of Jira. (The project's links are read when any command opens it, as before.) The line is printed with `--json` too, where `children: []` misleads in the same way; standard output is unchanged in both forms.

**D2.** It is printed whether or not `children` is empty: a list that holds some of the parts misleads as much as an empty one.

## Abstraction litmus test

No new operation. Any store knows its project's declared children.

## Use cases

- **UC-4** (many repositories with a planning workspace) is the case.
- **UC-3** (one repository, several projects) has the same gain.
- **UC-5** (a Jira project shared by several projects): nothing is asked of Jira, since the names are configuration.
- **UC-6:** a child that is not on this machine is named too. `--scope down` then says that it is unavailable.
- **UC-1, UC-2:** a project with no children prints nothing new.

## Acceptance criteria

1. In a project with children, `show` of one of its items prints the note with every child's ID, on standard error; standard output is as before, with and without `--json`.
2. With `--scope down`, `up` or `all`, or with `--project`, it is not printed.
3. In a project with no children, and for an item of another project, it is not printed.
4. The children's items are not read: with an item in a child that cannot be read, `show` prints the note and no warning about that item, where `--scope down` warns.

## Risks

- One more line on every `show` in a project with children. It is on standard error and short.
