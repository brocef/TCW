# Implement round 1 — Make tcw validate usable as a gate: suppressible references and graded exit codes

## What was done

On the branch `feat/validate-gate`.

- A missing link is kept out of the errors by `<!-- tcw: known-missing -->` directly after it. A mark that is untrue, misplaced or misspelled is a warning.
- `tcw validate --allow dangling-links` prints the same findings and exits 0 when missing links are the only errors.
- The run ends with a line for each check: `pass`, `fail`, or `skip` with the reason. A check that did not run to its end never says `pass`.

## Test result

The whole suite, split by file, on the merged code: 11,026 tests passed, none failed and 201 were skipped, on Python 3.12.13 and on 3.14.6.

## What the plan or the spec got wrong

- The spec said that the output of a project without a mark stays the same to the byte. One message changed: a link to an object behind a folder that cannot be read now says so, where it said that there is no such object. The spec, the changelog and the release note name it.
- Reasons to skip were missing for several early ends, among them five in the Jira checks, and for a resource that is not text.

## Records

New: `cli/mark-a-link-as-known-to-be-missing`. Changed: `cli/validate-a-project`. Both as declared.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- A known missing link is marked by a comment beside it, not by a list in the configuration: the comment is seen by whoever edits the text, and goes when the link goes.
- No new exit code. Codex, asked as an advisor, preferred one for missing links only. An option that the person running the check chooses keeps the meaning of the present codes.
- A link to a project that nobody declares is not covered by the mark: that is a problem in the configuration, not in the text.
