## Added

- A Claude Code mod in `hooks/mod/`, named by `hooks/claude-code.json`, which only `.claude-plugin/plugin.json` points to; Codex rejects a hook file that names a mod. It adds `/tcw-work-item`, a pane, a picker, and titles and links in replies. Plugin settings: `interface` and `titles_in_replies`.
- `tcw work show --json`: `documents`, and `author-name` on each comment.
- `tcw work path <item> --list`, with `--json` for the same `documents`.
- `key` in an item's record: the ticket key in Jira mode, `null` on the filesystem. Reaches `show --json`, `list --json`, `generate` scripts and the web app's API. Backends give it through `key_of`.
- `scripts/test_mod.py` and the CI job `mod`: `claude plugin validate` and `claude plugin test` on a copy of the plugin.

- `hooks/mod/starting.ts` puts the keyboard where a view starts, for every view that a command opens. Claude Code keeps the keyboard's place in a pane by its number, and `autoFocus` does not change that when another view was there before. If the prompt has the keyboard, or the list to pick from comes later, this happens at a later drawing, unless the person moved the keyboard since. The "read again" button has another key when it stands after "back", so that Claude Code waits for the drawing in which it comes first.
- With `interface` turned off in a running session, the mod closes its pane, and starts no program for that.
- The line of keys (`keysLine` in `tools.tsx`) ends with what Escape does. Where it is too long it says less of scrolling, and in the few rows above the prompt nothing of it.

## Changed

- `tcw work path` reads the work folder alone. It no longer reports a deleted ticket or an unreadable state file when the item's folder exists.

## Internal

- The list of an item's files moved from `tcw/serve/files.py` to `tcw/work/files.py`; the web app adds only `revision`.
