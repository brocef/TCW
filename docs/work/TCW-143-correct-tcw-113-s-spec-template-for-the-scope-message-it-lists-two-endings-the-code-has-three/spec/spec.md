# Spec — Correct TCW-113's spec template for the scope message: it lists two endings, the code has three

## Capability changes

None.

## Problem

Design 2.2 of TCW-113's spec gives the message for a `--project` the scope does not cover with two endings. The code has three (`_not_covered`, `tcw/scope.py:171-188`): the third is for an ID no project has. The guide is right already: `docs/guide/cli.md:203-209` lists all three.

## Goals

- A reader of TCW-113's spec sees that the code has a third ending.

## Non-goals

- Any change of what a command does.

## Design

A dated note under the template in TCW-113's spec. Its text as decided then stays.

## Abstraction litmus test

No operation: documentation only.

## Use cases

None changes. Only what a document says does.

## Acceptance criteria

1. The note names the third ending and where the guide lists all three.
2. The guide lists the three endings the code has.

## Risks

None known.
