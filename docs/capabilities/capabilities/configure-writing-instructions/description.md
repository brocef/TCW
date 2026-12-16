As a user, I replace or extend TCW's instructions for wording a capability record in `.tcw/tcw-config.yaml` under `capabilities.procedures.create`, so the agents writing my project's records follow my team's rules. The list takes the same bindings as `work.procedures.<id>` (`blob:`, `file:`, `generate:`, `skill:` and `inherit: true`, which keeps TCW's text where it stands), layered the same way: TCW's default, the team file, my personal files and override variables.

```yaml
capabilities:
    procedures:
        create:
            - inherit: true
            - file: .tcw/prompts/procedures/capabilities-create.md
```

A `when:` condition is refused, since no work item is involved. The list is my project's own: a child project does not receive it through a parent link. A `generate:` script sees `TCW_HOOK_AXIS=capabilities`. `tcw validate` reports a malformed list, and `tcw project config` shows it, naming the packaged file of TCW's built-in entry.
