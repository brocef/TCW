As a user working in Claude Code 2.1.299 or newer with the TCW plugin installed, I find any work item, term or capability of my project and read it, without leaving the conversation or knowing its identifier. `/tcw-browse` opens the list of work items; `/tcw-browse taxonomy` and `/tcw-browse capabilities` open the other two. It works while Claude is answering.

- **Work items** stand under their stages, in the order of the lifecycle, the highest priority first, each with its priority, its tags and the blockers that are not finished. Finished items are only counted, until I search.
- **Terms** stand under "Vocabulary" and "Features", a nested term under its parent, each with the names of the terms it links to.
- **Capabilities** stand under the area of the product they belong to, each with its status.

Terms and capabilities that my project inherits are in the lists, with the project that owns them. When a parent project is not on this machine, I see my project's own beside `tcw`'s message.

The keyboard starts in a field. The words I type leave only the entries that hold all of them, in what the list shows of them, their heading or their identifier; in the work list this finds finished items too. It does not search requests, descriptions or documents; `tcw taxonomy search` and `tcw capabilities search` search the descriptions of terms and capabilities. At most 100 entries are drawn, and the list says how many more there are. I open an entry with Enter. A work item opens as in [Read an item inside Claude Code](tcw://tcw.capabilities/plugin/read-an-item-inside-claude-code). A term shows its parent, the terms it links to, those that link to it, and its description; a capability shows its status, its fields and its text. The terms named there open too. `b` returns to the list with my search, on the entry I opened.

The list says when it was read. Opening it and pressing `r` read it again; nothing is read on a timer. When it changes while I am on an entry, I stay on that entry, or return to the field if it is gone. When `tcw` fails, its message stands above the last list. The lists only read: they change no record.

[Turning the interface off](tcw://tcw.capabilities/plugin/turn-the-interface-off) says how to do without them.
