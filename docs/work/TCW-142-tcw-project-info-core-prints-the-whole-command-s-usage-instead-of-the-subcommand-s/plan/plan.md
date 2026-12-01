# Plan — An argument a command does not take is reported with that command's usage

The spec is `../spec/spec.md`. "D" numbers are its Design points and "AC"
numbers its acceptance criteria. Each step leaves bare `pytest` green, as CI
runs it (`.github/workflows/test.yml`), except where step 1 says otherwise.

The change is one method in `tcw/cli_suggest.py`. The steps are: the tests
first, the fix, then the documentation.

_Written in an autonomous run with no person present; the decisions taken in
the user's place are in the spec, each marked **Decision**. The plan adds one:
where the tests live (step 1)._

## Step 1 — The tests, written first

Changes `tests/test_cli_contract.py`, adding one section at the end headed
`# -- TCW-142: an argument a command does not take ---`. That file already
holds `ROWS` (valid arguments for every leaf command), `leaf_commands` (the
walk of the parser tree) and `run` (a subprocess run of `python -m tcw.cli`),
and `test_every_leaf_command_has_a_row` already guarantees every leaf has a
row.

**Decision:** the tests go in this file rather than a new one, so that they
reuse `ROWS` and `leaf_commands` without importing one test module from
another, and so that a command added later, which must get a row there, is
covered by these tests with no extra step.

The four tests:

1. `test_an_extra_argument_is_reported_with_the_commands_own_usage(tmp_path)`
   (AC 1). `run(tmp_path, "project", "info", "core")`; assert `code == 2`,
   `out == ""`, and `err.splitlines() == ["usage: tcw project info [-h] [--json]",
   "tcw project info: error: unrecognized arguments: core"]`. A subprocess, so
   that it checks the two streams and the exit code a shell sees.
2. `test_every_command_reports_an_unknown_option_with_its_own_usage(name, capsys)`,
   parametrized over `sorted(leaf_commands(build_parser()))` (AC 2). In
   process, for speed: `build_parser().parse_args(ROWS[name][0] +
   ["--tcw-not-an-option"])` inside `pytest.raises(SystemExit)`; assert the
   exit code is 2, captured stdout is empty, the first stderr line starts
   with `f"usage: tcw {name} "`, and the last is
   `f"tcw {name}: error: unrecognized arguments: --tcw-not-an-option"`.
   `ROWS[name]` exists for every leaf because of
   `test_every_leaf_command_has_a_row`. An option is used, not a word,
   because nine commands have a positional argument that would take a word
   (spec, Notes).
3. `test_several_extra_arguments_are_reported_together(capsys)` (AC 3).
   `build_parser().parse_args(["work", "list", "extra1", "extra2"])`; exit 2,
   and the last stderr line is
   `tcw work list: error: unrecognized arguments: extra1 extra2`.
4. `test_an_unknown_option_before_the_command_is_still_the_roots(capsys)`
   (AC 4). `build_parser().parse_args(["--tcw-not-an-option", "work",
   "list"])`; exit 2, the first stderr line starts `usage: tcw [-h] [--version]`,
   and the last is `tcw: error: unrecognized arguments: --tcw-not-an-option`.

**Done when:** tests 1, 2 and 3 fail on the unchanged code, each because the
error line starts `tcw:` and the usage is the root's (read the failure
message; a failure for any other reason means the test is wrong). Test 2 fails
for all 48 leaf commands. Test 4 passes already: it guards against the fix
reaching the root. This is the one step after which the suite is red; step 2
follows it directly.

## Step 2 — Each command parser reports its own leftovers

Changes `tcw/cli_suggest.py`, `SuggestingParser.parse_known_args`
(lines 113-118 at `83b64925`), to D 1-5:

```python
def parse_known_args(self, args=None, namespace=None):
    root = getattr(self, "_tcw_root", None)
    if root is self:
        # The root keeps what it was asked to parse: a nested parser reports
        # its own error and needs the word after the one it rejected.
        self._tcw_argv = list(args) if args is not None else None
        return super().parse_known_args(args, namespace)
    namespace, extras = super().parse_known_args(args, namespace)
    if extras and root is not None:
        # argparse hands a command's leftovers up to the root, whose error
        # would print the root's usage and `tcw:`; the command that received
        # them reports them, in argparse's own words (TCW-142).
        self.error("unrecognized arguments: " + " ".join(extras))
    return namespace, extras
```

Also add one sentence to the class docstring
(`tcw/cli_suggest.py:99-103`): every parser below the root also reports its
own leftover arguments, with its own usage.

Nothing else changes: `tcw/cli.py:483` keeps `parse_args`, which now finds
leftovers only when they were the root's own.

**Done when:** the four step 1 tests pass; `tcw project info core` run from
this checkout prints the two lines of AC 1 and exits 2; and the whole bare
`pytest` suite passes. A trial of this exact change in a copy of the tree
passed `tests/test_cli_contract.py`, `tests/test_cli_help_standard.py`,
`tests/test_command_suggestions.py`, `tests/test_taxonomy_labels.py`,
`tests/test_documented_cli_surface.py` and the other CLI contract tests
unchanged, so **no existing test is expected to change**. If one fails, read
why before changing it: a test that passes an argument a command does not
take was relying on the bug only if it expected the root's usage.

## Step 3 — Documentation Sync

Every entry from `tcw work docs`, with whether it fires:

- `docs/changelogs/upcoming/TCW-142-tcw-project-info-core-prints-the-whole-command-s-usage-instead-of-the-subcommand-s.md`
  — **[Any-Code-Change] fires.** Create it with one `## Fixed` entry: an
  argument or option a command does not take, given after the command's
  name, is reported by that command's parser, with its usage and the
  `tcw <command>: error: unrecognized arguments: …` line, instead of the root
  parser's usage and `tcw:`; fixed in `SuggestingParser.parse_known_args`
  (`tcw/cli_suggest.py`) for every command at once; exit code still 2.
- `docs/release-notes/upcoming/TCW-142-tcw-project-info-core-prints-the-whole-command-s-usage-instead-of-the-subcommand-s.md`
  — **[Public-API] fires**: what a user sees on a mistake changes. Create it
  under `## Fixes`, in plain words: typing something a command does not take,
  such as `tcw project info core`, now shows that command's own usage, which
  lists what it does accept, rather than the list of all `tcw` command groups.
- `docs/guide/cli.md` — **[Guide-Topic-Change] fires**: lines 363-365
  describe a usage error as printing "the command's usage summary first, then
  the line `<command>: error: <message>`", with "a missing argument" as the
  example. Add the case this item fixes to that example, so the sentence
  reads "A usage error found while reading the command line, such as a
  missing argument or an argument the command does not take, prints …". The
  rest of the paragraph stays.
- `README.md` — [Public-API] does not fire: it does not describe error
  output (searched for `usage` and `error:`).
- `docs/guide/jira.md` — [Jira-Change] does not fire: nothing about tickets
  changes.
- `skills/<component>/SKILL.md` — [Skill-Driven-Component] does not fire: no
  command, option or field changes, and no skill quotes the error text
  (searched for `unrecognized`, `usage block`, `: error:`).
- `skills/configure/references/<document>.md` — [Configuration-Key-Change]
  does not fire: no configuration key changes.
- `docs/use-cases.md` — [Project-Setup-Change] does not fire: no setup
  behaves differently (spec, Use cases).

Where the TCW plugin is installed, run the `documentation-sync` skill to
confirm this list against the finished change.

**Done when:** the two upcoming files exist, named by the item's folder
name; `docs/guide/cli.md` carries the new example; and
`tests/test_cli_guide.py` and `tests/test_documented_cli_surface.py` still
pass.

## Capabilities and QA plan

No `capabilities.yaml`: the spec declares no capability change (spec,
Capability changes). The QA plan comment is posted by the session that moves
the item; its text was handed to that session with this plan.

## Verification

What the tests cannot check:

- **Python 3.11 (AC 6).** No 3.11 interpreter is installed on this machine
  (3.12.13 and 3.14.6 are). The fix depends on argparse calling the command
  parser's `parse_known_args`, which it does in 3.12.13 and 3.14.6 (read from
  their source). CI's 3.11 job is the check: confirm it is green on the
  pushed commit before the item is completed.
- **By hand, from this checkout**, read the output of each of these and
  confirm it matches the spec's Reproduction "should" text:
  `tcw project info core`, `tcw work list extra1 extra2`,
  `tcw taxonomy list zzz`, `tcw work show x --zz` (the error names
  `tcw work show`), and `tcw --zz work list` (unchanged: the root's usage).
  For each, `echo $?` prints 2, and `2>/dev/null | wc -c` prints 0.

## Trace

| AC | Covered by |
| -- | ---------- |
| 1 | step 1 test 1; step 2; Verification |
| 2 | step 1 test 2; step 2 |
| 3 | step 1 test 3; step 2 |
| 4 | step 1 test 4 |
| 5 | step 2, the whole suite |
| 6 | Verification, CI's 3.11 and 3.14 jobs |
