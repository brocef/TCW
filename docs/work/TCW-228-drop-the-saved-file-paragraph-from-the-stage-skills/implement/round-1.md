# Implement round 1

Worked by hand on branch `fix/TCW-228`, in a worktree with its own `.venv`, from main `7cad1636`. The lifecycle was not driven through the `tcw` CLI built from it. The change is commit `b0434904`.

## What was done, task by task

1. `skills/stage-prompt/SKILL.md`: the fallback is the requester's two sentences, with "with the stage and item you were given filled in" added. The unfilled names `$stage` and `$item` cannot be written in the skill's prose, because Claude Code would substitute them there too. The saved-file paragraph and the Document command summary are gone. The paragraph for a stage that printed nothing is unchanged.
2. `skills/stage-subagent/SKILL.md`: the saved-file paragraph and the Document command summary are gone. Its paragraph for a harness that does not fork stays.
3. Tests:
   - `test_every_injection_has_a_manual_fallback` accepts a fallback section that names "as literal text" or "Codex".
   - `test_stage_prompt_says_what_to_do_where_nothing_ran` checks the new wording.
   - `test_stage_prompt_says_what_to_do_with_a_saved_file_preview` became `test_the_stage_skills_carry_no_saved_file_paragraph_or_command_summary`.
   - Mutation check: with "as literal text" changed to "as plain words" in `stage-prompt`, the rule failed with "skills/stage-prompt/SKILL.md's fallback section names no harness that runs nothing". It passed again once the text was restored.
4. `docs/capabilities/skills/stage-prompt/description.md`: the saved-file sentence is dropped. The Codex/Pi sentence describes the shorter fallback.
5. Documentation sync:
   - Any-Code-Change fired: `docs/changelogs/upcoming/<folder>.md`.
   - Public-API fired, for the shipped skills: `docs/release-notes/upcoming/<folder>.md`, under `## Improvements`.
   - Skill-Driven-Component fired on the two skills themselves, which are the change.
   - No other entry fired: no guide, README or configuration reference names the removed paragraphs.
6. Checks:
   - Full suite, bare: 9875 passed, 118 skipped (21 min 49 s).
   - `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
   - `prettier --check` on the changed record: clean. The skills and upcoming folders are outside the formatting check.

## Deviations from the plan

None.

## Open

Nothing. TCW-227 keeps the long-stage-text warning on the backlog.
