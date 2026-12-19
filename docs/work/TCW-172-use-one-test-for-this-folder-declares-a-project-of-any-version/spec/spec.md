# Spec — One test for whether a folder declares a TCW project

## Capability changes

None: no behavior changes for a user.

## Problem

Three functions answer whether a folder declares a project of any version: `_declares_a_project` (`tcw/store/project.py:304`), `holds_project` (`tcw/migrate/legacy.py:840`) and the loop of `find_marker` (`tcw/project_files.py:147`). TCW-171 changed what counts as a 3.x project and had to change each. They differ in one wanted way: `tcw migrate` takes any root `tcw-config.yaml` for a 3.x project, as 3.x did, where the rest of TCW asks whether it is another tool's file. `find_marker` has an option for that, `any_root_file`.

## Goals

- One function in `tcw/project_files.py` answers the question, with `any_root_file` as the one difference.

## Non-goals

- Changing which folders count for `tcw migrate` or for the rest of TCW, but for the case under Design.

## Design

`project_kind(folder, any_root_file=False)` returns what `find_marker` finds in one folder: `V4`, `V3`, `UNREADABLE` or None. `declares_project(folder, any_root_file=False)` is whether that is `V4` or `V3`. `find_marker` calls the first; the callers of the two other functions call the second, `tcw migrate` with `any_root_file=True`; the two functions go away.

One case changes: a folder named `.tcw` is never a project. `holds_project` took a project's own `.tcw/` for a 3.x project, because it holds a file named `tcw-config.yaml`.

## Abstraction litmus test

No new operation: recognising a project's folder is outside the store interface.

## Use cases

- None: no case behaves differently, but for a path that names a project's own `.tcw/` folder.

## Acceptance criteria

1. `_declares_a_project` and `holds_project` are gone, and no other function in `tcw/` tests for both files.
2. The tests of the lookup, of worktrees and of `tcw migrate` pass unchanged.
3. Each kind of folder gives the answer it gave before: a 4.0 project, a 3.x project, another tool's file, one that cannot be parsed, both files, none, and `.tcw/` itself.

## Risks

A difference between the old functions that no test shows. Criterion 3 compares them one by one.
