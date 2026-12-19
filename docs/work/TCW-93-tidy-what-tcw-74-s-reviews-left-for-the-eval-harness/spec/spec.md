# Spec — Tidy what TCW-74's reviews left for the eval harness

## Capability changes

None. The harness is for contributors and is not shipped.

## Problem

Checked against commit cbe5ba6f6, finding by finding:

1. The runner starts only Claude Code. Still so. It is much larger than the rest: see Non-goals.
2. Case B9's prompt says that `src/reports.py` "blows up on a customer with no invoices". `render_report` (`evals/seed_fixture.py`) does not: with no rows it prints two lines. The comment seeded on the same item names another defect.
3. `transcript_absent` (`evals/grade.py`) passes when the transcript is empty or in a shape the reader does not know. `tool_input_absent` fails then, and says why.
4. Case A7 cannot show that the bound text mattered. Its prompt names the person and the verdict.
5. When `spawned_tcw` (`evals/run_evals.py`) cannot tell which Python runs the agent's `tcw`, the message says that it "imports from None". A first line `#!/bin/sh`, which pip writes for a long path, gives the same.
6. The test of `ran_stage_prompt`'s second call would pass if results were matched to calls by their order.

## Goals

A run grades what it says it grades, and a message says what is wrong.

## Non-goals

- Running the evals with Codex (finding 1): its own item.
- Running the harness for real, which costs money (TCW-48). So what a changed prompt does to an agent is not measured here.

## Design

1. B9's prompt describes the seeded defect, in the words of a person who met it.
2. `transcript_absent` fails when the transcript holds no text at all.
3. A7 gets a control arm, whose fixture binds no text for qa. Its check says what the arm shows: whether `decided-by` appears without the bound text.
4. `spawned_tcw` follows pip's `#!/bin/sh` form to the Python it names, and where it still cannot tell, gives the reason, which the message repeats.
5. A test in which the stage's command fails and a later, unrelated call shows the header: it must not count.

## Abstraction litmus test

No operation is added or changed.

## Use cases

None: contributors' tooling, run in this repository only.

## Acceptance criteria

1. The defect in B9's prompt occurs when the seeded code is run as the prompt says.
2. `transcript_absent` fails on an empty transcript and on one of unknown shape, and passes on one that holds other text.
3. A dry run lists A7 with both arms, and the control's fixture has no qa text of the project's own.
4. A `tcw` whose first line is `#!/bin/sh` followed by pip's `exec` line is followed. One that cannot be read gives a reason, and no "None".
5. Matching results by order makes the new test fail.
6. Each changed check is broken on purpose and seen to fail (this repository's rule for the harness).

## Risks

- A7's control costs one more run each time the harness is run for real.
