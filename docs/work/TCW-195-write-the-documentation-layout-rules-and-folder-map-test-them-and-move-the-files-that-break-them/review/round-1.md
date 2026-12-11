---
verdict: accepted
judges: 1
---

# Review round 1

A multi review: a separate, read-only adversarial reviewer agent (which did
not write the code), plus Codex (read-only sandbox, confirmed in its header)
and the local model `bllm` (four slices, each checked before it ran). The lead
session wrote this file from the reviewer's report. Reviewed: branch
`impl-195` at `b789dfd3` (10 commits). Ended DONE: nothing blocking or
significant. All three reviews produced usable output.

## Checks run for this round

- **Composed stage prompts.** Every stage for TCW-201 composed with `main`'s
  `tcw` and with the branch's: `request`, `review`, `qa`, `postmortem` and the
  `create-work` procedure byte-identical; `spec`, `plan` and `implement`
  differ only in link targets and the documentation-entry block; `inbox`,
  `completed` and `discarded` refuse the same way.
- **Hooks.** `tcw work lifecycle` shows `python .tcw/hooks/require_artifact.py`
  as the `pre` checks and `sh .tcw/hooks/commit-item-after-move.sh` as every
  `post`; `tests/test_require_artifact.py` and `tests/test_git_example.py`
  pass. Nothing in `.github/`, `scripts/`, `evals/`, `hooks/`, `skills/`,
  `agents/`, `tcw/`, `.claude/`, the plugin manifests, `package.json` or
  `pyproject.toml` names an old path. `CLAUDE.md` is a link to `AGENTS.md`,
  which was updated.
- **The folder map test** passes on a fresh clone (826 Markdown files, each
  matching exactly one row); removing the `docs/upgrading/*.md` row makes two
  tests fail; a file under `.claude/worktrees/` is ignored.
- **Upgrade guides.** The nine pointers each resolve; `git log --follow` keeps
  history; no released note or changelog differs from `main`. Every use of
  `MIGRATION_GUIDE` in `tcw/` names the new path, which exists.
- **Links.** 216 anchor links across every tracked Markdown file outside
  `docs/work/`: none broken.
- **Suite.** 1,488 affected tests in a fresh clone passed (4 skipped); the
  full suite was taken from implement round 1 (bare `pytest` at `b789dfd3`,
  9142 passed, 115 skipped); `tcw validate`: 0 errors, 0 warnings.

## Acceptance criteria

1–11 and 13–15: met (evidence above and in the reviewer's report: the rules
document's table is byte-identical to the spec's 35 rows; criterion 10's five
exceptions remain, TCW-196's dropped because it landed first). 12: not
checked by the reviewer, who relied on implement round 1's full run; the
lead re-runs the full suite before the merge.

The four declared capability records (`cli/validate-a-project`,
`capabilities/validate-capabilities`, `work/configure-the-work-lifecycle`,
`cli/override-the-team-configuration-for-myself`) quote the code's messages
word for word.

## Fixed after this review (commit `61e912e6`)

- `CONTRIBUTING.md` says a stray, uncommitted Markdown file fails the suite
  locally (note 5).
- `docs/development/use-cases.md` shows full paths in the visible text of its
  guide links (note 6). `tests/test_documentation_layout.py` and the two
  `test_docs_describe_*` files: 530 passed.

## Needs a separate change

Making the new checks stricter (notes 1–4): the map parser stops at the first
line that is not a table row; the prompt-pin tests take their list of bound
files from the configuration; the permanent link check verifies anchors only
into a fixed set of documents; the moved-path check leaves out
`docs/guide/examples/` and `docs/migration-guide-`. Each fails loudly or
matches today's files, so none blocks. Table padding in `AGENTS.md` and the
3.x-to-4.0 guide (note 7) is cosmetic. Filed as TCW-203.
