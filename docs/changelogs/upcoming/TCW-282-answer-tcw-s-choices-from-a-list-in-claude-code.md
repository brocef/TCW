## Added

- `/tcw-choices` (`hooks/mod/choosing.tsx`) asks for an answer for each item of the last choice that Claude asked with `tcw work choice` about two or more items. Typing 1 on its last page puts the answers in the prompt through `putInPrompt`. The command is registered without `immediate`, so Claude Code runs it after the turn. A list, field or button gets a new key at each visit, since Claude Code remembers the last row and text by the key. Input from a view that is no longer the one drawn changes nothing. Rows that do not fit are reached with "More", since Claude Code does not bring a row below the pane's edge into view.
- `hooks/mod/noticing.ts`: after a successful `tcw work choice` of the main conversation, the mod runs it again with `--json`, in the folder of before the call, and keeps the choice under the key `choosing` with the conversation. `choiceCommand` in `commands.ts` reads its arguments, and whether the shell could change them. At most 200 items and 25,000 characters are kept, since Claude Code refuses a value of more than 100,000 without an error. The mod's one listener for `turn.complete` writes the line in the chat, which the model does not get.
- The plugin's setting `choices`, "List for choices", on by default.

## Changed

- `hooks/mod/holding.ts`: a listener for `tool.check` holds each "ask" back while the pane has the keyboard, until no key was pressed there for 1.5 seconds and for at most 8. It returns Claude Code's own decision unchanged. In auto mode it holds only a decision that names a rule, a hook or a plugin, and AskUserQuestion and ExitPlanMode. Where the mode cannot be read (2.1.299, 2.1.325), the questions of one turn are held for at most 8 seconds in all.
