# Implement round 1 — Check tcw:// links written in Markdown's other forms

## What was done

On the branch `fix/link-forms`.

- `tcw/links.py` reads a `tcw://` link in each form in which Markdown makes one: with a title, in angle brackets, with spaces or line ends inside, as `<tcw://…>`, and as `[name]: tcw://…`, also in a quote or a list.
- `tcw validate`, the renames and `tcw migrate` all use it. A rename changes the address alone.
- The code in a file is found once, so many links beside much code take no longer than reading them.

## Test result

The whole suite, split by file, on the merged code: 11,026 tests passed, none failed and 201 were skipped, on Python 3.12.13 and on 3.14.6.

## What the plan or the spec got wrong

- The spec did not name a link that goes on in the next line of a quote. It is read now.
- A long run of links that are never closed took a time that grows with the square of its length. An address now stops at the next `](`.

## Records

Changed, as declared: `cli/reference-a-tcw-object`, `cli/validate-a-project` and `cli/mark-a-link-as-known-to-be-missing`.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- A link that was already broken in one of these forms is an error at once, with no warning first: it was always broken, and TCW-14's mark is there for one that must stay.
