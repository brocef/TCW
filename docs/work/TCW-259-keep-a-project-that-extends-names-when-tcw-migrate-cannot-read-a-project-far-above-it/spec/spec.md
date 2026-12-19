# Spec — Keep a project that extends names when tcw migrate cannot read a project far above it

## Capability changes

None. The record of `tcw migrate` already says that what a project extends becomes a parent.

## Reproduction

On 2026-12-18, with the code of `main`. `n0` has the upstream `n1`; `p` has the upstream `n0` and the children `c0` and `c1`; `c0` has `taxonomy.extends: [c1]`. All are 3.x projects. `tcw migrate` in `c0`, before the others, writes `parents: [p]`, reports nothing about `c1`, and exits 0. After all are migrated `tcw validate` passes. With the parents migrated first, `c0` has `p`, and `c1` with `inherit: [taxonomy]`.

## Problem

`_classify` in `tcw/migrate/config.py` first asks whether a parent already passes on what the entry names. When a project in that graph was not read (`self.absent`), it looks the project up so that a blocker says why, and returns. `n1` is there and has no problem, so there is no blocker: this run does not read it because it is reached only across `n0`'s own upstream entry (TCW-211). The function returned all the same, without the link and without a word.

## Goals

- An `extends` entry becomes a parent, or a message says why not.

## Non-goals

- Reading such far projects, which is TCW-211.

## Design

When a project of the graph was not read and nothing stops the run, the entry is converted as if no parent passed it on. Should one of the unread projects pass it on after all, the link is one more than needed. It adds nothing to what is inherited. The link left out takes something away.

A blocker in its place would stop a run that can be done right.

## Abstraction litmus test

No new operation. `tcw migrate` converts files of the repository.

## Use cases

- **UC-3, UC-4:** families with several levels, migrated one project at a time in any order.
- **S-9 (upgrades):** a project already migrated child first may lack a parent. The release note says what to compare.

## Acceptance criteria

1. The reproduction: `c0` has the same parents in both orders, for `taxonomy` and for `capabilities`.
2. The same when `n1` is not on this machine.
3. Where a blocker says why a project could not be read, the run stops as today.
4. Every other test of `tcw migrate` passes unchanged.

## Risks

A link that is not needed can take part in the load order. `tcw validate` warns when that leaves no order.
