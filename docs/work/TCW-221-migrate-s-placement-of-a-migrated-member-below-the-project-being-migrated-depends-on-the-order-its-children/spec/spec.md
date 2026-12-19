# Spec — Place a migrated child the same way whatever the order of the children

## Capability changes

None.

## Reproduction

The layout of TCW-165's `review/round-2-evidence/b20probe.py`: `a` (3.x) has the children `s` and `m`, the upstream `x`, and `capabilities.extends: e`. The manifests of `x` and `e` place `z` in two folders, and `m` has the parents `a` and `z`. Run again on 2026-12-19 on main at 0cb8dd4f6:

- children listed `s`, `m`: B20 for `z`.
- children listed `m`, `s`: no blocker.

By TCW-166's rule B20 is right in both.

## Problem

`Family._links_of` (`tcw/migrate/family.py`) gives a 3.x project's `parent` and `upstream` entries until its links are predicted, and the predicted ones after. The second list also holds the projects that its `extends` entries name. Which list a placement is made with depends on when the walk gets there. TCW-261 added those projects for one question only (`_parents_of`). The second cause was found while the tests were written: `_settle` looks at each link once, when its project is reached, and a manifest reached later is never compared.

## Goals

One answer, whenever it is asked.

## Non-goals

- Every case in which the order of the children decides. Where the search from one child and the manifest of another disagree, it still does; that is an item of its own.

- TCW-210 to TCW-213: what the prediction itself leaves out.

## Design

1. Until it is predicted, a 3.x project's links are its `parent` and `upstream` entries and the projects its `extends` entries name, each of which becomes a parent link. This holds for the active project and for related ones, so the second families that TCW-165 builds follow the same rule.
2. `_parents_of` needs no case of its own any more.
3. When a walk places more projects, the links looked at so far are compared again.
4. A project that one relative finds nowhere (`absent`) is looked for through the others too, until a walk has heard every relative. An absent entry of the active project itself stays final: it decides in TCW 4 also when its folder holds nothing, and it holds the repository to fetch from.

## Abstraction litmus test

No operation is added or changed. The migration is of a filesystem project's own files.

## Use cases

- **UC-3, UC-4, S-9:** families migrated one project at a time, with an `extends` that names a project which is not a parent.
- **Other cases:** without `extends` nothing changes.

## Acceptance criteria

1. Both orders of the reproduction give B20 for `z`, through `tcw migrate`.
2. With one of the two manifests corrected, both orders go through.
3. Every test of `tcw migrate` that passes today passes.
4. A child that finds a project nowhere does not hide another child's entry for it, in either order.

## Risks

- TCW 4 does not refuse the reproduction's layout: it takes the place it reads first. B20 stops there by TCW-166's decision, since the result depends on an order this run cannot know. This item does not change that decision.
- A run that went through by the order of its children stops. TCW 4 could have read either manifest first.
