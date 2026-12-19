# Spec — Say when migrate cannot know whether TCW 3 passed a project's terms

## Capability changes

None.

## Reproduction

Three 3.x projects: `mid` has the parent `top` and extends its taxonomy; `a` has the parent `mid` and extends its taxonomy. Run on 2026-12-19:

- `a` migrated while `mid` is in 3.x form: no D1 line. Right: TCW 3 passed `top`'s terms to `a`.
- `mid` migrated first, then `a`: "D1 … now inherits taxonomy from 'top', which TCW 3 did not pass to this project". False.

## Problem

An `extends` that names the project's own parent becomes a plain parent link (E1), so `mid`'s migrated file says the same whether it extended `top` or not. `_passed_by_3x` (`tcw/migrate/config.py`) follows only the links that name taxonomy, so that nothing is left out, and D1 then states as a fact what it cannot know.

## Goals

D1 says only what the files show.

## Non-goals

- Recording in a migrated file which links came from an `extends`.
- Capabilities: TCW 3 passed only those of the projects its own `extends` named.

## Design

1. A project that TCW 3 passed only if a migrated project's plain parent link came from an `extends` gets its own D1 sentence: whether TCW 3 passed it is not known, and why. These are the projects in `taxonomy_reach_3x(plain=True)` and not in `taxonomy_reach_3x(plain=False)`. The same goes for every project above such a migrated project: an `extends` naming one of them was removed when it was migrated, as already inherited.
2. The others are reported as today.
3. The upgrade guide's lines on D1 say both.

## Abstraction litmus test

No operation is added or changed. The migration is of a filesystem project's own files.

## Use cases

- **UC-3, UC-4, S-9:** a family migrated one project at a time, parents first, which is the order the guide gives. There the false line appeared.
- **Other cases:** without a migrated ancestor nothing changes.

## Acceptance criteria

1. In the second run above, D1 does not say that TCW 3 did not pass `top`, and says that it is not known, naming `top`.
2. In the first run there is still no D1 line.
3. A project that TCW 3 certainly did not pass is reported in today's words.
4. Both kinds in one run give two lines.

## Risks

- A person who reads the output by machine sees a new sentence under a known code.
