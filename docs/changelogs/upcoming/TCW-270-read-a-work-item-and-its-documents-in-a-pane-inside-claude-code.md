## Added

- A Claude Code mod in `hooks/mod/`, named by `hooks/claude-code.json`, which only `.claude-plugin/plugin.json` points to; Codex rejects a hook file that names a mod. It adds `/tcw-work-item`, a pane, a picker, and titles and links in replies. Plugin settings: `interface` and `titles_in_replies`.
- `tcw work show --json`: `documents`, and `author-name` on each comment.
- `tcw work path <item> --list`, with `--json` for the same `documents`.
- `key` in an item's record: the ticket key in Jira mode, `null` on the filesystem. Reaches `show --json`, `list --json`, `generate` scripts and the web app's API. Backends give it through `key_of`.
- `scripts/test_mod.py` and the CI job `mod`: `claude plugin validate` and `claude plugin test` on a copy of the plugin.

## Changed

- `tcw work path` reads the work folder alone. It no longer reports a deleted ticket or an unreadable state file when the item's folder exists.

## Internal

- The list of an item's files moved from `tcw/serve/files.py` to `tcw/work/files.py`; the web app adds only `revision`.
