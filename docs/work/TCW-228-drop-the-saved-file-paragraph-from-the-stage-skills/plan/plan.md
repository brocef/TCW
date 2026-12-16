# Plan — Drop the saved-file paragraph from the stage skills

Worked by hand on branch `fix/TCW-228` in a worktree with its own `.venv`, because it changes TCW's own files.

1. Edit `skills/stage-prompt/SKILL.md`: condense the literal-text fallback (spec Goal 2), drop the saved-file paragraph and the Document command summary.
2. Edit `skills/stage-subagent/SKILL.md`: drop the saved-file paragraph and the Document command summary.
3. Update `tests/test_shipped_text.py` (`test_every_injection_has_a_manual_fallback`) and `tests/test_stage_skills.py` as the spec's Design says. Mutation-check the rule: break the fallback's wording, see it fail with its own message, restore.
4. Update `docs/capabilities/skills/stage-prompt/description.md`.
5. Documentation sync: entries `docs/changelogs/upcoming/<folder>.md` (Any-Code-Change) and `docs/release-notes/upcoming/<folder>.md` (Public-API: the shipped skills change). The Skill-Driven-Component entry fires on the skills themselves, which are this change. No guide names the removed paragraphs.
6. Run the full suite bare, `tcw validate`, and prettier on covered files; write `implement/round-1.md`.
