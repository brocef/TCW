# Spec — Report two manifests that place one project at different folders, instead of taking the first silently

## Capability changes

`cli/validate-a-project` gains one sentence: what is said of two such manifests.

## Problem

TCW looks for a related project in the manifests of the asking project and its family, then with a search, and last in the manifests it reaches only in passing: those of the projects that the family's entries place, and so on (`FsProjectRegistry._answer`, `tcw/store/project.py`). In that last step the first entry whose folder holds the project decides. "First" is the order in which the entries happen to be written. If a second such manifest places the project at another folder, nothing says so.

Two copies of one project then exist on the machine, and which one is read can change when somebody sorts a manifest.

## Goals

The user learns that two manifests disagree, which folder is used, and how to decide it.

## Non-goals

- Which entry wins. The first still does.
- The manifests of the family, which have a stated order, and the search, whose disagreement with them is an error already.

## Design

1. When an entry reached in passing decides, the other manifests as near as its own are read on. If one places the project at another folder that holds it too, the lookup gives a warning:

    > `'x' is placed at <folder> by <manifest>, which is used, and at <other folder> by <manifest>; add an entry for 'x' to <personal manifest of the active project> to say which it is`

2. It is a **warning**, not an error. An error would fail `tcw validate` in a project for two files of other projects, where today everything works, and the project may be the right one.
3. The same place in two checkouts of one repository is not a disagreement, as for the search (`_same_place_in_two_checkouts`). An entry with a problem, or whose folder is not on this machine, has no say.
4. A manifest further away has no say: the nearest decides, which is a stated rule (`test_the_nearest_manifest_decides`) and not an accident of the order of writing. (Settled while implementing.)
5. It goes through the registry's list of warnings, which `tcw validate` prints and counts. A third manifest that disagrees adds no second warning for the same question.

## Abstraction litmus test

No operation is added or changed. Manifests belong to the layer that places folders on a machine.

## Use cases

- **UC-3, UC-4:** families of projects with manifests of their own.
- **UC-1, UC-2, UC-5:** no manifest is reached in passing.
- The checklist's question of linked worktrees is settled by Design 3.

## Acceptance criteria

1. Two manifests reached in passing that place `x` at two folders, each holding it: `tcw validate` gives one warning that names both manifests and both folders, and exits as it did without it. The folder used is the one used today.
2. The same with the entries written in the other order: the other folder is used, and the warning says so.
3. An entry for `x` in the active project's own manifest: no warning, whichever folder it names and however many projects of the family ask for `x`. Nor for a manifest one step further away.
4. No warning when both name one folder, when the second names a folder that is absent or holds another project, or when the two are one place in two checkouts of a repository.
5. `tcw show` and other commands that read `x` work as before.

## Risks

- A lookup that ends in passing manifests now reads all of those that are as near as the one that decides. It happens only when the family's manifests and the search have found nothing.
