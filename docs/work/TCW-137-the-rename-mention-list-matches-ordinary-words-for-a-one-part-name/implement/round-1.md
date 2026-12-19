# Implement round 1 — The rename mention list matches ordinary words for a one-part name

## What was done

On the branch `fix/TCW-137`.

- `_named_by` in `tcw/rewrite.py` decides whether a line names an old identifier. A term or a capability with one part counts by its full identifier, alone in a code span, or in a command on the same kind of record. For a term, a field's value in a `tcw capabilities` command counts too.
- Names of several parts and work items are matched as before.
- The guide says when a name of one word is listed.

## Test result

11,445 tests pass and 201 are skipped on Python 3.14 and on 3.12, on the four items merged together (TCW-193, TCW-205, TCW-137, TCW-264).

Each part of the rule was broken in turn (seventeen changes), and a test fails for each.

## What the plan or the spec got wrong

The spec let a term count only in `tcw taxonomy` commands. A capability names its terms with `--field Subject=<term>`, so the review asked for that form too, and the spec now has it.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- A one-part name in a plain sentence, meant as a reference, is no longer listed, since nothing in the text tells it from the word. It was one line among many that are not references.
- TCW-114 Design 6.4 asked for the old match. This item changes that rule, and the spec says so.
- Work items keep the plain match: their folder starts with a date.
