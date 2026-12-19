# Spec — Make tcw migrate stop where TCW 4 refuses the place a migrated relative's manifest gives

## Capability changes

None.

## Reproduction

`ws/a` (3.x) has the parent `ws/m` (4.0), whose parents are `g` and `x`. Run on 2026-12-19 against commit cbe5ba6f6, asking TCW 4's registry and migrate's family for the same project `x` from `m`:

| The entry for `x`                              | TCW 4                                                 | migrate                   |
| ---------------------------------------------- | ----------------------------------------------------- | ------------------------- |
| names a folder that declares `other`           | fails: "which declares 'other', not 'x'"              | takes that folder as `x`  |
| is in `g`'s manifest, and the search finds `x` elsewhere | fails: "is found at … by the search … but … places it at …" | takes the manifest's |
| the same, and the entry's folder is empty      | fails the same way                                    | B5, "not on this machine" |
| is `~name/x` in a personal manifest, for a user that does not exist | fails: cannot find the home folder | passes the entry over and searches |

## Problem

`_decide` (`tcw/migrate/family.py`) takes the first entry for a project and asks only whether some project is in its folder. TCW 4 (`FsProjectRegistry._answer` and `_entry_answer`, `tcw/store/project.py`) also asks which project it is, and, when another project's manifest decided, whether the search agrees. `manifest_layers_4` leaves out an entry whose path cannot be expanded.

## Goals

Migrate does not place a project where TCW 4 refuses to, and says which entry to correct.

## Non-goals

- The manifests reached only in passing: TCW 4 passes over a wrong entry there, and so does migrate.
- TCW-217, TCW-221: which of two copies of a member is read, and the order of children.

## Design

1. An entry whose folder holds another project, in either form, or files that are no project, or whose path cannot be expanded, is a problem of the manifest. Like a manifest that cannot be used (TCW-218) it is blocker B5, naming the file and what is wrong, and the project is not placed. A folder that holds the project in 3.x form is accepted, as today. One that is absent or empty stays "not on this machine". The folder is read by TCW 4's own rules, so a configuration that cannot be read, or of a version this TCW does not know, is a problem too.
2. When an entry of another project's manifest decides, and the search from the asking project finds the project in another folder, the place is a conflict: blocker B20, whose remedy is the one it has today, an entry in the asking project's manifest. The same place in two checkouts of one repository agrees, by TCW 4's own function. Only a copy that TCW 4 can read counts as found.
3. Such a problem stops the run when TCW 4, run in the active project, will follow that link: the parents of the project and of its ancestors, its children and theirs. The parents of an upstream project are not checked, as before: the walk ends at an upstream entry. Any other, such as a child of an ancestor, stops it only when the conversion needs that project. Two things stop the run whoever asks, as before: a manifest that cannot be used (TCW-218), and one project that two manifests place in two folders (TCW-166). A wrong entry in the manifest of a project below is passed over when the question is about an ancestor, since TCW 4 walks up first. (Added by review round 1, which found runs stopped by an entry that nobody asks for.)
4. The active project itself is looked for nowhere, so no entry for it is judged.

## Abstraction litmus test

No operation is added or changed. The migration is of a filesystem project's own files.

## Use cases

- **UC-3, UC-4:** families migrated one project at a time.
- **Other cases:** a project without migrated relatives asks none of these questions.

## Acceptance criteria

1. In each row of the table the run records the blocker named in the design, with the manifest's path, and does not place `x`. Asked the same, TCW 4 fails.
2. An entry of the asking project's own manifest decides though the search finds another folder, as in TCW 4.
3. A 3.x copy of `x` in the entry's folder is accepted.
4. Every test of `tcw migrate` that passes today passes.
5. A run that TCW 4 has nothing against goes through: a 3.x copy that the search finds, an entry for a project that is neither followed nor needed, an entry for the active project.

## Risks

- A run that went through by chance stops. TCW 4 would have refused the result.
