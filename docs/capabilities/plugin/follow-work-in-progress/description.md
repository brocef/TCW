As a user working in Claude Code 2.1.299 or newer with the TCW plugin installed, I see at the right end of the footer which work item this session works on, its stage, and whether it is blocked, such as `TCW-272 spec, blocked`. When Claude's last try to move the item to its next stage did not work, `, not moved` stands there too. The footer is there in the terminal and the desktop app; VS Code has none.

The item is the one that Claude or I last named in a command that loads a stage's instructions or moves an item. What a subagent runs does not change it, and TCW does not guess it from the conversation. It is there again when I resume the conversation, from Claude Code 2.1.333 on, and `/clear` empties it.

`/tcw-progress` shows the rest, also while Claude is answering:

- the item with its title, stage, blockers, documents and the verdicts of its reviews, and why its last move did not happen, in the words of the command. I can open a document or a blocker there and come back;
- the subagents at work, each with the item and stage it loaded itself;
- my other sessions in this project, or in all projects, on this computer: what each works on, whether it is busy, idle or waits for me, how many questions are open in it, its folder, and when it last said so. Those that wait for me come first. One that crashed or was killed is shown for a day as "ended without closing".

While I look at it, the last two parts are read again every 10 seconds. For the state of my sessions TCW runs `claude agents --json`, Claude Code's own list. The item itself is read when I open the view, after a command that changes an item, and when I ask, so a change made elsewhere shows only then.

For this, each session keeps a short entry in my Claude Code folder, which my other sessions read. It has the project, folder, item, stage, whether that is blocked, the number of open questions and the time. It never holds a title, a question or a document, though an item's name can hold words of its title. The entry goes when the session closes. The view only shows: it moves no item and controls no other session.

[Turning the interface off](tcw://tcw.capabilities/plugin/turn-the-interface-off) says how to do without it. The questions themselves are in [the list of open questions](tcw://tcw.capabilities/plugin/keep-open-questions-in-view).
