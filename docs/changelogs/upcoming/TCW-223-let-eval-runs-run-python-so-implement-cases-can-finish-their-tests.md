## Internal

- The eval harness (`evals/run_evals.py`) now starts each agent with Claude
  Code's Bash sandbox turned on in the per-run `settings.json`
  (`sandbox.enabled`, `autoAllowBashIfSandboxed`,
  `allowUnsandboxedCommands: false`, `failIfUnavailable`) and with
  `--setting-sources project,local`, so
  the runner's own `~/.claude/settings.json` no longer loads. Agents can now
  run the fixture's tests in headless implement cases, which every `python3`
  call was refused in before; Bash writes stay inside the fixture; and what an
  eval agent may do no longer depends on the runner's personal allow rules,
  extra directories or hooks. No permission allow rules are added.
- `check_isolation` reports a session whose `init` event shows
  `sandbox_enabled` not `true`, or a non-empty `additional_directories`. The
  dry run prints the sandbox settings.
