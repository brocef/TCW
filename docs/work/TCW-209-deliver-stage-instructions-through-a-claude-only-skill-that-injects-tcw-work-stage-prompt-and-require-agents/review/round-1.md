---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed.** A separate, read-only `tcw:reviewer` agent reviewed the
change at `bb62865f`, after loading the review stage's whole text itself. It
did not write the code. It recommended **accepted**, with findings. The lead
session, which managed the implementation but did not write the code under
review, checked each finding against the repository. It fixed the ones that
belong to this change in `e0bcc5ae` and `36ae8b67`, then merged `main` at
`63a75bf1`. **The reviewer agent did not see those two fixes. The lead
session checked them**, each with a test seen failing before the fix.

## Checks run just now

- **Suite, run as CI runs it:** bare `.venv/bin/pytest -q -p no:cacheprovider
  -rf` from the worktree root, at `63a75bf1`, gives
  `9925 passed, 118 skipped in 1065.50s`, exit 0. The reviewer's own run at
  `bb62865f` gave `9919 passed, 118 skipped`.
- **`tcw validate`:** `0 errors, 0 warnings, 0 unresolved`.
- **`documentation-sync`:** run by the lead session over the whole change,
  because the reviewer agent has no Skill tool. Task 12 had already answered
  every entry that fired: the two guides, `AGENTS.md`, the use cases, and
  the upcoming release-note and changelog entries. For the review fixes,
  only the changelog entry fired, and it was updated. The guide's paragraph
  on the hook and the release note still describe the guard accurately,
  because the length cap and the here-document form change nothing a user
  sees. Nothing else fires: no command, key, example, skill text, setup or
  new Markdown file changed.

## Acceptance criteria

1. **Met.** `tests/test_stage_skills.py` checks the front matter, the one
   quoted injection line (`skills/stage-prompt/SKILL.md:20`), that no line of
   stage text is in either skill, the fallback, and the saved-file section.
2. **Met.** Before its injection line at `:39`, `skills/stage-subagent/SKILL.md`
   says at `:19-22` which stages are never handed over; `$ARGUMENTS` is at
   `:43`. One weak spot: the do-not-move test checks only that one sentence
   names both commands, not that the sentence forbids them. The sentence
   does forbid them.
3. **Met.** Recorded in implement round 1, which spent money and was not
   re-run:
   - (a), (c) and (d) are read from the stream and from the forked agent's
     transcript.
   - (b) was first recorded only from the subagent's reply. The reviewer
     noted that the criterion asks for its transcript. The lead session then
     read that transcript,
     `136868f6-…/subagents/agent-a5f6524a9178415cc.jsonl`. It holds
     `This text ran no checks.`, `It is 79 lines long`, `# Stage: implement`
     and the closing `When this stage's output is written` line.
4. **Met.** `tests/work/test_stage_bookends.py::test_the_header_says_how_long_the_text_is`
   and its Jira twin. Checked by hand on TCW-209's own stages: the length in
   the header equals the printed line count for request, spec, plan,
   implement, review, qa and postmortem.
5. **Met.** `test_a_silenced_stage_prints_nothing_not_even_the_header`.
6. **Met.** `test_an_empty_item_argument_reads_as_no_item`. By hand,
   `inbox ''` and `inbox` print the same output, and so do `spec ''` and
   `spec` (same md5).
7. **Met.** The refuse and allow table, and the input that cannot be judged,
   are in `tests/test_stage_prompt_guard.py`. The wiring and the mode git
   records are checked in `tests/test_plugin_manifests.py`. D4 named the
   `.py`; the hook now runs the `.sh` wrapper, as the plan records.
8. **Met.** `tests/work/test_advance_next_line.py` (seven cases) and the Jira
   twins.
9. **Met.** The test was written once, in `3fa77d7d`, and was not loosened
   afterwards. It checks every block that holds the command, taking each
   list item on its own, which is stricter than whole paragraphs.
10. **Met.** `test_the_reviewer_reads_the_whole_review_prompt`, and
    `agents/reviewer.md:27-29`.
11. **Met.** The new grader tests, plus three tests added at review for
    `used_stage_skill`'s `by` argument.
12. **Met.**
    - A8, its `PARTIAL` coverage entry and the A8 run are recorded.
    - Since this review, A8's route assertion uses `by: subagent`, so it
      rejects the route its text says it rejects (finding 1).
    - Re-graded with that change, the real run is unchanged: control 2 of 2,
      customized 2 of 3. Both arms handed the stage over with
      `stage-subagent`.
    - The failing nonce assertion is the harness's permission limit, not
      this item's.
13. **Met.** No "no skill injects" wording is left anywhere.
14. **Met.** The suite passes. The Codex manifest lists eighteen skills, and
    `work-stage` is still a deleted name.
15. **Met.** All five `show` commands print records, and validate passes.
16. **Met.** See the suite line above.

## Records

Every path in `capabilities.yaml` exists and describes the code. The reviewer
found one record that claimed too much:
- `skills/stage-prompt` said an argument is "never ever" run as a shell
  command. The spec keeps an argument that holds a single quote as an
  unchecked case.

Fixed in `36ae8b67`:
- `skills/stage-prompt` now names that case.
- `plugin/refuse-a-shortened-stage-prompt` now names the 100,000-character
  cap, and says the guard is a check against mistakes that some pipelines
  pass, not a barrier.

## Findings, and what became of each

Belongs to this change, all fixed:

1. **The A8 route assertion passed the route it says it rejects** (medium).
   - Problem: `used_stage_skill` did not ask which agent made the load.
   - Fix (`e0bcc5ae`): it takes `by: subagent`, declared in `evals.json`,
     and A8 uses it.
   - Tests: a main-session load followed by a briefed subagent fails, and
     both skill routes pass. The first test was red for the reviewer's
     reason before the fix, and red again when `by` was dropped.
2. **The guard's time grows with the square of the command's length**
   (low).
   - Fix (`36ae8b67`): a command over 100,000 characters is allowed without
     being split.
   - Test: a 2 MB command is allowed in under 5 s; it timed out before the
     fix.
   - Just under the cap, a command is still judged, and refused, in 0.11 s.
3. **A `<<\WORD` here-document was refused** (low).
   - Fix (`36ae8b67`): the here-document pattern accepts the backslash.
   - Test: the allow list gained the case, which was red before.
4. **Easy ways round the guard** (low): accepted as designed, and now
   stated in the guard's record.
5. **A stray guard check in the SessionStart hook test** (low): removed in
   `36ae8b67`. The PreToolUse test still makes the check.
6. **Unwrapped lines in four skills and one procedure** (cosmetic): left as
   they are. TCW-222 leaves `skills/` and `tcw/work/procedures/` out of the
   formatting check, because reformatting changed the shape of text printed
   to agents.

Need a separate change, so they do not hold this item:

7. A8 cannot reach its nonce assertion, because the eval harness gives
   agents no permission to run Python.
8. Where `tcw` is not on the hook's path, the wrapper's fallback to
   `python3` could set off the macOS "install developer tools" prompt on a
   Mac without Command Line Tools.
9. A run whose tool calls were refused by the harness is not flagged as
   such. `permission_denied` events are now read past rather than crashing
   the grader, but they are never reported.

## Verdict

**Accepted.** Every criterion is met, and every finding that belongs to this
change is fixed and tested. Findings 7–9 are for follow-up items.
