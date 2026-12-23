## Added

- The mod keeps a list of an agent's open questions. Tools `ask_questions` and `close_questions` (`mcp__tcw__…`), answered at `tool.call`, ahead of the permission check; rows at `AbovePrompt`; `/tcw-questions` in the mod's pane. Plugin setting: `questions`.
- A section in the main agent's system prompt (`prompt.compose`), a hidden note with the person's messages (`prompt.submit`), and one message after a compaction (`session.compact`). The tools and the section are held to 4,500 characters by `guidance.test.ts`.
- The list is a `$.state` value that lasts with the transcript, from Claude Code 2.1.333 on. The highest number in each group is also in `$.store`, by session ID.
- `evals/prose_questions.py`: prints a session's messages, list calls and dialogs for a reviewer to count.
