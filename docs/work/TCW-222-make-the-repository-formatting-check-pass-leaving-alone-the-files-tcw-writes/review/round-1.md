---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`) on fix/TCW-222 at
92e1786c; recorded by the coordinating session, which checked each finding.

## Findings

1. **Accepted, blocking: the Python suite fails (25 tests).** Prettier put a
   blank line after the front matter of every `skills/*/SKILL.md`
   (`tests/test_check_versions.py`, 16), a blank line between each
   `<!-- tcw-example: ... -->` marker and its fence in README and five guides
   (`tests/test_doc_samples.py`, 6), a four-backtick fence in the 2.8 to
   3.0.0 guide that `tests/test_migration_guide.py`'s own fence pattern does
   not read (2), and a 61st line in the Jira implement prompt
   (`tests/test_shipped_prompts.py`, 1).
2. **Accepted, blocking: printed prompts change structure.** Through
   `tcw.work.passages.filter_backend`, indented instructions in
   `tcw/work/prompts/inbox.md` and `tcw/work/procedures/create-work.md` leave
   their list items (create-work's Unattended-only rule then reads as
   general), and blank lines split sentences in `implement.md` and
   `triage-issues.md`. The spec promised no change to text TCW prints.
3. **Accepted, minor:** the comment over `examples/**/docs/` and
   `examples/**/.tcw/` says TCW writes those files; some there (example
   prompt files, notes) are hand-written.
4. **Accepted, minor:** the spec named the wrong file for the widened fence,
   and criterion 2 is contradicted by the item's own upcoming entry.
5. **Separate change, not filed:** fence patterns in the tests do not handle
   a closing fence longer than its opening, or indented fences; nothing in
   the repository needs that.

Verdict: rejected. The fix: leave `tcw/work/prompts/`,
`tcw/work/procedures/` and `skills/` out of the check and restore them; let
the sample test accept the blank line; keep the 2.8 guide's block as it was.
