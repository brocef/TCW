## Added

- `capabilities.procedures.create` and `taxonomy.procedures.create`: a
  project's own instructions for wording one capability record or one taxonomy
  term, as chain lists taking the same bindings as `work.procedures.<id>`
  (`blob`, `file`, `generate`, `skill`, `inherit: true`), layered the same way
  and allowed in personal configuration. A `when` condition is refused, since
  no work item is involved. The lists are each project's own and never cross a
  parent link. TCW's own text is in `tcw/capabilities/procedures/create.md` and
  `tcw/taxonomy/procedures/create.md`, which `tcw project config` names
  beside each list's built-in entry.
- `tcw capabilities procedure <id>` and `tcw taxonomy procedure <id>`
  (`--no-exec` to show `generate:` bindings without running them) print the
  composed text for the project the command runs in, or for the one `-C`
  names. Outside a project they print TCW's own text.
- `TCW_HOOK_AXIS` (and `axis` in a `generate:` script's payload) says which
  axis a script is serving: `work` for every stage and work procedure,
  `capabilities` or `taxonomy` for the new lists.
- Skills `capabilities-create` and `taxonomy-create`, which read those
  procedures (with a command fallback for harnesses that do not run injected
  commands) and keep fixed the rules that protect the ledger and the registry.
- Eval cases B14 and B15, and a house rule in the customized fixture for each
  new list.

## Changed

- `skills/capabilities/SKILL.md` and `skills/taxonomy/SKILL.md` no longer say
  how to word a record; that moved to the new procedure text or to the new
  skills' fixed rules, and each axis skill requires its new skill.
  "Contradiction-detection" becomes "Checks on references"; the taxonomy
  skill's "Judgment" becomes "Writing terms with the commands".
- The implement stage prompt, the unattended-work procedure, the `work` skill
  and the setup references for seeding a taxonomy or ledger point at the
  procedure commands and the new skills.
- The display helpers shared by `tcw work stage prompt` and `tcw work
  procedure` moved to `tcw/prompt_output.py`.
