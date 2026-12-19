# Spec — Leave a parent that passes nothing out of a load-order conflict

## Capability changes

Changed: `cli/read-ancestors-in-one-load-order`, which says when the order cannot be kept.

## Reproduction

On 2026-12-18, with the code of `main`.

`a` lists its parents as x, y. `z` lists them as y, x. `app` lists `a`, and `z` with `inherit: none`. `tcw validate` in `app` warns that no order keeps every project's own order and that it uses the depth-first order. Nothing reaches `app` through `z`, so the conflict has no effect.

## Problem

`load_order_of` (`tcw/store/base.py`) merges the lists of every parent link, whatever the link passes. A planning workspace, the case the guide gives for `inherit: none`, can so force the depth-first order on a project that takes nothing from it, and with it other values for what the project does inherit.

## Goals

- A conflict that only a link with `inherit: none` takes part in gives no warning, and the order the other links ask for is used.

## Non-goals

- Links that pass some kinds and not others. There is one load order for all kinds, by design.
- Finding the projects: one behind `inherit: none` is still placed, read and part of the family.

## Design

`load_order_of` merges all links first, as today. Only when that fails does it merge again without the links that pass nothing. When that succeeds it is the order, with no warning; the projects reached only through the links left out come before all others, in depth-first order, where they can overrule nothing. When it fails too, the order is today's, and the warning names the conflict of that second merge: the first merge may have failed at links that pass nothing, where there is nothing to mend. The one list to reorder that the warning suggests is one that ends the warning, by either merge. When only the second merge then succeeds, the warning says that the order keeps every other project's order of the parents that pass something.

Merging without them from the start would be simpler, and would change the order in projects that have no conflict today, and so perhaps a value they inherit. That is not wanted in a correction.

### `tcw migrate`

`tcw migrate` asks the same function whether a converted project's parents conflict, and reorders the list when that ends the conflict and changes no order. A 3.x `upstream` that passes nothing becomes a link with `inherit: none`. With this change such a link causes no conflict, so there is nothing to mend, and the list is written as it was converted. The migration's code does not change: it compares and predicts with the one function that TCW then loads with, so a prediction stays right.

A first build was taken back because nine tests of `tests/migrate/test_migrate_extends.py` failed. They made their conflicts with upstreams that pass nothing. Their families now pass capabilities, so the conflicts are real, and every order the tests expect is the one they expected before. One test was about such an upstream itself, and now expects the list as converted, with no warning.

## Abstraction litmus test

The function takes the links and is the same for every store. No new operation.

## Use cases

- **UC-4 (a planning workspace):** the parent that passes nothing.
- **S-9 (upgrades):** only a project that has the warning today can see another order.

## Acceptance criteria

1. The project above: no warning, and x comes before y for `app`.
2. All IDs are still in the order, each once, `app` last.
3. The conflict is between two links that pass something: the order is today's, and so is the warning when no link passes nothing. With such a link elsewhere, the warning names the conflict between the links that pass something, and following its suggestion ends it.
4. A project with `inherit: none` and no conflict: the order is today's.
5. The link with `inherit: none` is in an ancestor and not in the project itself: as in 1.
6. A loop through such a link is still an error.
7. `tcw migrate` of a project whose only conflict is with an upstream that passes nothing: no D8, the parents as converted, and `tcw validate` has no warning.
8. `tcw migrate` with conflicts between links that pass something: the lists, reports and predictions are today's.

## Risks

Inherited values change in a project that has the warning today, to those its parents' order asks for. The release note says so.
