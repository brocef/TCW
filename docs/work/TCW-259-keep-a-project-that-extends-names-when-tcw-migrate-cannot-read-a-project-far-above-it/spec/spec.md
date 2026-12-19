# Spec — Keep a project that extends names when tcw migrate cannot read a project far above it

## Capability changes

None. The record of `tcw migrate` already says that what a project extends becomes a parent.

## Reproduction

On 2026-12-18, with the code of `main`. `n0` has the upstream `n1`; `p` has the upstream `n0` and the children `c0` and `c1`; `c0` has `taxonomy.extends: [c1]`. All are 3.x projects. `tcw migrate` in `c0`, before the others, writes `parents: [p]`, reports nothing about `c1`, and exits 0. After all are migrated `tcw validate` passes. With the parents migrated first, `c0` has `p`, and `c1` with `inherit: [taxonomy]`.

## Problem

`_classify` in `tcw/migrate/config.py` first asks whether a parent already passes on what the entry names. When a project in that graph was not read (`self.absent`), it looks the project up so that a blocker says why, and returns. `n1` is there and has no problem, so there is no blocker: this run does not read it because it is reached only across an upstream entry (TCW-211). The function returned all the same, without the link and without a word.

Migrating the parents first does not always help. A run never goes past an upstream entry of the project it migrates (`_walk_to` in `tcw/migrate/family.py`). So with an upstream `u` of `c0` itself, and any parent of `u`, the link is lost in both orders.

## Goals

- An `extends` entry becomes a parent, or a message says why not.

## Non-goals

- Reading such far projects, which is TCW-211.

## Design

When a project of the graph was not read and nothing stops the run, the entry is converted as if no parent passed it on. Should one of the unread projects pass it on after all, the link is one more than needed. It brings in no project more. It can change which project wins where two give the same thing: the load order may have no solution with it, and `tcw validate` then warns. The link left out takes something away, with no warning at all.

A blocker in its place would stop a run that can be done right.

A related 3.x project is converted the same way to predict its links. When it extends a project that is not on this machine, the run now stops and says so (B5), as it already does where no project is unread.

## Abstraction litmus test

No new operation. `tcw migrate` converts files of the repository.

## Use cases

- **UC-3, UC-4:** families with several levels, migrated one project at a time in any order.
- **S-9 (upgrades):** a project already migrated may lack a parent. The release note says what to compare.

## Acceptance criteria

1. The reproduction: `c0` has the same parents in both orders, for `taxonomy` and for `capabilities`.
2. The same when `n1` is not on this machine, and when the unread project is the parent of an upstream of `c0` itself.
3. Where a blocker says why a project could not be read, the run stops as today.
4. Every other test of `tcw migrate` passes unchanged.

## Risks

A link that is not needed takes part in the load order, so another project can win than would without it, whichever project is migrated first. `tcw validate` warns once all are migrated when no order keeps every list; the run itself cannot know.
