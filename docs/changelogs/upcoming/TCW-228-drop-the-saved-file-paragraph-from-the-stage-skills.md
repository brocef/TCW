## Changed

- `skills/stage-prompt/SKILL.md`: the fallback for a harness that shows the `!` line as text is two sentences: run the command, and do not truncate its output. The saved-file-preview paragraph and the closing "Document command summary" section are gone. `skills/stage-subagent/SKILL.md` loses the same two. TCW-227 keeps a warning for long stage text on the backlog.
- `tests/test_shipped_text.py`: `test_every_injection_has_a_manual_fallback` accepts a skill whose "If the text above is not the stage's text" section names a harness that runs nothing, in place of a Document command summary.
