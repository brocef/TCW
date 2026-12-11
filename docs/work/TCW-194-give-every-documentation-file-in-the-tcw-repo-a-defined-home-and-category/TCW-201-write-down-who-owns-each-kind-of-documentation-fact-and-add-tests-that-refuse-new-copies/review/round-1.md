---
verdict: accepted
judges: 1
---

# Review round 1

This was a multi review with three parts:

- a separate, read-only adversarial reviewer agent, which did not write the code;
- Codex, in a read-only sandbox (confirmed in its session header);
- the local model `bllm`, given five slices, each cut on whole functions or paragraphs.

The lead session wrote this file from the reviewer's report. The review covered branch `impl-201` at `eec690ef` (8 commits). It ended NOT DONE, with one fix owed to the split-table test and three small notes. The lead made all four after the review (below) and checked them. All three reviews produced usable output. `bllm` answered "no defect" on the blank-line split, and the reviewer rejected that answer.

## Checks run for this round

- **Guard 1, the heading check.** Each of these makes the right test fail:
  - putting back the old owned-files condition;
  - checking headings only within one file;
  - renaming a real heading that seven links point to.

  `anchor()` makes the same anchor GitHub does for every heading in use outside `docs/work/`, duplicates included. The 47-file owned set is pinned, and the scans pass over it.
- **Guard 2, the close-copy test.** It matches TCW-197 Design 5.2: five-word runs, shared runs counted over the smaller paragraph, a threshold of 0.8, at least 20 words, and the right pairs compared. The allowed list catches both a new copy and an entry gone stale. A phrase that later matches a different paragraph either fails as stale or still covers the same copy.
- **The split-table test.** It raised no false alarm on a table followed by a paragraph, a table in a list, a table in a block quote, or a table inside a fence. It reports `[241, 319]` at `67bbd3d6^`.
- **The rules and the entries.** All 8 rules and all 17 rows of the Design 1a table are present with the same owners. The reviewer spot-checked seven of the linked guide sections. `tcw work docs` prints all five reworded entries, and `tests/test_repo_lifecycle.py` pins them. The sentence in `documentation-sync.md` is accurate.
- **Nothing else changed.** No file under `skills/` or `docs/guide/` changed, and neither did `README.md`, `test_exit_code_tables.py` or `test_configuration_text_home.py`. `capabilities.yaml` is empty, which is right.
- **Suite.** The full suite comes from implement round 1: bare `pytest` at `eec690ef`, 9282 passed, 115 skipped.

## Acceptance criteria

AC-1 to AC-8 were met at `eec690ef`. AC-6 was met only as the spec worded it, and the spec's rule was too narrow (finding 1).

## Fixed after this review (commit `9a5725a0`)

1. **A table split by a paragraph with blank lines around it was not caught.**
   - **The failure:** `| a | b |`, a separator row, `| 1 | 2 |`, a blank line, `A paragraph.`, a blank line, then `| 3 | 4 |` gave no report. That is the commonest way to break a table.
   - **The new rule:** every run of table rows must open with a header row and a separator row. A row is now reported whenever the line before it is not a row and the line after it is not a separator. The spec's Design 5 rule is revised to match, with a dated note.
   - **Checked:**
     - the wider rule reports nothing in today's files;
     - it still reports `[241, 319]` at `67bbd3d6^`;
     - a new test pins the blank-line case;
     - putting back the old rule makes that test fail.

     Two further tests pin that a table after a blank line, or at the top of a file, is not reported. They replace the old "first line is never reported" test.
2. **"The checks" in `docs/development/documentation.md`** now says the close-copy test cannot see a copied table, a copied list of short items, or a copied sentence of fewer than twenty words.
3. **The rules link the close-copy test prints** in its failure message is now checked against the headings of that file. Changing the link makes the new test fail.
4. **The "Copies that already exist" paragraph** now names and links the section the documentation entries point at, "Who owns each kind of fact".

The five affected test files give 255 passed.

## Needs a separate change

Markdown that none of the checked files uses today. Each would fail loudly rather than let something through:

- a fence opened with four backticks;
- inline HTML in a heading;
- a setext heading (a heading underlined with `=` or `-`);
- an `<a id>` anchor;
- prose that starts a line with `|`.

These suit TCW-203, or a later item if one ever appears.
