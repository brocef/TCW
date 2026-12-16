## Improvements

- **Stage instructions reach the agent whole.** Agents were sometimes cutting
  a stage's instructions short, handing a subagent a file or a summary in
  their place, or starting a stage without reading them at all. Now:
  - The first line of `tcw work stage prompt` says how many lines long the
    text is, to read all of it, and that a subagent handed the stage loads it
    the same way itself.
  - `tcw work advance` ends by naming the command that loads the next stage's
    instructions.
  - Under Claude Code, two new skills deliver the text: `stage-prompt` loads a
    stage's whole instructions into the conversation, and `stage-subagent`
    hands a stage to a subagent that starts with them. The skills that plan,
    drive and triage work now load every stage this way.
  - Under Claude Code, the plugin refuses a command that sends a stage's
    instructions through `head`, `grep` or a similar command that keeps only
    part of them. Saving them to a file and reading the file in parts still
    works.
  - Codex and Pi get the same instructions from `tcw` itself, and the skills
    say to read all of the output.
- `tcw work stage prompt inbox ''` now prints the inbox instructions: an empty
  item counts as no item, for every stage.
