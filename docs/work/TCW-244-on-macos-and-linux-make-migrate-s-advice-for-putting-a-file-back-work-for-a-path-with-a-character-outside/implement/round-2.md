# Implement round 2

Answers review round 1's two findings, both test and wording only; no code
changed.

## What was done

1. **F1:** `test_the_posix_literal_is_json_for_any_text_inside_the_bmp` checks
   `_json_text(value) == json.dumps(value)`, and that it reads back, for:
   - `docs/O’Brien été/x.md`;
   - U+2028, U+2029 and U+FFFF;
   - CJK and Cyrillic text;
   - a lone surrogate;
   - `"`, `\`, `\x01` and `\x7f`.

   `test_the_posix_literal_reads_back_a_character_outside_the_bmp` checks an
   ASCII literal that reads back for U+1F600, U+10000 and U+10FFFF.
2. **F2:** the release note now says "holds an emoji", without the term.

## Tests

- Mutation: `_json_text` escaping every non-ASCII character (`> 0x7F` in place
  of `> 0xFFFF`) fails 4 tests. Before this round, it passed all 7. Restored.
- The migrate advice's POSIX tests: 13 passed.

## What the plan or spec got wrong

Nothing beyond the gap F1 found.

## Records changed

None.

## Rejections answered

None: review round 1 accepted the item, and both findings were applied.

## Autonomous decisions

- Accepted F1 and F2 as written, without advisors: each is a test or wording
  change that cannot alter behavior.
