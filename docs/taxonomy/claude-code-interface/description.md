What the TCW plugin adds inside Claude Code. It draws a pane beside or in place of the
conversation, rows above the prompt, a label in the footer, and additions to replies. They
show work items, terms and capabilities, one by one and in lists, all read through `tcw`; the
questions that wait for the person, who can answer them there; a [choice](tcw://tcw.taxonomy/choice) about several
items, which the person answers from a list; and how work goes on: the item the session works on, its
subagents, and the person's other sessions.
For that each session keeps a short entry that all sessions of one Claude Code folder share.
For the questions it also gives Claude two tools, a section in its instructions, and a note
with the person's messages, and keeps the questions of each session in a file in the person's
Claude Code folder. While the person types an argument of a TCW command, it suggests stages and
items. It puts text in the prompt only when the person asks for it with a key. It never changes
a record and never sends a prompt. Claude Code only, unlike the
[local web app](tcw://tcw.taxonomy/local-web-app).
