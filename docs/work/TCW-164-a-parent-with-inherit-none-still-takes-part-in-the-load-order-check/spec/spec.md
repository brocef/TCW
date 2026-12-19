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

`load_order_of` merges all links first, as today. Only when that fails does it merge again without the links that pass nothing. When that succeeds it is the order, with no warning; the projects reached only through the links left out come before all others, in depth-first order, where they can overrule nothing. When it fails too, the result and the warning are today's.

Merging without them from the start would be simpler, and would change the order in projects that have no conflict today, and so perhaps a value they inherit. That is not wanted in a correction.

## Abstraction litmus test

The function takes the links and is the same for every store. No new operation.

## Use cases

- **UC-4 (a planning workspace):** the parent that passes nothing.
- **S-9 (upgrades):** only a project that has the warning today can see another order.

## Acceptance criteria

1. The project above: no warning, and x comes before y for `app`.
2. All IDs are still in the order, each once, `app` last.
3. The conflict is between two links that pass something: the warning and the order are today's.
4. A project with `inherit: none` and no conflict: the order is today's.
5. The link with `inherit: none` is in an ancestor and not in the project itself: as in 1.
6. A loop through such a link is still an error.

## Risks

Inherited values change in a project that has the warning today, to those its parents' order asks for. The release note says so.

## Added 2026-12-18

The design above was built and taken back out. `tcw migrate` asks `load_order_of` whether there is a conflict, and uses the answer to decide in which order it writes a converted project's parents (`order_keeping_values`, `tcw/migrate/config.py`); a 3.x `upstream` becomes a link with `inherit: none`, so the case is common there. With the new order nine tests of `tests/migrate/test_migrate_extends.py` fail: lists are no longer reordered, and predictions for related projects change.

The design has to say which order `tcw migrate` compares with, for the project itself and for those below it, and how a predicted order stays the one TCW then uses. The code is on the branch `fix/load-order-none`.
