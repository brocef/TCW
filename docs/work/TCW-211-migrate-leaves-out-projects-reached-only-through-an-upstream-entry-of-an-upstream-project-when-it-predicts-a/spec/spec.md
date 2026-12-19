# Spec — Read the projects above an upstream project when migrate predicts a load order

## Capability changes

None. The record of `tcw migrate` does not say how far it looks.

## Reproduction

Run on 2026-12-19, main at 28ee56f97. Four 3.x projects, each passing its capabilities on: `app` has the upstreams `under` and `hi`; `under` has the upstream `wide`; `wide` has the upstream `hi`. `tcw migrate` in `app` first, then in the others:

- The first run says nothing of `wide`, and writes the parents `under`, `hi`.
- Once all are migrated, `tcw validate` in `app` warns: "no order keeps every project's own order of parents", and asks for `hi`, `under`.

With `app` migrated last, the run writes `hi`, `under` itself.

A second symptom, in the same setup with taxonomies: `app` extends `under`, `under` extends `wide`, and only `wide` has the term `till`. A term of `app` has `relatesTo: [till]`. TCW 3.0.2 validates `app` without an error, since it read what `under` extends. `tcw migrate` on main writes `app.taxonomy/till`, which does not exist. When `under` has a `till` too, TCW 3.0.2 refuses the reference as ambiguous, and main writes `under.taxonomy/till` without a word.

## Problem

TCW 3's lookup of a related project read nothing above one it reached across an `upstream` entry. Only its taxonomy store went further, along `extends`. `tcw migrate` walks the family in the same way (`_walk` in `tcw/migrate/family.py`). In TCW 4 an `upstream` entry is a parent link, which is followed like any other. So the run computes the load order of a converted project without the projects above its upstreams' upstreams. It then misses a conflict, reports one that is none, or keeps a list that it would reorder. It also cannot find a term that TCW 3 read from such a project.

## Goals

- The load order that a run works with is the one TCW 4 uses once the family is migrated.
- A run names each project that is still 3.x and that TCW 4 will meet (A8).
- A taxonomy reference to a term of such a project names that project.

## Non-goals

- What a reference or an `extends` entry may name. TCW 3 could not name such a project, and a run still refuses it (B14).
- Predictions that are wrong for another reason: TCW-210, TCW-212 and TCW-213.

## Design

1. Where the walk of TCW 3 ends without finding a project, a second walk starts. It goes from each project reached across an `upstream` entry to the projects that one will have as parents, and to theirs. It does not look at children: from the project being migrated, TCW 4 goes from a project above only further up.
2. What it finds is kept apart from what TCW 3 reached (`Family.above`). Only `quiet`, which asks for a project that a conversion can do without, looks there. So such a project never stops a run by not being on this machine, and never becomes one that a reference may name.
3. It goes only as far as the project asked for, like the first walk.

**Two things can stop a run that went through before.** A short reference that TCW 3 refused as ambiguous is now refused here as well (B10), in place of a silent choice. And when a project that is already on TCW 4 is met on the way, and its manifests place a parent of it at two folders, B20 is reported. TCW 4 follows that link. This is the rule TCW-166 and TCW-261 settled for every such link.

## Abstraction litmus test

No operation is added or changed. `tcw migrate` converts files of a repository.

## Use cases

- **UC-3, UC-4:** families with several levels of upstream libraries, migrated one project at a time in any order.
- **UC-6:** a far project that is not on this machine is left out, as before, and stops nothing.
- **S-9:** a project that was migrated already is not changed. `tcw validate` says what to reorder there.

## Acceptance criteria

1. The reproduction: the first run writes `hi`, `under` and names `wide` (A8), and `tcw validate` reports nothing once all are migrated.
2. In random families, the order that a run names is the one that `tcw validate` names after all are migrated, at least as often as on main, and no single run is worse.
3. A far project that is not on this machine, or that only a reference names, gives the same result as on main.
4. The second symptom: the reference becomes `wide.taxonomy/till`, and the ambiguous one stops the run with B10.
5. Every other test of `tcw migrate` passes. The one of TCW-165 whose family no longer has a conflict gets another expected result.

## Risks

- A run reads more projects, so a fault in one of them can show. It is read as one that a conversion can do without.
