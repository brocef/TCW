## Fixes

- `tcw migrate` now converts an old TCW 3.x link written with capital letters in its `tcw://` part, such as a link to `TCW://C/cli/x`. `tcw validate` already told you to run `tcw migrate` for such a link, but migrate left it as it was, so the advice did not work.
