## Internal

- An eval run allows the plugin's own skills, one `Skill(tcw:<name>)` rule for each folder in `skills/` (TCW-240). Since TCW-223 a run loads no settings of the person running it, so a headless session refused every Skill call. No other allow rule is added, and the sandbox is unchanged.
