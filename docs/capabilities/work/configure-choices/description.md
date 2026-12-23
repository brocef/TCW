As a user, I change the options an agent offers me when TCW has it ask [a choice](tcw://tcw.capabilities/work/ask-a-choice), in `.tcw/tcw-config.yaml` under `work.choices`, keyed by `pick-items`, `run-stages` or `settle-audit`.

```yaml
work:
    choices:
        pick-items:
            - inherit: true
            - id: plan-only
              label: Only plan it
              description: Write its spec and plan, and stop there.
              instruction: Work this item to the end of its plan stage, then stop.
```

Each option has an `id`, a `label`, a `description` and an `instruction`, all of them text. My list replaces TCW's options, and `inherit: true` keeps them at that place. An option with the ID of one of TCW's replaces that one where it stood, so I change one without copying the others. An empty list turns the choice off, and the agent then asks in its own words.

**An option never runs anything.** `command`, `file`, `generate`, `skill`, `blob` and `when` are refused in one, with a message saying that an option is text. An instruction may name a command in words, for the agent to read.

A mistake is an error in `tcw validate`, and stops every command that reads the configuration, naming the key: a choice TCW does not have, a field that is missing, blank or too long, a label or description of more than one line, or an ID used twice. The options belong to the team: a personal file or an environment variable that sets them is refused, and a child project does not get them from its parent. `tcw project config` prints them, with one entry standing for TCW's own.

I can change the options of TCW's choices, not their questions, and I cannot add a choice of my own.
