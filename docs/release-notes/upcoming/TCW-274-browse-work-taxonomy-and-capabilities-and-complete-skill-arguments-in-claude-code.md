## New

- In Claude Code, `/tcw-browse` lists your project's work items by stage, `/tcw-browse taxonomy` its terms, and `/tcw-browse capabilities` what a user can do with it. Type a word to narrow the list, open an entry to read it, and press `b` to come back to where you were. This needs Claude Code 2.1.299 or newer. See "Finding items, terms and capabilities inside Claude Code" in the guide to AI harnesses.
- In Claude Code, TCW suggests stages and work items while you type an argument of `/tcw:stage-prompt`, `/tcw:stage-subagent`, `/tcw:commands-plan-work`, `/tcw:commands-drive-work-to-completion`, `/tcw:extras-autonomous-work` or `/tcw-work-item`. A part of an item's key or the start of a word of its title is enough, and the most urgent items come first. Nothing is sent for you.

## Improvements

- `tcw taxonomy list --json` and `tcw taxonomy search --json` now say which terms each term links to.
