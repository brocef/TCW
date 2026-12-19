# Spec — Check tcw:// links written in Markdown's other forms: with a title, in angle brackets, or by reference

Line numbers are those of the branch of TCW-14, `feat/validate-gate`, which this change is built on: it changes the same functions.

## Capability changes

Changed: `cli/reference-a-tcw-object` (which forms are links), `cli/validate-a-project` (all of them are checked), and `cli/mark-a-link-as-known-to-be-missing` (which forms a mark can follow). None new, none removed.

## Reproduction

In a project `shop` with the term `till`, described by:

```markdown
[a](tcw://shop.taxonomy/never-was "title")
[b](tcw://shop.taxonomy/never-was)
[c](tcw://shop.taxonomy/never-was)
<tcw://shop.taxonomy/never-was>
[d][ref]

[ref]: tcw://shop.taxonomy/never-was
```

`tcw validate` prints no finding and exits 0. It should print five errors. Tried on 2026-12-18 with each form. The request does not name the fourth, `<tcw://…>`.

After `tcw taxonomy rename desk table`, `[e](tcw://shop.taxonomy/desk "the desk")` still names `desk`. The rename says so (`names shop.taxonomy/desk, not rewritten`) and does not mend it.

## Problem

`_LINK_RE` (`tcw/validate.py:59`) is `\]\((tcw://[^)\s]+)\)`: the address must follow the parenthesis at once and be followed by the closing one. `links_outside_code` (`:109`) uses it, and is the only reader of links for `tcw validate` and for what a rename or a move rewrites (`tcw/rewrite.py:356`).

`tcw migrate` has a copy of the pattern, `_LINK_RE_3X` (`tcw/migrate/legacy.py:526`). If `tcw validate` alone learned the other forms, a 3.x address in one of them would be reported as `a TCW 3.x reference`, with the advice to run `tcw migrate`, which would not find it. TCW-220 mended the same disagreement for `TCW://`.

The web app is not affected. It reads the links of the page after the `marked` library has made them. Tried with that library: all five forms above are displayed as links. So is `<a href="tcw://…">`.

TCW-155 left reference links and `<tcw://…>` out, because no reader handled them in any case. That was a limit of its subject, upper-case schemes, and no decision against them.

## Goals

1. `tcw validate` checks every link that Markdown makes of a `tcw://` address.
2. A rename or a move rewrites the address in each, and changes nothing else of the link.
3. `tcw migrate` finds 3.x links in the same forms.

## Non-goals

- HTML, `<a href="tcw://…">`. It is not Markdown, and reading HTML is another matter.
- A bare address in the text. It is not displayed as a link.
- Addresses inside code, which stay text.
- Whether a reference is used, or defined twice. A definition is checked wherever it stands, since its address is what can go stale.
- An address that holds a space or is otherwise no link in Markdown, such as `[x](tcw://a b)`. It is displayed as text.

## Design

**One description of the forms, used by all three readers.** Three patterns, with the address as a group, its scheme in any case:

| Form           | Examples                                                                                                                                        |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| in parentheses | `](tcw://x)`, `]( tcw://x )`, `](<tcw://x>)`, each with an optional title in `"…"`, `'…'` or `(…)`                                              |
| definition     | `[ref]: tcw://x` at the start of a line, also in angle brackets, after a quote or list sign, with the address on the next line, or with a title |
| automatic      | `<tcw://x>`, where it is not part of one of the two above                                                                                       |

A title may hold a `)` or an escaped quote. Spaces and at most one line break may stand between the parts, as Markdown allows.

`links_outside_code` yields, besides what it yields today, the position where the whole link ends. `tcw/migrate/legacy.py` uses the same patterns on its own text without code. The order stays that of the file.

**The mark.** `<!-- tcw: known-missing -->` counts directly after a link of the first and the third form, so after the closing parenthesis or angle bracket. It cannot follow a definition: Markdown does not read `[ref]: tcw://x <!-- … -->` as a definition, so the link would be displayed as text. A mark on a link by reference (`[d][ref]<!-- … -->`) stays a warning. The guide says to write such a link with its address in parentheses.

**Messages do not change**, except that the warning for a mark that follows no link keeps naming the plain form as the one to write.

**Decision: an error at once, and no period with a warning.** A project may see new errors. They are links that do not work today, and `--allow dangling-links` or the mark lets a script pass meanwhile. The release note says so.

## Abstraction litmus test

No new operation. Links stand in documents, which the repository owns in both modes, so they may be read as files.

## Use cases

- UC-1 to UC-5 and UC-8: the same in each, since a link is looked up as today once it is found.
- UC-6: a link in one of these forms to a project that is not on this machine becomes `unresolved`, where it was skipped. The run still exits 0.
- S-6: a script that runs `tcw validate` may fail after the upgrade on a link that was broken before. See the decision above.
- The document describes no setup that this adds to.

## Acceptance criteria

1. Each of these, with an address that does not exist, gives exactly one error that names the address: `[a](X "t")`, `[a](X 't')`, `[a](X (t))`, `[a](X "a) b")`, `[a](<X>)`, `[a]( X )`, `[a](X` with the title on the next line, `<X>`, `[ref]: X`, `[ref]: <X> "t"`, `[ref]:` with the address on the next line, `> [ref]: X`, `- [ref]: X`. The same with an address that exists gives none.
2. `[a](X)` gives the same output as before, to the byte, also for `TCW://`.
3. Each form inside a code span or a fenced block gives nothing. Nor do `X` alone and `<a href="X">`.
4. A rename changes only the address in each form of criterion 1: the title, the angle brackets and the spaces stay.
5. `tcw migrate` converts a 3.x address in each form of criterion 1.
6. A mark directly after `[a](X "t")`, `[a](<X>)`, `[a]( X )` and `<X>` hides the missing link and is counted. A mark after `[d][ref]` is a warning.
7. A file of 1 MB made of `[`, `](`, `<` and `"` is read in under a second: no pattern takes time that grows with the square of the file.
8. `tcw validate` on this repository gives no error.

## Risks

- New errors in projects that use these forms (the decision above). In this repository's documents, examples and skills the forms occur three times, each in a text that describes them, and 186 links have the plain form.
- A pattern with several optional parts can become slow on text that almost fits. Criterion 7 covers it.

## Notes

- Criterion 1's list was checked against what `marked`, the library of the web app, displays as a link.
