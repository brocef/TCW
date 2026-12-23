## Added

- The mod follows the item in hand: the one that the last `tcw work advance`, `discard` or `stage prompt` in a shell command of the main conversation named, or the `stage-prompt` or `stage-subagent` skill (`hooks/mod/commands.ts`, `calls.ts`, `hand.ts`). It is a `$.state` value that lasts with the transcript, from Claude Code 2.1.333 on. A label at `SessionMode` shows it (`label.tsx`). Plugin setting: `progress`.
- A move that did not happen is judged from exit code 3, the stage that `tcw` printed, the list of items before and after, and, where these do not settle it, one `tcw work show` of the item (`moves.ts`, `hand.ts`). The mod never runs a dry run.
- `/tcw-progress` in the mod's pane: the item with its blockers and documents, the subagents from `$.agent.list()` with what each loaded (`agents.ts`), and the person's other sessions (`others.ts`). One timer reads the last two every 10 seconds, only while the view is on screen (`watch.ts`).
- Each session keeps an entry `session:<session ID>` in `$.store` (`entries.ts`): `project`, `folder`, `item`, `stage`, `isBlocked`, `openQuestions`, `at`, and `goneAt`, which a view adds when it first finds the session gone. It is removed at `session.end`, and by a view 24 hours after `goneAt`. An entry with other fields is neither shown nor deleted.
- `docs/development/use-cases.md`: situation S-14, one person following several sessions at once.

## Changed

- `hooks/mod/sessions.ts` answers each session's `status`, `waitingFor` and `state`, or the reason why the list is not known. Two calls of the view never run at once.
- `tcw project config` runs once per session, for the project's ID and the Jira site together (`readProject` in `tcw.ts`).
- The mod finds an item by its id-path too, as `tcw` does.
- The line of keys in the mod's pane names Tab and Enter only where something can be opened.
- After `/clear`, a pane that stays open beside the chat says how to fill and close it.
