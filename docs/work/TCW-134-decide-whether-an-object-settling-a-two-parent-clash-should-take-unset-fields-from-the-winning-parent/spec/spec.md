# Spec — Say what an object that settles a clash between two parents takes from them

## Capability changes

None. What TCW does is unchanged.

## Problem

When two parents that do not inherit from each other have an object at one path, a project settles it with a complete object of its own. A field that object leaves out, such as `Gaps`, is still filled in from the parent whose object is used (`combine`, `tcw/store/base.py:573`). The warning hints at it: "holding every field you want". The guide's "Two unrelated parents at one path" does not say it. TCW-112's spec names it as a known risk.

## Goals

- The guide and the skill say it. Brian decided on 2026-12-22 that the behavior stays.

## Non-goals

- Any change to how objects combine.

## Design

1. The guide's section says: the project's own object is an override like any other. A field it leaves out comes from the parent that comes later in the load order. To have no value there, write the field as `null`.
2. The taxonomy and capabilities skills say it in one sentence.
3. A test holds the behavior in place, for a field left out and for one written as `null`.

## Abstraction litmus test

No new operation. Combining is a rule over declarations, whatever store holds them.

## Use cases

UC-3 and UC-4, where a project has two parents. No other has a clash.

## Acceptance criteria

1. The section says both halves, with the field named.
2. The test fails if a field left out is not filled in, or if `null` does not clear it.

### Coverage

| #   | 1 guide | 2 skills | 3 test |
| --- | ------- | -------- | ------ |
| 1   | by reading | by reading | n/a |
| 2   | n/a | n/a | `test_an_object_that_settles_a_clash_is_an_override` |

## Risks

None: words and a test.
