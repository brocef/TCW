# Spec — The migration guide says migrating a child first gives the same files, but a parent's written order can differ

## Capability changes

None.

## Problem

The guide says that migrating a child first "gives the same files". Tried on 2026-12-18 with three families of `tests/migrate/test_migrate_extends.py`, parents first and child first. As 3.x wrote them, with upstreams that pass nothing, the files are the same (since TCW-164). With upstreams that pass capabilities, two of the three families get another order in a `parents:` list.

## Goals

- The guide says what depends on the order, and recommends parents first for it.

## Non-goals

- Any change of what a command does.

## Design

The guide is wrong, not the command. A run can only read the related projects as they are at that moment, and making the order independent of that would need every run to work out the final state of all of them. Parents first is recommended already, and the D8 reports are exact for it.

## Abstraction litmus test

No operation: documentation only.

## Use cases

None changes. Only what a document says does.

## Acceptance criteria

1. The guide no longer says that the files are the same.
2. It says which projects this concerns, and that parents first gives the order the D8 reports describe.

## Risks

None known.
