## Added

- Skills `stage-prompt` and `stage-subagent`. Each injects
  `tcw work stage prompt '$stage' '$item' 2>&1 || true` (arguments
  single-quoted so neither is run by the shell); `stage-subagent` runs with
  `context: fork`, `agent: general-purpose`, `background: false`, carries the
  caller's notes through `$ARGUMENTS`, refuses `inbox`, `request` and a qa a
  person decides, and tells the subagent not to run `tcw work advance` or
  `tcw work discard`. Both have fallbacks for harnesses that do not run
  injected commands, and both are `dynamic_skill: true` ("composes already").
- `scripts/stage_prompt_guard.py`, run by `scripts/stage_prompt_guard.sh`,
  which `hooks/hooks.json` wires as a `PreToolUse` hook on `Bash`. The `sh`
  wrapper allows any call whose input does not mention `stage prompt` without
  starting Python, and otherwise starts the guard with the first Python that
  runs (the one behind the installed `tcw`, then `python3`, `python`, `py`),
  so the Windows `python3` stand-in that exits 49 cannot turn the guard off
  silently. The guard denies a pipeline in which
  `tcw work stage prompt` (bare, `*/tcw`, or `python -m tcw`, with any
  `-C <folder>`) is followed by `head`, `tail`, `sed`, `grep`, `egrep`,
  `fgrep`, `rg`, `awk`, `cut`, `less` or `more`. Here-document bodies
  (`<<WORD`, `<<'WORD'`, `<<"WORD"`, `<<\WORD`, `<<-WORD`) and quoted text
  are ignored; a command over 100,000 characters is allowed without being
  split, because splitting takes time that grows with the square of its
  length; it fails open on any input or error it cannot handle.
- `tcw work advance` writes
  ``next: before working the `<stage>` stage, load its instructions in full with …``
  to stderr after a move (outcome `OK` or `MOVED_WITH_PROBLEM`) onto a stage
  with instructions; not for `--dry-run`, refusals, errors, `completed` or
  `discarded`. Stdout is unchanged.
- Eval case A8 (a parent hands implement to a subagent), predicate
  `used_stage_skill`, and a `by: subagent` argument for `ran_stage_prompt`.
- Capability records `skills/stage-prompt`, `skills/stage-subagent` and
  `plugin/refuse-a-shortened-stage-prompt`; taxonomy features
  `stage-prompt-skill` and `stage-subagent-skill`.

## Changed

- `stage_header` takes the printed line count and adds two sentences to the
  header line: the text's length and the rule that a subagent loads the stage
  itself. The `prompt_fallback` snapshot was re-captured for it.
- `tcw work stage prompt <stage> ''` treats the empty item as none.
- `used_stage_skill` takes `by: subagent`, and A8 uses it, so a parent that
  loads the stage itself and briefs a subagent to run the command fails the
  route assertion.
- `ran_stage_prompt` also passes on a successful `stage-prompt` or
  `stage-subagent` Skill load whose first argument is the stage.
- The `work`, `commands-*` and `extras-triage-issues` skills, the
  `create-work` and `triage-issues` procedures (on the plugin-installed
  condition) and the `reviewer` agent name the skills or say to read the
  whole output; the `work` skill gains a rule on what a brief to a subagent
  carries.

## Fixed

- The eval grader no longer crashes on a run in which a tool call was
  refused: Claude Code 2.1.348 records the refusal as a `system` event whose
  `message` is text rather than an object, and every stream reader in
  `evals/grade.py` now goes through one `_content` helper that skips it.
- The eval runner's isolation check no longer reports Claude Code's own
  plugins (listed in the `init` event with the path `builtin`) as a leaked
  plugin in either arm; a foreign plugin beside them is still reported.
