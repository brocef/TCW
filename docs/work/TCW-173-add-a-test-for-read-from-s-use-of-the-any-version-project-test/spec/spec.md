# Spec — Test where a clone goes when a worktree's path lands on a 3.x copy

## Capability changes

None: tests only.

## Problem

`_read_from` (`tcw/store/project.py:1932`) says which folder a manifest entry's relative path is read from, so that `tcw project provision` puts a clone where the lookup will look. It must ask the same question as the lookup (`entry_config_path`): a path that leaves a linked worktree and lands on a project of any version, in a checkout of the entry's repository, is read there. No test covers the 3.x half: with it broken, the suite passes.

## Goals

- A test that fails when `_read_from` and the lookup disagree about a 3.x copy.

## Non-goals

- Changing the rule.

## Design

The layout: a linked worktree away from its main checkout, an entry with a relative path and a repository, and at the place it lands a checkout of that repository that holds a 3.x project. The test compares `repository_path` of the placement with the folder the lookup read the entry at. `placement()` raises there, since a 3.x copy is an error, so the test uses the placement that `entry_elsewhere` gives, which records nothing.

## Abstraction litmus test

No operation changes.

## Use cases

- **S-4 (copies of a checkout: a linked worktree)**, tested and not changed.

## Acceptance criteria

1. The test passes, and fails when the any-version test in `_read_from` is replaced with one for 4.0 alone.

## Risks

None.
