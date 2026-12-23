---
verdict: rejected
judges: 2
---

# Review round 2

Reviewed at `386dc34b5` by a second separate read-only agent, which wrote none of the code.
The lead session read the code behind each finding, and accepts them all.

## Checks

- `python3 scripts/test_mod.py`: 163 passed, 0 failed, also in a clean Linux container with
  the pinned Claude Code. It fails on a type error, on broken logic and with no test files.
- Six related pytest files: 164 passed. The whole suite was run by implement round 2 on this
  code: 11650 passed, 201 skipped.
- Documentation entries: implement round 2 invoked the `documentation-sync` skill.

## What implement must do

Two faults came from round 2's own fixes in `hooks/mod/mentions.ts`:

1. **A web address straight after `+`, `-`, `.` or a digit is no longer recognized,** so an ID
   inside it gets a title and a link. `+https://j.example/issues?selectedIssue=TCW-27`.
2. **The rule for HTML code is slow** when many tags are not closed: `<a ` repeated to 40,000
   characters takes 3.7 s, and took 20 ms before.

To include with them, being in the same lines or small:

3. `[TCW-27]: Fix the sorting of orders` is taken for the address of a link, so other
   `[TCW-27]` in the text get no title.
4. The picker no longer counts an ID in `<code>`.
5. Two reads of one item are not put in order (`hooks/mod/reading.ts`). When the first answer
   comes last, older text replaces newer, or its failure is shown over a good read.
6. Texts noted before `/clear` can be counted after it, if the list was not read yet.
7. A reload of the mod during a read leaves "reading…" on screen until `r`.
8. The spec's rule 6 must name the exception that implement round 2 left: an ID in unfenced
   code indented under a list item gets a title. The exception itself is acceptable.

## The findings of round 1

All five are fixed at their cause, apart from what 1 to 4 above say. The test for the option
pattern passed before the fix too, as implement round 2 says.

## Criteria

As in review round 1. Criterion 7 is met for the cases it names; findings 1 to 4 are outside
its wording. No fault was found in the CLI, the web app, the CI job, or what Codex, Pi and
older versions of Claude Code see. Not checked: a live session, Windows, the desktop app and
VS Code.
