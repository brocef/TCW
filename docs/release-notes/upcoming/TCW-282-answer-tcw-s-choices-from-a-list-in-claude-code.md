## New

- In Claude Code, you can now answer for many work items from a list. When Claude asks you a TCW choice about two or more items, such as what to do with each item that a backlog audit reports on, a line in the chat says so. Type `/tcw-choices`, pick an answer for each item with the arrow keys and Enter, and type 1 at the end to put all your answers in the prompt. You read them there and send them with Enter; nothing is sent for you. You can read what each option does before you pick it, go back, leave an item without an answer, and close the list and go on later. While Claude works, the command waits until it has finished. A new setting, "List for choices", turns this off. See "Answering a choice about several items" in the guide to AI harnesses.

## Improvements

- While you press keys in one of TCW's views in Claude Code, a permission question now waits until you pause, for at most 8 seconds. Before, it took the keyboard at once, and an Enter meant for the view could answer it with "Yes". This makes that rare and cannot rule it out: see "Permission questions while you use a view" in the same guide for what remains.
