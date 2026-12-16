# Spec — Print tcw validate's closing lines after the findings they refer to

## Capability changes

None. [Validate a project](tcw://tcw.capabilities/cli/validate-a-project)
already says the findings go to standard output and the closing count and the
notes about the run go to standard error; it says nothing about their order,
so this fix brings the command in line with the record without changing it.

## Reproduction

Verified on 2026-12-16 against `main` at `4d0d4ca54`, with a project whose
taxonomy store holds a loose `sample.yaml` containing `a: [unclosed`, and
`tcw validate` run as its own process with standard output and standard error
sent into one pipe (`subprocess.run(..., stdout=PIPE, stderr=STDOUT)`):

```
taxonomy and capabilities checks skipped: a YAML problem above stops them
1 error, 0 warnings, 0 unresolved
error: docs/taxonomy/invoice/sample.yaml: while parsing a flow sequence in ...
```

Two defects show at once. The note says "a YAML problem above", but nothing
is above it: the YAML error is the last line. And the closing count, which
should close the run, comes before the finding it counts. In a terminal the
second defect does not show (a terminal's standard output is written line by
line), but the first does: the note is printed before the findings in every
setting.

What should happen: the finding first, then the note, then the count.

## Problem

`_cmd_validate` (`tcw/cli.py:307-341`) prints in this order:

1. each `TCW_PROJECT_<ID>` override in effect, on standard error
   (`tcw/cli.py:324-328`);
2. each note `validate` collected about the run, on standard error
   (`tcw/cli.py:334-335`). The notes come from `tcw/validate.py:718-720`
   ("taxonomy and capabilities checks skipped: a YAML problem above stops
   them") and `tcw/validate.py:953-956`, returned through `tcw/validate.py:762-764`
   ("references in these files were not checked, because the files could not
   be read: …");
3. with `--remote`, the narration of the remote checks, on standard error,
   inside `_validate_remote` (`tcw/cli.py:416-417`), such as "the remaining
   remote checks were skipped, since Jira rejected the credentials", which
   follows the error finding it explains (`tcw/work/jira/remote.py:105-108`);
4. the findings, on standard output, then the closing count on standard
   error, in `_report` (`tcw/cli.py:370-380`).

So every line about the run that is not an override is written before the
findings it explains, and the closing count is written after the findings
only in the order of `print` calls, not in the order a reader of one pipe
sees. Python holds standard output back in a buffer when it is not a
terminal and writes standard error at once, so in a pipe that carries both
the buffered findings come out last, at exit.

TCW-202 fixed the same two defects in `tcw work rename` and `move`
(`tcw/move.py:477-486`, commit `4aae3f10c`): print standard output first,
call `sys.stdout.flush()`, then print the closing line on standard error.

**The sweep.** TCW-202's spec searched `tcw/` for output lines that say
"above" or "below" of other output, and found only `tcw/move.py` (fixed by
TCW-202) and this note. Repeated here
(`grep -rn '\babove\b\|\bbelow\b' tcw --include=*.py`, read by hand): no
other output line refers to lines above or below it. Searching for the other
half, a count or summary on standard error that follows lines on standard
output (`grep -rn '== 1 else' tcw`, and every `file=sys.stderr` in
`tcw/cli.py`), finds only `_report`: `tcw capabilities check` prints no
closing line and already flushes (`tcw/capabilities/cli.py:208`), and
`tcw migrate`'s own check reuses `collect_findings` but prints its own report
(`tcw/migrate/execute.py:533-551`), not `_report`. The sweep is
repository-wide and finds nothing further.

## Goals

- `tcw validate` writes, in this order: the overrides in effect (unchanged:
  before everything, since a project graph problem ends the run and they
  explain it); the findings on standard output; then, on standard error, the
  notes about the run and the remote narration; then the closing count.
- That order holds when both streams share one pipe, not only in a terminal.

## Non-goals

- Rewording any line, or moving any line from one stream to the other.
- The override lines: they stay first, as `tcw/cli.py:319-323` and the guide
  (`docs/guide/linking-and-validation.md:170-175`) say.
- Printing findings as they are found (streaming). Findings are collected
  before any is printed today, and stay so.
- `tcw migrate`'s report of the check after its run, which prints its own
  lines.
- TCW-220, which changes which 3.x links `tcw migrate` rewrites; it changes no
  line `tcw validate` prints.

## Design

**D1. Run lines follow the findings.** `_cmd_validate` stops printing the
notes before `_report`, and `_validate_remote` stops printing its narration
itself: it returns the narration with its findings. `_report` takes the lines
about the run as an argument and prints, in order: each finding on standard
output; then each run line on standard error, the offline notes first and
the remote narration after them, which is the order they were produced; then
the closing count. A project graph problem still ends the run at once
(`tcw/cli.py:331-333`), with no notes, as today.

**D2. Standard output is flushed before the first line on standard error
that follows it.** `_report` calls `sys.stdout.flush()` after the findings and
before the run lines and the count, as `tcw/move.py:484` does. A reader that
closed the pipe makes the flush raise `BrokenPipeError` inside the command,
which `tcw/cli.py`'s `main` already handles the same way as its own flush at
`tcw/cli.py:513`.

**D3. Scripts see no change.** A script that reads standard output gets the
same findings in the same order; one that reads standard error gets the same
lines, with the remote narration now after the offline notes (it already was)
and both after nothing it could read in between. The exit codes do not
change.

**D4. The guide says where the run lines are.**
`docs/guide/linking-and-validation.md:170-175` says a check that was skipped
goes to standard error; it adds that those lines follow the findings, and the
count closes the run.

## Abstraction litmus test

No new operation, and no operation changed: this changes the order in which
one command prints what it already computed. Nothing reaches a backend.

## Use cases

- **UC-1 A single project in its own repository**: the reader of a failing
  `tcw validate` sees the YAML error before the note that points at it. No
  configuration, output or time cost.
- **UC-2, UC-3, UC-4, UC-6, UC-7, UC-8**: the same command, the same order;
  the lines about related projects that are not available are findings
  (`unresolved`), printed with the other findings, and unchanged.
- **UC-5 / S-3 Jira backend**: with `--remote`, the narration follows the
  findings it explains; the exit code 5 for an unreachable Jira is unchanged.
- **S-6 Unattended and automated runs**: CI and agents usually read both
  streams through one pipe; this is the case the fix is for. Exit codes and
  what each stream holds are unchanged.
- **S-8 Partial failure**: a graph problem ends the run as before; an
  unreachable Jira is still one `unresolved` finding plus narration.
- **S-12 Operating system**: Python buffers a piped standard output on every
  system; the explicit flush makes the order the same everywhere.
- **S-1, S-2, S-4, S-5, S-7, S-9, S-10, S-11**: not touched; no file, key or
  harness feature is involved.

Checklist: 1 no change in where it looks; 2 writes nothing; 3 reads across
projects exactly as before; 4 no backend operation; 5 no person assumed;
6 nothing carried by a harness feature; 7 covered under S-8; 8 no cost to
UC-1; 9 no file format or key; 10 the tests run the command as its own
process with both streams in one pipe, the setup the defect needs.

## Acceptance criteria

1. Run as its own process with standard error sent into standard output's
   pipe, in a project whose taxonomy store holds a malformed YAML file,
   `tcw validate` prints the YAML error line, then the line
   "taxonomy and capabilities checks skipped: a YAML problem above stops
   them", then the closing count `1 error, 0 warnings, 0 unresolved` as the
   last line, and exits 1.
2. Run the same way in a project with an unreadable work item file (so the
   "references in these files were not checked" note is produced), the note
   comes after every finding and before the closing count.
3. Run in process (the `tcw` test fixture, which captures the streams
   separately), standard output holds exactly the findings it held before
   this change, and standard error ends with the closing count; the existing
   tests that look for "checks skipped" on standard error still pass.
4. With `--remote` against the fake Jira the tests use, a narration line
   produced by the remote checks is printed after the findings and before
   the closing count on standard error, and the exit code is as before.
5. A `TCW_PROJECT_<ID>` override line is still the first line of standard
   error.
6. `docs/guide/linking-and-validation.md` says the lines about the run follow
   the findings and the count comes last.
7. The suite passes as CI runs it (bare `pytest`).

### Coverage

| #   | D1                         | D2                    | D3                       | D4                                   |
| --- | -------------------------- | --------------------- | ------------------------ | ------------------------------------ |
| 1   | yaml-note subprocess test  | same test (one pipe)  | n/a: one stream read     | n/a: code only                       |
| 2   | unreadable-file note test  | same test (one pipe)  | n/a: one stream read     | n/a: code only                       |
| 3   | existing in-process tests  | n/a: streams separate | existing in-process tests| n/a: code only                       |
| 4   | remote narration test      | n/a: in process       | remote narration test    | n/a: code only                       |
| 5   | override-first test        | n/a: stderr only      | override-first test      | n/a: code only                       |
| 6   | n/a: docs                  | n/a: docs             | n/a: docs                | guide read at review                 |

## Risks

- **A test or tool that reads both streams together and expects the old
  order.** Searched at plan time; the in-process tests read the streams
  apart.
- **The flush raising on a closed standard output.** Handled as `main`
  handles its own flush (D2).
- **Remote narration printed later.** It is already collected in a list
  before printing (`tcw/work/jira/remote.py:51-64`), so nothing a user saw
  earlier now comes later in time; only its place relative to the findings
  changes.

## Notes

- The request cites `tcw/validate.py:694-695` and `tcw/cli.py:332-333`; the
  lines have moved since to `tcw/validate.py:718-720` and
  `tcw/cli.py:334-335`. Same code.
