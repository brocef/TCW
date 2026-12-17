# Spec — On Windows, make migrate's advice for putting a file back work in PowerShell, and with a % in the path

## Capability changes

None. `cli/migrate-a-tcw-3-x-project-to-tcw-4` does not describe the
write-back command's quoting. No record changes.

## Reproduction

Verified on Windows 11 with `main` at c6a42304. A progress record whose step
writes `<path>` with the text `one\n` was made in a scratch folder.
`_write_back(<path>, "A", <record>)` (`tcw/migrate/execute.py:235`) was then
run as the advice says: in Command Prompt as printed, and in Windows
PowerShell 5.1 with `& ` before it.

| Path | Command Prompt | Windows PowerShell 5.1 |
| --- | --- | --- |
| `docs/plain/x.md` | written | **not written**: `SyntaxError: unterminated string literal` |
| `docs/a & b/x.md` | written | **not written**: PowerShell parse error |
| `docs/c ^ d/x.md` | (TCW-234 test: written) | **not written**: `SyntaxError` |
| `docs/%USERNAME%/x.md` | **not written**: `StopIteration` (cmd expanded `%USERNAME%`, so no step matched) | — |
| `docs/$HOME/x.md` | — | **not written**: `SyntaxError` |

So in PowerShell the advice fails for **every** path, not only one holding
`&` or `^` as the request says. This is not a contradiction of the request,
which asks that the advice "run as printed, from Command Prompt and from
PowerShell, for any path". It is the same defect, wider than reported.

## Problem

- The program `_write_back` builds holds its strings as JSON, in double
  quotes (`execute.py:246-250`). `for_command_prompt` (`execute.py:257-271`)
  quotes it with `subprocess.list2cmdline`, which writes each inner `"` as
  `\"`. Windows PowerShell 5.1 does not escape an embedded `"` when it passes
  an argument to a program, so Python receives the program cut at the first
  `\"`. Hence the `SyntaxError` for every path.
- `for_command_prompt` escapes `& | < > ^` with `^` where cmd is outside its
  quotes, but does nothing about `%`. cmd expands `%name%` inside quotes and
  out, whenever `name` is a variable it has, so the path the program looks
  for is no longer the one in the record.
- The advice (`WRITTEN`, `execute.py:214-219`, with
  `COMMAND_PROMPT = "in Command Prompt (in PowerShell, with '& ' before it)"`,
  `:222`) gives one command for both shells. No single quoting is right for
  both: cmd reads `%` and not `$`, and PowerShell the reverse.

## Goals

1. On Windows the advice gives two commands, one quoted for Command Prompt
   and one for PowerShell. Each writes the file back exactly when run as
   printed in its shell, whatever the path holds.
2. On Windows the program passed to Python contains no `"`: its strings
   are Python string literals in single quotes.
3. On macOS and Linux the advice and its command are unchanged, byte for
   byte.

## Non-goals

- PowerShell 7 (`pwsh`) is not tested separately. It passes arguments
  correctly anyway, and the PowerShell command is valid there too.
- Paths holding a `"`: Windows forbids the character in a file name, and the
  record's paths are project-relative paths TCW wrote.
- The other advice texts (`KEEP`, `MOVED`, `LAST_RESORT`), which contain no
  command.

## Design

1. **The program.** On Windows, `_write_back` writes each string in the
   program as a single-quoted Python literal, with `\` and `'` escaped by
   `\`. On macOS and Linux the program stays as it is, JSON-quoted and
   joined by `shlex.join` (Goal 3).
2. **Command Prompt** (`for_command_prompt(argv)`): every argument is put in
   `"…"`. A `%` inside is written `"^%"`: the quote closes, `^%` is read by
   cmd as a plain `%`, and the quote opens again, so cmd never sees
   `%name%` as a variable. The C runtime joins the pieces into one argument.
   A run of `\` before a `"` that the quoting adds is doubled, as
   `list2cmdline` does, so the C runtime does not read it as an escaped
   quote. An argument holding `"` is refused (`ValueError`): none of TCW's
   arguments do.
3. **PowerShell** (`for_powershell(argv)`): `& ` and then every argument in
   `'…'`, with each `'` doubled. Inside single quotes PowerShell expands
   nothing (`$`, backtick, `%`), and with no `"` in an argument Windows
   PowerShell 5.1 passes it unchanged.
4. **The advice.** `WRITTEN`'s `{shell}, `{command}`` becomes `{run}`:
   - on macOS and Linux, ``in a POSIX shell, `X` `` (the same text as today);
   - on Windows, ``in Command Prompt, `A`, or in PowerShell, `B`, ``.

   The `COMMAND_PROMPT` constant, and its advice to add `& ` by hand, go:
   the PowerShell command now carries its own `& `.

## Abstraction litmus test

No new operation. The advice is text `tcw migrate` prints; how a command is
quoted for a shell is a private detail of the migration code.

## Use cases

- **S-12 Operating system:** the known gap on `tcw migrate`'s advice is
  removed, and its requirement is reworded: the advice gives a command for
  each Windows shell, each run as printed. (TCW-234 put the cmd quoting
  there.)
- **UC-1 to UC-8:** unaffected. The advice runs in the project folder, the
  same in every layout.

The checklist:

1. Where it looks: the same record and file as today.
2. Whose things: the one file the record says the run wrote.
3. Across projects: no.
4. Backends: neither. The advice is about files the migration wrote.
5. Who: a person reads and runs it, as today.
6. Harness: none.
7. Halfway: this text is part of the halfway story, and it now works in
   both Windows shells.
8. A single project: nothing changes off Windows.
9. Older or newer TCW: no file format changes.
10. Tests: run each command in the real `cmd.exe` and `powershell.exe`.

## Acceptance criteria

1. On Windows, for each of these paths, the Command Prompt command run in
   `cmd.exe` and the PowerShell command run in Windows PowerShell 5.1 each
   write the file back byte for byte, and write nothing else:
   `docs/plain/x.md`, `docs/a & b/c^d.md`, `docs/bob's notes/a b.md`,
   `docs/%USERNAME%/x.md`, `docs/$HOME/x.md` and
   `docs/50% (off) [x]/y;z.md`.
2. `for_command_prompt` and `for_powershell`, given an argument holding any
   of `& | < > ^ % $ ` ' ! ( ) [ ] ; ,` and spaces, are each run in their
   shell against a Python that prints its `argv`, and the argument comes
   through unchanged. Every argument also comes through unchanged with a
   `\` before a `%`, and at its end.
3. On Windows, the advice names both shells with a command for each, and
   no longer contains "with '& ' before it".
4. On macOS and Linux, `_write_back` and the advice are byte for byte as
   before. A test pins the POSIX command for a fixed path.
5. `for_command_prompt` refuses an argument holding `"`.

## Risks

- **A long line.** Every argument is now quoted, and the advice carries two
  commands. Both are far under cmd's 8191-character limit for a project
  path.
- **`"^%"` depends on cmd reading the command line as typed**, not from a
  batch file, where `%` follows other rules. The advice says to type or
  paste it at the prompt, and the test runs it that way, as `cmd` reading
  standard input.

## Notes

The PowerShell failure for every path was missed by TCW-234's QA, which ran
the command in Command Prompt only.
