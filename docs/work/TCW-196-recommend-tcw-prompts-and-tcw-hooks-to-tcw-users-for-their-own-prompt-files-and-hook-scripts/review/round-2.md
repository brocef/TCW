---
verdict: accepted
judges: 2
---

# Review round 2

A multi review of the fix for review round 1: a separate, read-only
adversarial reviewer agent, plus Codex (`codex exec --sandbox read-only`,
header confirmed) and the local model `bllm` (one slice). The lead session
wrote this file from the reviewer's report. Reviewed: commit `9885eb51` on
`impl-196`, against round 1's two findings; the rest of the branch was
covered by round 1. All three reviews produced usable output. Ended DONE.

## Round 1's findings

1. **The hook test: fixed.** Reproduced in an isolated copy (checked that the
   copy's `tcw` was the one imported): unmutated, `tests/test_tcw_folder_layout.py`
   passes 6 of 6; with `_inherited_part` passing `stages`, the hook test
   fails because the parent's `sh .tcw/hooks/parent.sh` enters the child's
   `post` list through `inherit: true` and exits 127, so `advance` exits 6.
   A leak that ran the parent's hook from the parent's root would instead
   leave its marker, which the test also checks. What it still cannot see: a
   leak only in Jira mode, only in `pre` lists, or only for other stages
   (notes, not defects).
2. **What `tcw validate` checks: fixed**, then tightened after this review:
   `tcw validate` runs `config_findings()` and the project graph check, then
   the stores (`tcw/validate.py:664-690`). `config_findings` also looks at a
   few of TCW's own files in `.tcw/` (the migration progress file, whether
   personal files are tracked), so "not the other files in `.tcw/`" was too
   absolute; commit `11900e72` makes it "does not look at files you add to
   `.tcw/`".

Also confirmed: `generate: sh .tcw/hooks/spec-notes.sh` matches the guide's
other examples and needs no execute bit (`tcw/work/generate.py:223-224`);
`inherit: true` at the head of a `post` list keeps the layer below, which for
a project's own file is empty, because TCW has no `pre` or `post` entries of
its own (`built_in_values()` in `tcw/config.py`).

## Fixed after this review (commit `11900e72`, prose only)

- The guide sentence above.
- `skills/configure/references/work.md`, "Keeping the layer below", now says
  TCW has no `pre` or `post` entries of its own, so below those lists there
  is nothing. `tests/test_shipped_text.py`, `test_configuration_text_home.py`,
  `test_docs_describe_3_0.py` and `test_tcw_folder_layout.py`: 390 passed.
- Implement round 2's record said the two `file:` tests also failed under the
  mutation; corrected on `main` (they failed in that run only for a missing
  argument).

## Acceptance criteria

All of 1–14 met. Criterion 9, partly met in round 1, is now met: the hook
check can fail for the reason it names. The full suite as CI runs it passed
at `9885eb51` (9102 passed, 115 skipped); `11900e72` changes only two prose
sentences, checked by the text tests above. `capabilities.yaml` unchanged
and still right.

## Needs a separate change

Optional, not filed: a Jira-mode or `pre`-list version of the hook-crossing
test.
