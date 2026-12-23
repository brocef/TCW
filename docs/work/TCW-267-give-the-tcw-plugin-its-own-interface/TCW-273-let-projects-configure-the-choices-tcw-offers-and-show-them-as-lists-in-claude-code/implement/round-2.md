# Implement round 2

Answers `review/round-1.md`, on 2026-12-22. Written by the session that leads the work, not by the author of round
1. Its commits are `8977e3cb2` and `97c392c98`.

## What was done, by the review's numbers

1. **The version.** The release note, `skills/configure/references/work.md` and `docs/development/use-cases.md` name
   TCW 4.4.2 as refusing `work.choices`. The spec says 4.5.0, which is what was run then, and stays as it is.
2. **Reviews by someone else.** The instruction of `here` in `tcw/work/choices.py` leaves out what a stage's own
   instructions give to someone else, such as a separate reviewer. Its description says so too.
3. **Apostrophes.** `skills/commands-drive-work-to-completion/SKILL.md`, `tcw work choice --help` and
   `skills/work/references/commands.md` say to leave them out of a note.
4. **Tests.** `tests/test_choice_wording.py` holds the instruction of six options, the rule to follow the option
   picked, and the advice on apostrophes in all three places that ask. Seven breaks were tried, one at a time in a
   copy, among them those the review listed. Each made a test fail.
5. **Python 3.11.** Round 1 now says what the review found when it ran it. Nothing in the code changed for it.

## What went wrong on the way

The first commit also put three skill files through the formatter, which this project keeps them out of. That added a
blank line that `tests/test_check_versions.py` forbids, and the whole suite failed on it. The second commit restored
the files and kept only the changed words.

## Records and documents

No record had to change: none states an option's instruction or the version. The documentation entries of round 1
still hold, with the three texts above corrected.

## Checks

- `python scripts/run_tests.py -j 8` at `97c392c98`, on Python 3.14: 11846 passed, 201 skipped in 287 s. Only this
  round was written after it.
- The three new test files on Python 3.11.18, at `8977e3cb2`: 100 passed.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

Nothing found in this round. The spec fixes only the options' labels, so it did not catch that "In this session" could
take in the review.

## Not checked

Whether a real agent follows the wording, and Windows.
