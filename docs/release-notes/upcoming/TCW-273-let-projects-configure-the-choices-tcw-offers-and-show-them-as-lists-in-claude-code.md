## New

- Your project can now change the answers an agent offers you when TCW has it ask a question. There are three such questions: which work items to work on, who does an item's remaining stages, and what to do with each item a backlog audit found something about. You set the options under `work.choices` in `.tcw/tcw-config.yaml`. An option is only text and never runs anything, and the agent shows you what an option of your project's own tells it to do before you pick it. See "Choices" in the configuration guide.
- `tcw work choice` prints one of these questions with its options, for any agent or for you at a terminal.

## Improvements

- After a backlog audit, you answer for each item, with one of the options or in your own words. One reply can still settle a whole kind of change, such as "yes to the tag edits". A "yes" to everything at once is still not accepted.

## Before you upgrade

- A project that sets `work.choices` can be used only with a TCW that has this feature. TCW 4.4.2 and older stop on every command there and say that the key is unknown. Everyone who works on that project has to upgrade first. A project that does not set it is not affected.
