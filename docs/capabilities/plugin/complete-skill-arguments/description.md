As a user working in Claude Code 2.1.299 or newer with the TCW plugin installed, I start a TCW skill on a work item without knowing its key. While I type an argument, Claude Code shows what fits above the prompt box, and I take one with Tab, or with the arrow keys and Enter. For an item I type the start of its key, of the key's number, of its folder's name, or of any word of its title. An item that I name in full comes first, and then the most urgent ones.

- `/tcw:stage-prompt` and `/tcw:stage-subagent` are offered a stage and then an item. After `postmortem` only completed items are offered, after `inbox` none, and after any other stage only unfinished ones.
- `/tcw:commands-drive-work-to-completion` and `/tcw:commands-plan-work` are offered an unfinished item, and `/tcw:extras-autonomous-work` one after another.
- `/tcw-work-item` is offered any item, the finished ones last unless I typed one's key, number or folder name in full, and `/tcw-browse` its three lists.

What is written is the ticket key, or the item's path in a project that keeps its items in files. Nothing is sent until I press Enter myself, and without my choosing a row my text stays as I typed it. Nothing can be offered before the first letter of an argument. Right after a session starts, or after `/clear`, items are offered once their list was read. An item made elsewhere is offered after the list is read again.

[Turning the interface off](tcw://tcw.capabilities/plugin/turn-the-interface-off) says how to do without it.
