# Spec — Allow the Skill tool in eval runs, so stage skills load again

## Capability changes

None. The eval harness is this repository's own tool.

## Problem

Since TCW-223 an eval session loads no settings but the file the runner writes, so that the settings of the person running it do not decide what the agent may do. One of those settings had allowed the `Skill` tool. A headless session cannot ask for approval, so every Skill call is now refused, and a case that relies on a skill fails in both arms. The refusal names the rule that is missing: `Skill(tcw:stage-subagent)`.

## Goals

- The plugin's own skills load in an eval run, and no other rule is added.

## Non-goals

- Allowing any other tool, or loading the person's settings again (rejected by TCW-223).
- A paid run to confirm it: it spends the user's money, so it is theirs to start.

## Design

**D1.** `run_settings()` adds `permissions.allow` with one rule for each skill of this checkout, `Skill(tcw:<name>)`, read from the folders in `skills/` that hold a `SKILL.md`. The request suggests `Skill(tcw:*)` "if that works". Whether it does can only be seen in a paid run, while the exact form is the one the refusal itself gives. Reading the names from the folder means that a new skill is allowed without an edit.

**D2.** A skill runs in the same session, so Bash that it starts is still confined by the sandbox. A `Skill` rule does not name a folder, so it does not widen where the sandbox lets Bash write, as an `Edit` rule would.

## Abstraction litmus test

Not concerned: no `tcw` operation changes.

## Use cases

S-2 (which agent harness): the runner only starts Claude Code. No other case is touched.

## Acceptance criteria

1. The run settings allow exactly the skills that `skills/` holds, each as `Skill(tcw:<name>)`, and nothing else; the sandbox settings are unchanged.
2. A skill named by a case in `evals/evals.json` is among them.
3. `python -m evals.run_evals --axis a --dry-run` still works and starts nothing.

## Risks

- The rule is not shown to work until the next paid run. `evals.grade` lists every refused call, so a wrong rule shows at once.
