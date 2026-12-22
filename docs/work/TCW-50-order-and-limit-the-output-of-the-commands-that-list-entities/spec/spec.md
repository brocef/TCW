# Spec — Order and limit the output of the commands that list entities

Revised on 2026-12-22 for TCW 4. The spec of September was written for TCW 3; it is in this file's history. What Brian decided then still holds, except the two points he decided anew on 2026-12-22: there is no limit unless `--limit` is given, and what is said about the count follows `gh` (D5).

## Capability changes

Changed: the records of the commands that change, listed in `capabilities.yaml`. None is new.

## Problem

- `tcw work list` prints items in one order: by folder name in a project that keeps its work in files, by creation in one that uses Jira (`tcw/work/jira/jql.py:22`). Nobody can ask for the newest first, the most urgent, or the cheapest.
- Every listing prints everything. This repository's `tcw work list --all` gives more than 200 lines, and an agent that runs it pays for each.

## Goals

- `tcw work list` can be sorted by creation, priority, effort or title.
- Every command that lists items, entries or tickets can be limited.
- A command run without the new options prints what it prints today.

## Non-goals

- A default limit, or one kept in the configuration.
- Asking for the rows after the first ones. `--limit -1` gives all of them.
- Sorting the other listings, more keys, several keys at once, and short forms of the options.
- `tcw work tags list`, `tcw project list`, `tcw capabilities drift` and `tcw validate`: a short set a project chose, or a report that must be whole.
- The web app, which sorts for itself.

## Design

**D1. Sorting.** `tcw work list --sort <key> [--order asc|desc]`.

| Key        | Ascending means     | Without `--order` |
| ---------- | ------------------- | ----------------- |
| `created`  | oldest first        | descending        |
| `priority` | `lowest` first      | descending        |
| `effort`   | `low` first         | ascending         |
| `title`    | A to Z, any case    | ascending         |

An item with no value for the key comes last in either direction. Items that are equal are ordered by identifier, A to Z, in either direction. `--order` without `--sort` is a usage error (exit 2).

**D2. Children stay with their parent.** With `--sort`, an item whose parent is in the same listing and the same project comes after that parent, and children are sorted among themselves. An item whose parent is not listed is sorted as one without a parent. Items that name each other as parents in a circle are each treated as having none, so that none is lost.

**D3. The order between projects** stays the scope's order. Each project's items are sorted by themselves.

**D4. Limiting.** `--limit <n>` on `tcw work list`, `tcw work tickets list`, and `list` and `search` of `tcw taxonomy` and `tcw capabilities`. It keeps the first `n` rows of each project the command covers. `-1` means no limit and `0` no rows. Anything else that is not a whole number above 0 is a usage error.

**D5. What is said.** As `gh` does it, which is Brian's choice of 2026-12-22 at qa. With `--limit`, when standard output is a terminal, a line above each project's rows says how many there are: `Showing <printed> of <total> unfinished work items in <project>`, with `that match your search` when a filter was given, and a blank line on each side. It is on standard output, where the rows are, so nothing can part them. Where standard output is not a terminal, and with `--json`, there are the rows alone and nothing more on standard error than without the option. The first version wrote headings and notes to standard error, where they lost their place as soon as the two streams went to different readers.

**D6. The rows of one project come together.** `tcw taxonomy` and `tcw capabilities` under a wider scope list entries by path, whoever owns them. With `--limit`, they are grouped by the project that owns the row, in scope order, and keep today's order inside each group.

**D7. `--json`** holds the rows that would be printed, in the same order, and its form does not change. `children` and `blocks` of a work item are still worked out from every item.

**D8. Where it is done.** Sorting and limiting work on what a backend's `list` returned. Neither is asked of a backend, so both behave the same for files and Jira, and Jira's own listing is still read whole.

## Abstraction litmus test

No new operation. The model orders and cuts a list of items it was given. "Creation", "priority", "effort" and "title" are properties every backend returns.

## Use cases

- **UC-1**: without the options, nothing changes.
- **UC-3, UC-4** (several projects): D3, D4 and D6.
- **UC-5** (one Jira project shared by several): each project lists its own tickets, as now.
- **UC-6** (a project that is not here): it is named as unavailable, as now, and has no line of its own.
- **S-3** (files or Jira): D8. An item in Jira may have no effort or a priority this project has no word for; it comes last.
- **S-6** (automated runs): exit codes do not change.

The checklist: nothing is written, and no format changes.

## Acceptance criteria

1. Without `--sort`, `--order` or `--limit`, each listing prints what it did, on both streams.
2. Each key gives D1's order, in both directions and by default, with items without a value last and equal ones by identifier.
3. A child comes directly after its parent and that parent's earlier children, whatever its own value. A child whose parent is not listed is sorted alone. A circle of parents loses no item.
4. `--limit 2` over five items prints two. In a terminal the line `Showing 2 of 5 …` is above them; in a pipe there is nothing but the two, and standard error is as without the option. `0` prints none; `-1` prints all.
5. `--limit -2`, `--limit x`, `--sort size` and `--order asc` alone each exit 2 and print nothing on standard output.
6. Under `--scope down`, the limit applies to each project by itself, in the work listing and in both others.
7. `--json` with `--limit` and `--sort` holds the same rows in the same order, and `children` still counts items the limit left out.
8. The same results for a project whose work is in Jira, with no more requests than today.

## Risks

- An agent that is given a limit may take the rows for all there is. In a pipe nothing says that rows were left out. That is `gh`'s behavior too, the guide says it, and there is no default limit.
