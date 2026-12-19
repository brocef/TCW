# Spec — Make pnpm prettify:check pass on a clean checkout, and stay passing

## Capability changes

None. This is for contributors.

## Problem

In September 2026 the check failed on 243 files, and nothing ran it.

On 2026-12-19 it passes on a clean checkout of `main`: the files were formatted, or listed in `.prettierignore` with a reason, during the work on 4.0. What is left of the request is "stay passing". CI still does not run it.

## Goals

CI fails when a committed file is not formatted.

## Non-goals

- Reformatting anything. The decision at triage, to format the ledgers, work items and fixtures too, was overtaken: TCW's own save writes those files in its own layout, and `.prettierignore` says so for each.

## Design

`.github/workflows/test.yml`: one more step, `pnpm prettify:check`, in the job that builds the web client. That job has Node and the packages installed, so it adds seconds.

## Decisions

- **A release is held back by an unformatted file too**, since a release runs the same jobs. The push to `main` before it shows the same failure first, and `cut_version.py --check` reports it.

## Abstraction litmus test

No operation is touched.

## Use cases

None: this concerns work on this repository only.

## Acceptance criteria

1. The check passes on a clean checkout.
2. CI runs it, and the run passes.
3. An unformatted file makes it fail.

## Risks

A pull request from someone who does not format fails in CI. That is the purpose.
