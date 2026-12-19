# Spec — Repair misplaced sentences, broken references and overloaded headings in the guides

## Capability changes

None. Only documentation changes.

## Problem

The request lists defects found in September 2026. The guides were rewritten for 4.0 since, so each was checked again on 2026-12-19:

| Part                                                   | Now                                                                                      |
| ------------------------------------------------------ | ---------------------------------------------------------------------------------------- |
| 1, the repeated end of a section in `configuration.md` | gone                                                                                     |
| 2, "above" for a section that is below                 | gone                                                                                     |
| 3, a link to a heading in another guide                | gone; every link and anchor in `docs/guide/`, the README and `CONTRIBUTING.md` resolves  |
| 4, repository-wide formatting in the web viewer guide  | one line is left; the repeated opening is gone                                           |
| 5, references that lost what they refer to             | gone                                                                                     |
| 6, headings that cover several questions               | the named ones are gone; eight other sections have more than 100 lines under one heading |

## Goals

1. The web viewer guide names only the commands that concern the web client, and links to `CONTRIBUTING.md` for the rest.
2. No section of a guide has more than 100 lines without a subheading, except a single list that answers one question.

## Non-goals

- Rewording. Goal 2 only adds headings, or turns the bold words that open a paragraph into one. No sentence moves.
- Shorter sections, and headings the earlier sweep left alone on purpose.

## Design

- `taxonomy-and-capabilities.md`: "Inheriting and overriding" marks its parts with bold words already. They become headings. The sections on `tcw taxonomy` and `tcw capabilities` get one after the sample, for each thing a command does. "Mixed status across a family" gets one where it turns to reading the records.
- `cli.md`: the section on `--scope` and `--project` gets one for each option and one for a project that cannot be read, and the section on `--json` one for the keys and one for each sample.
- `linking-and-validation.md`: "What it checks", 110 lines, stays whole. It is one list.
- `work.md`: "Creating and changing items" gets "Moving and renaming" and "Comments and tags".

**Where it stops.** The request asks for this before part 6 starts: at 100 lines, counted once. No second sweep.

## Abstraction litmus test

No operation is touched.

## Use cases

None: no behavior changes.

## Acceptance criteria

1. No section in `docs/guide/` has more than 100 lines under one heading, code samples included, except "What it checks".
2. The difference in `cli.md`, `taxonomy-and-capabilities.md` and `work.md` removes no words other than the bold openings that became headings.
3. Every link and anchor resolves.

## Risks

None beyond a heading someone finds needless.
