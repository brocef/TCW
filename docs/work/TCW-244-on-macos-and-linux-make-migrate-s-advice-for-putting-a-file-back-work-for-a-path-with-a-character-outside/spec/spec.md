# Spec — On macOS and Linux, make migrate's advice for putting a file back work for a path with a character outside the BMP, such as an emoji

## Capability changes

None.

## Reproduction

Main's CI after the merge of `fix/windows-442` (run 49947358959, Python 3.11
and 3.14 on Linux) failed one test:
`test_the_write_back_commands_write_the_file_exactly[docs/O’Brien été 😀/x.md]`.
The printed command exited 1 with a `StopIteration`.

Reproduced on Windows, by running the POSIX command's argv
(`shlex.split`) with `os.name` patched to `posix`: the same `StopIteration`.

## Problem

`_write_back` (`tcw/migrate/execute.py`) builds the POSIX program's string
literals with `json.dumps`. JSON writes a character outside the Basic
Multilingual Plane as a surrogate pair: 😀 becomes `\ud83d\ude00`. Python reads
that pair in a string literal as two lone surrogates, not as 😀. So
`s.get("write") == <path>` never matches the record, `next()` raises
`StopIteration`, and nothing is written.

The Windows commands are not affected: they use `_python_text` (TCW-235),
which writes `\U0001f600`. The test path was added by TCW-235's review round 1
(finding 5), and it ran only on Windows before the merge.

## Goals

- The macOS and Linux advice writes the file back for any path, a character
  outside the BMP included.
- Every path that worked before is printed byte for byte as before.

## Non-goals

- The Windows commands, which already work.
- Any other change to the advice's wording or quoting.

## Design

A new `_json_text(value)` writes each character as `json.dumps` writes it,
except a character above U+FFFF, which it writes as `\UXXXXXXXX`. The POSIX
program uses it in place of `json.dumps`. For a value with no such character,
the result is exactly `json.dumps(value)`.

## Abstraction litmus test

No store operation is added or changed: this is the text of an advice message.

## Use cases

None of the setups change. The advice runs where `tcw migrate` runs, the same
way in every setup (UC-1 to UC-5); this changes only the literal in its
command on macOS and Linux.

## Acceptance criteria

1. On every system, the macOS and Linux command's argv (`shlex.split`), run
   with `os.name` patched to `posix`, writes the file exactly for each
   `WRITE_BACK_PATHS` path, `docs/O’Brien été 😀/x.md` included
   (`test_the_posix_program_writes_the_file_exactly_on_any_system`).
2. For each path with no character outside the BMP, the program holds
   exactly `json.dumps(path)`.
3. `test_the_write_back_commands_write_the_file_exactly` passes on Linux in CI.
4. A changelog and a release-note entry record the fix.

## Risks

Low. Only a path with a character above U+FFFF prints differently, and it
did not work before.
