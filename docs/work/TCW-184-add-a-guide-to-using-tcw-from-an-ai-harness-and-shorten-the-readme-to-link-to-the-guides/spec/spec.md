# Spec — A guide to using TCW from an AI harness, and a shorter README

## Capability changes

None. Only documents change.

## Problem

- No guide says how to work with TCW through its skills. `README.md` lists the
  skills (`## Skills and Agents`) but not how to use them.
- `README.md` is 914 lines, and its Taxonomy, Capabilities, Work and web app
  sections repeat `docs/guide/`.
- `docs/superpowers/` holds two files from a retired workflow.

## Goals

- A guide, `docs/guide/ai-harness.md`, for someone using TCW from Claude Code,
  with the differences in Codex and Pi.
- A README that introduces each part and links to its guide.
- `docs/superpowers/` is gone.

## Non-goals

- Rewording the existing guides (TCW-41).
- Removing from the README what no guide covers: installation, cloud
  environments, why the records live in the repository, the stage diagram, and
  contributor setup.

## Design

1. The guide says first that it uses Claude Code's syntax. It goes through the
   everyday workflows, then lists every skill and agent, then the differences
   between harnesses, which agree with `docs/lifecycle/harness.md`.
2. Each README section a guide covers becomes a short introduction and a link.
   The skill tables move to the new guide.
3. References to `docs/superpowers/` in live files are removed.

## Abstraction litmus test

No new operation.

## Use cases

None: no behaviour changes in any setup.

## Acceptance criteria

1. The guide names every skill in `skills/` and every agent in `agents/`.
2. Every fact removed from the README is in a guide.
3. `docs/superpowers/` does not exist, and no live document or test names it.
4. Every link in the README and the guide resolves; the suite passes.

## Risks

A fact only the README held could be lost. Each removed section is compared
with its guide.
