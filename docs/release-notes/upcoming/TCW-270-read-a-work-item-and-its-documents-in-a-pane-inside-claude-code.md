## New

- In Claude Code you can now read a work item without leaving the conversation. `/tcw-work-item <item>` opens its request, comments and documents, and `/tcw-work-item` alone lists the items the conversation has mentioned. In Claude's replies, an item's title now follows its ID. This needs Claude Code 2.1.299 or newer, and two plugin settings turn it off, whole or in part. See "Reading work items inside Claude Code" in the guide to AI harnesses.
- `tcw work path <item> --list` prints every file a work item has.

## Improvements

- `tcw work path` no longer needs Jira: it prints an item's paths when Jira cannot be reached.
- For scripts, `tcw work show --json` also gives the item's documents with their review verdicts, its ticket key, and the name of each comment's author.
