---
verdict: accepted
judges: 1
---

# Review round 1

A read-only review of `2f0ec8f0..707c6054` on `fix/TCW-244`, by a reviewer
subagent (`tcw:reviewer`) that shared none of the implementing context, edited
no tracked file and moved no ticket. Its verdict depended on the Linux CI run,
which has since passed.

## Checks run

- Full suite on Windows 11, as CI runs it: 10044 passed, 196 skipped, 0 failed.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- CI on Linux, dispatched on the branch (run 49952337448): `pytest (3.11)` and
  `pytest (3.14)` each 10028 passed, 212 skipped; `web-build` passed.
  `test_the_write_back_commands_write_the_file_exactly[docs/O’Brien été 😀/x.md]`
  runs the printed command in a real POSIX shell there.
- `_json_text`, checked by script outside the repo:
  - every code point from U+0000 to U+10FFFF, alone, embedded and doubled;
  - lone surrogates and split surrogate pairs; `"`, `\`, control characters,
    U+2028, U+2029, U+FFFF, U+10000, U+10FFFF;
  - 300,000 random strings.

  The output was always ASCII and read back as the input, and it equalled
  `json.dumps` for every value inside the BMP.
- With `os.name` set to `posix`, `_write_back` printed byte for byte what main
  printed, for 11,382 random paths inside the BMP. With `os.name` set to `nt`,
  it was unchanged.

## Acceptance criteria

1. **Met.** The new test passes for all 7 paths. With `_json_text` replaced by
   `json.dumps`, the 😀 case fails with `StopIteration`.
2. **Met in the code, weakly tested** (F1).
3. **Met** by the Linux CI run above.
4. **Met.** Both entries are present.

## Findings

1. **F1, should-fix (test gap).** `WRITE_BACK_PATHS`' paths inside the BMP are
   all ASCII, so a `_json_text` that wrote `é` as `\U000000e9` passed every
   test. **Applied** in implement round 2.
2. **F2, nit.** The release note said "outside the Basic Multilingual Plane",
   and release notes ask for no jargon. **Applied** in implement round 2.

Pre-existing, informational: on Windows, a path holding `"` cannot be quoted
for Command Prompt. Windows file names cannot hold `"`.

## Not checked

- The stage text composed for this item: `tcw work stage prompt review TCW-244`
  needs Jira credentials, so the reviewer read the stage without the item.
