## Fixed

- An argument or option a command does not take, given after the command's
  name, is reported by that command's parser: its usage, then
  `tcw <command>: error: unrecognized arguments: …`. It used to be reported
  by the root parser, with the root's usage and the prefix `tcw:`, because
  argparse's subcommand action hands a command's leftover arguments back up
  to the root. The fix is in `SuggestingParser.parse_known_args`
  (`tcw/cli_suggest.py`): every parser below the root (one that
  `attach_index` walked) raises its own error for leftovers, using
  argparse's own message text, so every command is covered at once,
  including commands added later. The exit code stays 2 and standard output
  stays empty. Arguments given before the first command word are still the
  root's to report, and a `SuggestingParser` that `attach_index` never
  walked keeps argparse's usual behaviour.
- A top-level option given after a command, such as `tcw work list -C dir`,
  was already refused; it is now reported against that command's usage
  rather than the root's.

## Internal

- `tests/test_cli_contract.py` checks, for every leaf command, that an
  unknown option is reported with that command's usage and name, and that
  an unknown option before the first command word is still the root's.
