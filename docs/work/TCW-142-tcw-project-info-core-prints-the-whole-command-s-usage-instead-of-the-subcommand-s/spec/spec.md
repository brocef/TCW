# Spec — An argument a command does not take is reported with that command's usage

_Written in an autonomous run with no person present. Each decision taken in
the user's place is marked **Decision** and gives its reason and the
assumption it rests on._

## Capability changes

None.

`tcw.capabilities/cli/rely-on-one-output-contract` already promises the
behavior this item restores: "An error is one line starting with the
command's own words, for example `tcw work advance: …`; when the command line
itself is malformed — an unknown option, a missing argument — the argument
parser first prints a `usage:` block, then that error line." Today an unknown
option or extra word given after a command breaks that promise; after this
change the code keeps it. The record's text needs no edit.

**Decision:** no `capabilities.yaml` is written. Items with no capability
change in this repository have none (TCW-104 and TCW-105, for example), and
the record already describes the fixed behavior. Assumption: the ledger
records what a user can do, not each defect fixed in it.

No taxonomy terms are added or changed.

## Reproduction

Run on `main` at `83b64925`, with `tcw 4.1.2` installed from this checkout
(`python -c "import tcw; print(tcw.__file__)"` prints
`/Users/brian/Projects/TCW/tcw/__init__.py`):

```
$ tcw project info core
usage: tcw [-h] [--version] [-C <folder or tcw://<id>.path/>]
           {validate,serve,migrate,taxonomy,capabilities,work,project} ...
tcw: error: unrecognized arguments: core
$ echo $?
2
```

Standard output is empty (`tcw project info core 2>/dev/null | wc -c` prints
`0`). The same happens for every command, for example:

```
$ tcw work list extra1 extra2
usage: tcw [-h] [--version] [-C <folder or tcw://<id>.path/>]
           {validate,serve,migrate,taxonomy,capabilities,work,project} ...
tcw: error: unrecognized arguments: extra1 extra2
$ tcw taxonomy list zzz
...
tcw: error: unrecognized arguments: zzz
```

**What should happen:** the usage of the command that received the argument,
and an error line starting with that command's name:

```
usage: tcw project info [-h] [--json]
tcw project info: error: unrecognized arguments: core
```

exit code 2, standard output empty. That is how the same command already
reports a missing argument: `tcw work show` prints the usage block that
starts `usage: tcw work show [-h] [--scope {own,up,down,all}]`, then
`tcw work show: error: the following arguments are required: slug`.

Criterion 4's case, an unknown option before the first command word, already
behaves as it should, and must stay so:

```
$ tcw --tcw-not-an-option work list
usage: tcw [-h] [--version] [-C <folder or tcw://<id>.path/>]
           {validate,serve,migrate,taxonomy,capabilities,work,project} ...
tcw: error: unrecognized arguments: --tcw-not-an-option
```

## Problem

- `main` parses the whole command line with the root parser's `parse_args`
  (`tcw/cli.py:483`).
- Each command's parser is reached through argparse's subcommand action. In
  every Python version TCW supports (`requires-python = ">=3.11"`,
  `pyproject.toml:10`; CI runs 3.11 and 3.14, `.github/workflows/test.yml:66`),
  that action calls the command parser's `parse_known_args`, not
  `parse_args`. Any argument the command parser does not recognize is
  handed back up and stored on the result, "so that the top level parser can
  decide what to do with them" (argparse's own comment in
  `_SubParsersAction.__call__`; checked on 3.12.13 and 3.14.6).
- The root's `parse_args` then finds those leftovers and calls its own
  `error`, which prints the root's usage and the prefix `tcw:`. So the root
  reports an argument that it never received.
- Errors raised while a command parser is parsing (a missing argument, an
  invalid choice) are reported by that parser itself, which is why they
  already show the command's usage. Only leftovers take the other path.
- Every parser in the tree is a `SuggestingParser` (`tcw/cli_suggest.py:98`):
  `add_subparsers` gives every child its parent's class. Its
  `parse_known_args` (`tcw/cli_suggest.py:113-118`) already tells the root
  apart from the other parsers, through `_tcw_root`, which `attach_index`
  sets on every parser in the tree (`tcw/cli_suggest.py:202-213`, called at
  `tcw/cli.py:477`).

**Sweep.** The defect belongs to the one parser tree `build_parser` makes, so
every `tcw` command has it; the reproduction above shows three groups. A
search of the repository for `add_subparsers` finds it only under `tcw/`
(`tcw/cli.py:443`, `tcw/project_cli.py:58`, `tcw/taxonomy/cli.py:167`,
`tcw/capabilities/cli.py:251`, `tcw/work/cli.py:916, 1063, 1103, 1117`), all
in that tree. The other argument parsers in the repository
(`evals/run_evals.py:318`, `evals/grade.py:678`, `evals/seed_fixture.py:852`,
`scripts/cut_version.py:174`, `tests/serve/jira_launcher.py:98`,
`tests/migrate/record_3x_listings.py:159`) have no subcommands, so their own
parser is the one that received every argument and their reports are already
right.

## Goals

1. An argument that a command does not take, given after the command's name,
   is reported with that command's usage and the error line
   `tcw <command>: error: unrecognized arguments: <the arguments>`, for every
   command at once, including commands added later.
2. The exit code stays 2, and standard output stays empty.

## Non-goals

- Changing which arguments any command accepts. A word that an optional
  positional argument takes today, such as the item in `tcw work path x`, is
  still taken and is not a leftover.
- A "did you mean" hint for an unknown option. `SuggestingParser` suggests
  only for a mistyped command name (`tcw/cli_suggest.py:120-140`); adding one
  for options would be a separate item.
- Arguments given before the first command word, such as `tcw --zz work
  list`. The root received them, so the root's usage and the `tcw:` prefix
  are already right, and they stay as they are.
- Rewording argparse's message. The words `unrecognized arguments:` stay
  argparse's own.

## Design

1. **Each command parser reports its own leftovers.** When a parser that is
   not the root finishes parsing and has arguments left over, it calls its own
   `error` with argparse's message, `unrecognized arguments: ` followed by
   the leftovers joined by spaces. argparse's `error` prints that parser's
   usage to standard error, then `<its prog>: error: <message>`, and exits
   with code 2. The prog of a command parser is the full command, such as
   `tcw project info`.
2. **The place is `SuggestingParser.parse_known_args`.** It is the one method
   every parser in the tree runs, and argparse calls it on the command parser
   in every supported Python version. Fixing it there covers every command,
   and any command added later, with no list of commands to keep up to date.
   It also covers every caller of the parser, not only `main`: the suite's
   own `build_parser().parse_args(...)` calls get the same behavior.

   **Decision:** the fix is in the parser class rather than in `main`. The
   other way, parsing with `parse_known_args` in `main` and handing the
   leftovers to the parser that `args._command` names, works only for
   commands run through `main`, and would leave two places that report
   leftovers. Assumption: no caller relies on a command parser handing its
   leftovers back up; a search for `parse_known_args` and `REMAINDER` in the
   repository finds no such caller.
3. **A command group passes nothing up either.** A group's parser (`tcw work`,
   `tcw work tags`) only ever has leftovers that came from the command below
   it, and that command has already stopped with its own error. So the same
   rule can apply to every parser that is not the root, with no test for
   whether it is a leaf. Every group in the tree requires a subcommand
   (`required=True` at each `add_subparsers` call listed in the sweep), so a
   group never finishes parsing on its own.
4. **The root is unchanged.** It still records the command line for the
   suggestion code (`tcw/cli_suggest.py:116-117`) and still reports, through
   `parse_args`, any leftovers that are its own.
5. **A parser outside the tree is unchanged.** A `SuggestingParser` that
   `attach_index` never walked has no `_tcw_root`, and keeps argparse's usual
   behavior. Every parser `build_parser` makes is walked, so in practice this
   only keeps a parser made on its own in a test working as argparse does.

## Abstraction litmus test

No new operation, and no operation changes. This item changes only how the
command line is read before any command runs, which touches no backend and no
store. It behaves the same for a project kept in files and one kept in Jira,
because the error is raised before either is opened.

## Use cases

The command line is read before TCW looks for a project, a store or a
backend, so no architecture (UC-1 to UC-8) behaves differently from another.
The checklist in `docs/use-cases.md`:

1. Where does it look for things? Nowhere: the error comes before any project
   is located.
2. Whose things does it touch? None; nothing is read or written.
3. Does it read across projects? No.
4. Which backends? Both alike (S-3), since no backend is opened.
5. Who is it for? A person typing a command, or an agent or script running
   one. **S-2** asks that "a person running `tcw` by hand reads the same
   messages an agent does" and that messages say what to do next: the
   command's own usage, which lists what it accepts, does that better than
   the root's list of command groups.
6. Which harness? The fix is in the CLI, so Claude Code, Codex and Pi see the
   same message (S-2).
7. What if it stops halfway? It stops before anything is done.
8. What does it cost a single project (UC-1)? Nothing.
9. What does an older or newer TCW see? No file or key changes (S-9). The
   text on standard error changes; **S-6** names exit codes, not message text,
   as the interface for scripts, and the exit code stays 2.
10. Does it test the setup it claims? The tests run the parser with no
    project at all, which is the setup the error happens in.

## Acceptance criteria

1. `tcw project info core` exits 2, prints nothing on standard output, and
   prints exactly these two lines on standard error:
   `usage: tcw project info [-h] [--json]` and
   `tcw project info: error: unrecognized arguments: core`.
2. For every command in the tree (every leaf command `build_parser()` makes,
   the set `tests/test_cli_contract.py`'s `leaf_commands` walks), giving the
   command its valid arguments plus one option it does not have, such as
   `--tcw-not-an-option`, exits 2 with nothing on standard output; the first
   line of standard error starts with `usage: tcw <command> ` and the last
   line is `tcw <command>: error: unrecognized arguments: --tcw-not-an-option`.
3. Several leftovers are reported together, in the order typed:
   `tcw work list extra1 extra2` ends with
   `tcw work list: error: unrecognized arguments: extra1 extra2`.
4. An unknown option before the first command word is still the root's:
   `tcw --tcw-not-an-option work list` prints the usage that starts
   `usage: tcw [-h] [--version]` and ends with
   `tcw: error: unrecognized arguments: --tcw-not-an-option`, exit 2.
5. Commands given only arguments they take behave as before: the existing
   suite passes, including `tests/test_cli_help_standard.py`'s check that
   every command's examples parse.
6. Criteria 1 to 4 hold on Python 3.11 and 3.14, the two versions CI runs.

## Risks

- **A later Python changes how the subcommand action calls the command
  parser.** If argparse stopped calling `parse_known_args` on it, the
  leftovers would fall back to the root, and the bug would return without any
  other failure. Criterion 2's test runs in CI on both supported versions and
  would go red, so the return could not go unnoticed.
- **A message text someone matches on changes.** A script that matched
  `tcw: error: unrecognized arguments` would no longer match. No test, guide,
  skill or the README quotes that line (searched for `unrecognized` and
  `tcw: error`; the only hits are three tests in
  `tests/test_taxonomy_labels.py` that assert the word is absent). The exit
  code, which is the documented interface, does not change.

## Notes

The fix was tried in a throwaway copy of the tree outside the repository,
before this spec was written, to confirm the design holds:
`python -m tcw.cli project info core` printed exactly criterion 1's two
lines and exited 2; `tcw work list --version` and `tcw taxonomy add A --zz`
were reported by `tcw work list` and `tcw taxonomy add`. A trial of
criterion 2's test passed for all 48 leaf commands. The same trial with an
extra *word* instead of an unknown option failed for 9 commands
(`capabilities add`, `project new`, `project path`, `project provision`,
`work path`, `work procedure`, `work stage prompt`, `work tags add`,
`work tags rm`), because each has a positional argument that takes one more
word; that is the non-goal above, and is why criterion 2 uses an option.
`tests/test_cli_help_standard.py`, `tests/test_command_suggestions.py`,
`tests/test_taxonomy_labels.py`, `tests/test_documented_cli_surface.py`,
`tests/test_cli_contract.py` and the other CLI contract tests passed
unchanged with the fix in place.
