# Spec — Write a manifest entry for a project that only the references name

## Capability changes

None.

## Reproduction

`a` (3.x) extends the taxonomy of its parent `n`, and a term of `a` names `till`, a term of `n`'s parent `y`. The run writes `y.taxonomy/till`, which is right. Run on 2026-12-19 on main at 309fc2fec, each with exit code 0:

- `y` is beside `n`, in a folder that is not near `a`. `tcw validate` in `a` gives "project 'y' is not on this machine" for each reference: 0 errors, 2 unresolved. TCW 3 resolved them.
- `y` is beside `a`, and the manifest of `a`'s other parent `m` places `y` at a folder that holds another project: 2 errors, with `m` listed first or last.
- `y` is beside `a`, and no manifest misplaces it: no finding.

The request describes the second case. The first needs no mistake by anyone.

## Problem

TCW 4 asks where a reference's project is from the project that holds the reference: its own manifests, those of its relatives, the search from its folder. The run knows where the project is, since it read the term there. It writes a manifest entry only for a project that `a` names as a relation or in an `extends`.

## Goals

A reference that the run writes is found again after the run.

## Non-goals

- References that were in TCW 4 form before the run.
- Overrides. TCW 4 finds what they override by its path, and looks no project up. Checked: there is no such finding.
- References in Jira tickets, which are written and never looked up by the run.

## Design

1. The run knows the full identifiers it wrote (`StorePlan.owners`). For each project they name, other than `a` and those that have had their own decision already, and that the family placed on this machine, the run asks where TCW 4 will look.
2. No entry is written when TCW 4 would find the folder the run read without one. That is so when the search from `a` finds that folder, or a manifest that TCW 4 reads before the search names it, and neither names another folder: TCW 4 refuses to choose between a manifest and its search.
3. A 3.x project above or below `a` that places the project by its `repository` counts as such a manifest. Its own run writes that entry. A sibling does not count, since TCW 4 does not read its manifest from `a`.
4. Otherwise the entry is written by the rules that a relation's entry follows (M1 to M6). Where those would stop the run (B3 for a `#` in the address, B13 for a folder that is taken), the run writes the folder it read in the personal manifest instead, and says so (A14). An entry that is there only for a reference never stops a run.
5. In a linked git worktree, TCW 4 reads a path that leaves the worktree from the same place in the main checkout. The path is written so that it leads to the project from there, and so also once the branch is merged. A project kept beside the worktree, in a set of copies, keeps the short path (`../y`): others have it beside their checkout. This holds for every entry the run derives from a folder, those for relations included: they had the same fault before.
6. The manifests are finished after the stores are planned.

## Abstraction litmus test

No operation is added or changed. A manifest says where projects are on this machine, which concerns folders only.

## Use cases

- **UC-3, UC-4, S-9:** a project that uses terms of an ancestor further up, when the ancestor is not near it.
- **UC-6:** a project that is not on this machine gets no entry, since the run read nothing of it.
- **Other cases:** nothing changes.

## Acceptance criteria

1. In the first two layouts of the reproduction, in both orders of the parents, `tcw validate` in `a` has no finding after the run, and the manifest has an entry for `y`.
2. In the third, no entry for `y` is written.
3. Where the manifest of `n` places `y` already, no entry is written.
4. A reference in a term's fields, in a link in a text, and in a `capabilities.yaml` counts alike.
5. A second run changes nothing.
6. No run that went through before stops, and none whose result `tcw validate` accepted is worse, in a linked worktree too.

## Risks

- A project that is still 3.x and gets an entry makes `tcw validate` report an error until it is migrated, where a reference to it was "unresolved" before. A relation's entry does the same, and the run names the project (A8).
- The entry is in the shared manifest and is a relative path. It holds on another machine where the folders lie the same way, as for every entry that the run writes.
