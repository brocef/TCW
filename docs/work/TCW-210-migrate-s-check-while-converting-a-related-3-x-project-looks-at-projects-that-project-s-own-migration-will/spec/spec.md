# Spec — Predict a related project's parent order from what its own run will see

## Capability changes

None. The record of `tcw migrate` does not describe how it predicts.

## Problem

When `tcw migrate` converts a project, it predicts the parents of each related project that is still 3.x, and their order. It predicts a reorder only when that changes no value in any project below the related one. For this it looked at every project that the current run had placed (`_keep_every_order` in `tcw/migrate/config.py`).

The related project's own `tcw migrate` sees fewer projects: its parents, its children and theirs, and never a project that has it as an upstream. So it reorders where the prediction says that it keeps its list. The run then reports a load-order conflict (D8) that will not be there.

TCW-165 found this in one random family. With links that pass something, it shows in 1 of 1,155 and 1 of 2,363 runs, once TCW-211 is in. On 2026-12-19: `low` has the upstreams `mid` and `top`, and `mid` has the parent `top`. `app` has the upstreams `mid` and `low` and the child `kid`, and `kid` has the upstream `mid`. The run in `app` reports D8. `low`'s own run reorders its list, and `tcw validate` in `app` then gives no warning.

## Goals

- The predicted order of a related project's parents is the one that its own run writes.

## Non-goals

- TCW-212 and TCW-213: what the related project's run sees only because the current project was migrated first, and its own second rounds. No family of the two sets shows them.

## Design

For a related project, only those projects below it count that the walk of its own run places. That walk starts from its own folder and its own file, as `recheck` already does (TCW-165). For the project being migrated nothing changes: there, every project below counts.

`recheck` still withdraws a predicted reorder when the related project's own run would not make it.

## Abstraction litmus test

No operation is added or changed. `tcw migrate` converts files of a repository.

## Use cases

- **UC-3, UC-4:** a library used by several projects, migrated after one of them.

## Acceptance criteria

1. The family above: no D8 in `app`'s run, `low` ends with `top`, `mid`, and `tcw validate` in `app` gives no warning.
2. In random families, each order that a run names is the one that `tcw validate` names after all are migrated, at least as often as before, and no single run is worse.
3. Every other test of `tcw migrate` passes unchanged.

## Risks

- One more walk for each related project whose list conflicts. Such projects are few.
