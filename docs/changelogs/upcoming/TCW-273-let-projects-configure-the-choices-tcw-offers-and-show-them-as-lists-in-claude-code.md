## Added

- `work.choices.<choice>` in `.tcw/tcw-config.yaml`, for `pick-items`, `run-stages` and `settle-audit`: a list of options, each with `id`, `label`, `description` and `instruction`. It takes one `inherit: true`; an option with the ID of one of TCW's replaces it in place; `[]` turns the choice off. It is a shared key, refused in personal files and override variables, and no parent link passes it. `built_in_values` holds `[{builtin: true}]` for each choice, which `tcw project config` prints.
- `tcw work choice <choice> [<item>[=<note>] ...] [--json]`. Items are resolved as `tcw work path` resolves them, without the backend. JSON: `choice`, `question`, `project`, `items` (`given`, `full-id`, `note`) and `options` (the four fields and `own`).
- `tcw/work/choices.py`: the choices, their default options, and the text and JSON forms. `WorkConfig.choices` holds the options each choice offers.

## Changed

- `extras-autonomous-work`, `commands-drive-work-to-completion` and the `audit-backlog` procedure ask with `tcw work choice`. The `work` skill's rule on audits asks for an answer for each item in place of one approval for each kind of change; a discard needs an answer that says so, or "Do what the audit recommends" for an item whose note begins with "Discard:".
- The message that refuses `inherit` in other lists also names a choice's list.
