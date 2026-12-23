## Added

- The mod keeps a list of an agent's open questions. Tools `ask_questions` and `close_questions` (`mcp__tcw__…`), answered at `tool.call`, ahead of the permission check; rows at `AbovePrompt`; `/tcw-questions` in the mod's pane. Plugin setting: `questions`.
- A section in the main agent's system prompt (`prompt.compose`), a hidden note with the person's messages (`prompt.submit`), and one message after a compaction (`session.compact`). The tools and the section are held to 4,500 characters by `guidance.test.ts`.
- The list is a `$.state` value that lasts with the transcript, from Claude Code 2.1.333 on. The highest number in each group is also in `$.store`, by session ID.
- With the list turned off in a running session, `tool.call` still answers both tools, with an error that says to ask in the reply. They are removed at `session.end` with the reason `clear`. Claude Code keeps registered tools when it loads the mod again, so an unanswered call would have stopped at a permission question.
- The mod asks for a redraw when it starts, since Claude Code draws before `session.start` and, outside fullscreen display mode, not again until the next message.
- `evals/prose_questions.py`: prints a session's messages, list calls, plans, refused calls and dialogs for a reviewer to count, and marks what the person went back over.
