# Spec — Drop the saved-file paragraph from the stage skills

## Capability changes

- **Changed:** tcw.capabilities/skills/stage-prompt. The record stops saying the skill tells the agent what to do with a saved-file preview, and describes the shorter fallback for a harness that does not run the skill's command.

## Problem

The `stage-prompt` and `stage-subagent` skills (from TCW-209) carry text that the requester, reading them on 2026-12-16, found odd or redundant:

1. A paragraph for when the injected stage text arrives as a saved file with a preview. Claude Code does that when a command's output passes its inline limit, roughly 30,000 characters by default. The longest stage text in this repository today is implement, at about 20,500 characters, and the paragraph reads as though the skill's own content is cut, which it never is.
2. In `stage-prompt`, a long fallback paragraph for a harness that shows the `!` command line as text (Codex, Pi). It lists six filters not to pipe through, and how to read a long output in parts.
3. In both skills, a closing "Document command summary" section that repeats the command shown above it and repeats the fallback.

## Goals

1. Neither stage skill has a saved-file paragraph.
2. `stage-prompt`'s fallback, in the requester's words: if you see the command line above as literal text, run the command; **do not truncate the command's output, as it is your instructions for this work stage.**
3. Neither stage skill has a "Document command summary" section.
4. The rule that every skill injecting a command tells a harness that runs nothing what to do (`tests/test_shipped_text.py`) still holds for every skill, including these two.

## Non-goals

- Warning when a stage's text nears the limit: tcw.work/TCW-227-warn-when-a-stage-s-instructions-near-claude-code-s-inline-output-limit keeps that on the backlog.
- The "Document command summary" sections of every other skill, which stay.
- The guard's refusal message and `tcw work stage prompt`'s own header, which still say how to read a long output in parts. They are about a Bash command an agent runs, not this case.

## Design

- `skills/stage-prompt/SKILL.md`: the "If the text above is not the stage's text" section keeps two paragraphs: the condensed literal-text fallback (Goal 2), and the unchanged one for a stage that printed nothing. The fallback says to fill in "the stage and item you were given", not `$stage` and `$item`, because Claude Code would substitute those names in the skill's own prose.
- `skills/stage-subagent/SKILL.md`: the saved-file paragraph and the command summary go. Its paragraph for a harness that does not fork stays, and is that skill's fallback.
- `tests/test_shipped_text.py`, `test_every_injection_has_a_manual_fallback`: a skill with an "If the text above is not the stage's text" section passes when that section names a harness that runs nothing ("as literal text" or "Codex"). Every other skill still needs its Document command summary naming each injected command.
- `tests/test_stage_skills.py`: the fallback test checks the new wording. The saved-file test is replaced by one that both skills carry neither a saved-file paragraph nor a command summary.
- `docs/capabilities/skills/stage-prompt/description.md`: drop the saved-file sentence and describe the shorter fallback.

## Abstraction litmus test

No operation changes: only the text of two Claude Code skills, their tests and one record. The question does not arise.

## Use cases

None of the setups in `docs/development/use-cases.md` changes: the skills deliver the same stage text under every setup. A project whose stage text passes Claude Code's inline limit loses the skill's instruction for that case. TCW-227 tracks that.

## Acceptance criteria

1. `grep -i "saved file" skills/stage-prompt/SKILL.md skills/stage-subagent/SKILL.md` finds nothing.
2. `stage-prompt`'s fallback section holds "as literal text" and "Do not truncate the command's output, as it is your instructions for this work stage".
3. Neither stage skill holds "## Document command summary".
4. `test_every_injection_has_a_manual_fallback` passes for every skill, and fails when the stage-prompt fallback no longer names a harness that runs nothing (mutation check).
5. The full suite passes, run bare as CI runs it, and `tcw validate` is clean.

### Coverage

| Criterion | Covered by |
| --- | --- |
| 1, 3 | `test_the_stage_skills_carry_no_saved_file_paragraph_or_command_summary` |
| 2 | `test_stage_prompt_says_what_to_do_where_nothing_ran` |
| 4 | `test_every_injection_has_a_manual_fallback`, plus the mutation check in the implement round |
| 5 | the suite and `tcw validate`, run at implement and review |

## Risks

- A long stage text reaches an agent as a 2,000-character preview, with no word from the skill. That is accepted for now (the requester's decision), and TCW-227 is the safety net.
- The condensed fallback no longer warns against piping through `head` and the rest by name. "Do not truncate" covers the same ground in fewer words.

## Notes

Requested by the requester on 2026-12-16 while reading TCW-209's skill, and widened in the same conversation to the fallback paragraph and the command summary. Ships in 4.4.1.
