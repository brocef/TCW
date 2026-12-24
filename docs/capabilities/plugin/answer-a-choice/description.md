As a user working in Claude Code 2.1.299 or newer with the TCW plugin installed, I answer [a choice](tcw://tcw.capabilities/work/ask-a-choice) about many work items without typing each one's name. When Claude asked one about two or more items, a line in the chat says so at the end of its turn, and `/tcw-choices` opens the list. It never opens by itself, and I can answer in the chat instead.

It asks about one item at a time, with the item's note or title in sight. I pick an answer with the arrow keys and Enter, which goes on to the next item. I can go back, leave an item without an answer, and read what each option means before I pick it. An option of my project's own is marked, and shows what it has Claude do.

At the end I see how many items got each answer, and type 1 to put them all in the prompt. I read the message there, change what I like and send it with Enter. Nothing is sent for me, and text that I had in the prompt stays. My answer says what Claude does next, and is never a qa verdict.

I can close the list and go on later where I was. The choice and my answers are kept with the conversation, and from Claude Code 2.1.333 on they are there after resuming it too. When Claude asks the same choice again, my answers stay, except where the item's note has changed, or where the option I picked is gone or now says or does something else. A choice whose items cannot be read from Claude's command is not offered, and `/tcw-choices` tells me to answer it in the chat.

While Claude works, the list waits until it has finished, so that a key meant for the list does not allow a command. A subagent in the background can still ask for a permission while the list is open; its question then waits until I pause, for at most 8 seconds.
