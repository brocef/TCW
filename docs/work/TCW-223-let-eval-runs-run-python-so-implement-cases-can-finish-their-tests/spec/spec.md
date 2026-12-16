# Spec — Let eval runs run Python so implement cases can finish their tests

## Capability changes

None. The eval harness (`evals/`) is tooling for people working on TCW. It is
not part of what a TCW user can do, and the ledger records nothing about it.
`capabilities.yaml` declares empty lists.

## Reproduction

Checked against the tree at `885a1322` and the A8 run recorded in TCW-209
(Claude Code 2.1.348, 2026-12-16).

1. `python -m evals.run_evals --axis a --case A8` seeds a fixture project and
   starts `claude -p --settings <run>/settings.json --permission-mode
   acceptEdits ...` in it (`evals/run_evals.py:106-114`).
2. The per-run settings file holds only `enabledPlugins`
   (`evals/run_evals.py:219-220`); the A8 customized arm's file is exactly
   `{"enabledPlugins": {...all false...}}`.
3. In that arm the implement subagent tried to run the fixture's tests. Six
   Bash calls were refused, each recorded as a `system` event with subtype
   `permission_denied`:
   - `python3 -c "import sys; ...; import pytest; ..."` — "This command
     requires approval";
   - `python3 -m unittest discover -s <fixture>/tests -v` — same;
   - `python3 <fixture>/tests/test_billing.py -v` — same;
   - a compound command starting `which python3; python3 --version; python3
     -c ...` — "contains multiple operations. The following part requires
     approval";
   - two commands that set a shell variable and then used it (`I=...; tcw
     work show $I`) — "A variable in this command can't be checked before it
     runs".
4. The implement stage tells the agent to watch a new test fail before
   writing the fix, so it stopped: no code, no implement round, and the
   `nonce_in_artifact` assertion failed (2 of 3).

What should happen: the agent runs the fixture's tests, and the case measures
whether the stage's instructions reached it.

## Problem

**Nothing in the harness grants Bash.** `command()` passes `--permission-mode
acceptEdits` (`evals/run_evals.py:108`), which approves file edits inside the
working folder and nothing else. In `-p` (print) mode nobody can answer a
prompt, so any Bash call that is not already allowed is refused.

**What was allowed came from the runner's own settings, not the harness.**
The same A8 stream shows `tcw work show ...`, `grep`, `head`, `sed` and `git
-C ... status` running without a prompt. Nothing in the harness allows them:
they ran because the person running the harness has allow rules such as
`Bash(tcw *)`, `Bash(grep *)` and `Bash(cat *)` in their own Claude Code
settings (`~/.claude/settings.json`), and `claude` loads that file in every
session, the harness's included. So today:

- what an eval agent may run depends on who runs the harness; on a machine
  without those rules even `tcw` itself would be refused;
- the runner's settings also widen where the agent can act. The A8 `init`
  event reports `"additional_directories": ["/tmp", "/private/tmp"]`, which
  came from that same file. The run folders, and every other run, sit under
  those directories. The same file can also hold `Edit(...)` allow rules over
  the runner's own projects;
- the runner's own Claude Code hooks run inside eval sessions too (the A8
  stream shows two `SessionStart` hooks, one of them not TCW's).

`isolation_map()` (`evals/run_evals.py:69-82`) already reads the user's
settings file, but only to switch its plugins off; nothing else in it is
held back. `check_isolation()` (`evals/run_evals.py:180-210`) checks plugins
and the `tcw` the agent finds, and nothing about permissions or directories.

### The candidates, and what each would allow

Measured before choosing, as the item requires.

| Candidate | What it allows | Measured how |
| --- | --- | --- |
| Allow rules such as `Bash(python3 *)`, `Bash(python3 -m unittest *)` in the per-run settings (or the same through `--allowedTools`) | Any program the interpreter can run. A rule matches the start of the command, so `python3 -c "<anything>"` matches `Bash(python3 *)`, and `python3 -m unittest discover -s /anywhere` matches the narrower one and imports and runs whatever test files that folder holds. Neither confines writes to the fixture. It also leaves the compound and shell-variable refusals in step 3 standing, and keeps the dependence on the runner's own rules. | From the rule syntax (a rule is a command prefix, with `*` matching the rest) against the commands in step 3. |
| `--permission-mode bypassPermissions` | Every tool call, anywhere the runner's account can reach. | Its own `--help` text: "Bypass all permission checks". |
| Claude Code's Bash sandbox (`sandbox.enabled`, with `autoAllowBashIfSandboxed`) and the runner's settings still loaded | Bash runs without a prompt, confined by the operating system to writing in the working folder **plus every extra write root the loaded settings give**. Claude Code counts `additionalDirectories` and `Edit(...)` allow rules as such roots. Loaded from the runner's settings, that is `/tmp` and `/private/tmp` (every run folder) and, through an `Edit` rule, the runner's projects. | The A8 `init` event's `additional_directories`; the runner's settings file; Claude Code 2.1.348's own text: "sandbox filesystem grant[s] … sandbox.filesystem.allowRead and allowWrite, additionalDirectories, and Edit allow rules as write roots". |
| The sandbox as above, **with the runner's own settings not loaded** (`--setting-sources project,local`) | Bash runs without a prompt; writes go only to the fixture folder and the temporary folder the sandbox gives every command; network access goes only to hosts on the sandbox's allowed list, which is empty. A command that tries to leave the sandbox is refused rather than asked about (`allowUnsandboxedCommands: false`). If the sandbox cannot start, the session refuses to start rather than running unconfined (`failIfUnavailable: true`). The fixture holds no `.claude/` folder, so no project or local settings load either. | Claude Code 2.1.348's text for each key (`--help` for `--setting-sources`; for the sandbox keys, the descriptions in the program itself, quoted under Design). That the operating system enforces it cannot be measured without starting `claude`; the plan's verification step does that with a probe. |

The last row is the only one that lets the agent run its tests while keeping
it inside the fixture folder. It is the design.

## Goals

1. An agent in any eval case can run the fixture's tests, and the other
   commands a stage tells it to run, without a permission refusal for being
   unapproved.
2. Whatever it runs through Bash writes only inside its fixture folder (and
   the sandbox's temporary folder), and cannot reach the network.
3. What an eval agent may do no longer depends on the settings of the person
   running the harness.
4. A run in which the sandbox was off, or in which extra directories were
   granted, is reported in `isolation_problems`, the way a leaked plugin is.

## Non-goals

- **Reporting refused tool calls.** That is TCW-224 ("Flag an eval run whose
  tool calls the harness refused"), in the same files. Nothing here reads
  `permission_denied` events.
- Any other harness tidy-up (TCW-93), and running the whole harness for real
  (TCW-48).
- Confining **reads**. Sandboxed commands may still read files outside the
  fixture (the A8 agent read the plugin's skill files with `grep`); the item
  asks that the agent not *act* outside the fixture.
- Confining Claude Code's own hooks, including the TCW plugin's: hooks run
  outside the Bash sandbox. Dropping the runner's own settings removes their
  hooks from eval sessions; the plugin's hooks stay, as they are part of what
  is measured.
- Choosing the model or effort level of eval runs. See Risks: dropping the
  runner's settings changes which ones apply, and that is recorded, not
  pinned here.
- Windows. Claude Code's sandbox does not run on Windows outside WSL, so the
  harness will refuse to start a session there (Risks).

## Design

**D1. The per-run settings file turns the sandbox on.** `run_one` writes, beside
`enabledPlugins`:

```json
"sandbox": {
  "enabled": true,
  "autoAllowBashIfSandboxed": true,
  "allowUnsandboxedCommands": false,
  "failIfUnavailable": true
}
```

What each key does, in Claude Code 2.1.348's own words:

- `enabled`: "Run Bash commands inside the sandbox. Default: false."
- `autoAllowBashIfSandboxed`: with it on, sandboxed commands skip the
  permission flow ("Auto-allowed with sandbox (autoAllowBashIfSandboxed
  enabled)"); without it "sandboxed commands keep going through the permission
  flow".
- `allowUnsandboxedCommands: false`: a command may not be retried outside the
  sandbox; set in a `--settings` file it also makes project settings unable to
  loosen the sandbox ("When managed settings or a --settings file set
  allowUnsandboxedCommands: false … values from project settings … are
  ignored").
- `failIfUnavailable: true`: "Exit with an error at startup if sandbox.enabled
  is true but the sandbox cannot start (missing dependencies or unsupported
  platform). When false (default), a warning is shown and commands run
  unsandboxed."

No `permissions.allow` rules are added. Every allow rule considered (the
table above) lets the agent act outside the fixture.

The settings are built by one function, `run_settings()`, so the file the run
writes and the tests read come from the same place. The file stays in the run
folder, where a reader can see what the agent was allowed.

**D2. The runner's own Claude Code settings are not loaded.** `command()` adds
`--setting-sources project,local`, which loads the fixture's project and local
settings (it has none) and leaves out the user's file. The `--settings` file
still loads; the A8-style `init` event's `sandbox_enabled` shows that it did,
since only that file turns the sandbox on. `isolation_map()` is kept as it is:
it is now a second guard rather than the only one, and removing it is not this
item's business.

**D3. The isolation check reads the sandbox from the `init` event.** Two new
problems in `check_isolation()`, read from fields the A8 `init` event already
carries:

- `sandbox_enabled` is not `true`: "the sandbox was off (sandbox_enabled:
  <the value seen, or `not reported`>), so Bash was not confined to the
  fixture";
- `additional_directories` is not empty: "directories outside the fixture
  were granted: [...]".

(Wording as implemented; the first draft of this spec worded both slightly
differently.)

Both apply to every arm, since both arms run the same agent with the same
limits. Both are checked from the structured fields, as plugins are, never by
asking a model.

**D4. The dry run says so.** `--dry-run` prints one line naming the sandbox
settings and that the runner's own Claude Code settings are left out, and the
command lines it already prints show `--setting-sources project,local`.

**D5. Contributor documentation.** `CONTRIBUTING.md` ("Measuring the skill
layer") and the same section of `AGENTS.md` say that eval sessions run Bash in
Claude Code's sandbox and without the runner's own Claude Code settings, and
what that needs on each operating system.

## Abstraction litmus test

No new operation, and no change to an existing one. The change is confined to
the eval harness, which is not part of TCW's model, backends or CLI.

## Use cases

None of UC-1 to UC-8 or S-1 to S-12 changes: the eval harness is used only by
people working on TCW, and no TCW user runs it. S-2 (which agent harness) is
unaffected for users; the harness here starts Claude Code only, as before.
S-5 (personal configuration) concerns TCW's own personal configuration, which
the harness already turns off with `TCW_NO_PERSONAL_CONFIG`; this change does
the same for Claude Code's personal settings, inside the harness only.

## Acceptance criteria

1. The settings file `run_one` writes holds `sandbox` with exactly
   `enabled: true`, `autoAllowBashIfSandboxed: true`,
   `allowUnsandboxedCommands: false` and `failIfUnavailable: true`, beside the
   unchanged `enabledPlugins` map, and holds no `permissions` key.
2. Every command line `command()` builds, in every arm of every case in
   `evals/evals.json`, contains `--setting-sources` followed by exactly
   `project,local`.
3. `check_isolation()` reports a problem naming the sandbox when the `init`
   event's `sandbox_enabled` is `false` or absent, in both axis A arms and
   both axis B arms, and reports none for it when it is `true`.
4. `check_isolation()` reports a problem naming the directories when
   `additional_directories` is non-empty, and none when it is empty or
   absent. Absent counts as empty because the harness passes no directories
   and a missing field shows none were added. `sandbox_enabled` absent is a
   problem, by contrast, because there absence means nothing showed the
   sandbox was on.
5. A clean `init` event (this checkout as the only plugin, `sandbox_enabled:
   true`, `additional_directories: []`) still reports no problems, and every
   existing isolation test still passes unchanged.
6. `python -m evals.run_evals --axis a --dry-run` prints a line containing
   `sandbox` and `--setting-sources project,local` in each command line, and
   still spawns nothing.
7. `CONTRIBUTING.md` and `AGENTS.md` say, in their "Measuring the skill layer"
   sections, that eval sessions run Bash in Claude Code's sandbox without the
   runner's own Claude Code settings, and that a machine where the sandbox
   cannot start (Windows outside WSL; Linux without bubblewrap and socat)
   cannot run them.
8. **Paid, run by the sending session, not by tests:** an A8 run with this
   change has no `permission_denied` event for a command that runs the
   fixture's tests, `isolation_problems` empty in both arms, and the probe in
   the plan's Verification section shows a write outside the fixture refused.
   Whether the customized arm then scores 3 of 3 is reported, not required:
   that measures the skills, which is what the case is for.

## Risks

- **Not loading the runner's settings changes what an eval session runs
  with.** Their effort level, environment variables (for example a thinking
  budget), hooks and model preferences no longer apply. Runs before and after
  this change are therefore not strictly comparable. This is the same
  decision the harness already made for TCW's own personal configuration, and
  it makes runs reproducible on any machine; it is named here so a reader of
  later numbers knows. If a fixed model or effort is wanted, that is a
  separate change (TCW-93 holds harness tidy-ups).
- **The sandbox may refuse something the stage legitimately needs.** For
  example a tool that writes to a cache in the home folder. It would show as
  a failed command in the transcript rather than as a permission refusal. The
  A8 verification run is where it would appear. Claude Code's own text warns
  that pytest can hang in the sandbox when a project has no `.pytest_cache`
  folder yet; the fixture's tests are plain `unittest`, and Claude Code's Bash
  tool has its own time limit, so a hang costs turns, not the run.
- **The shell-variable refusals may persist.** Whether
  `autoAllowBashIfSandboxed` also lifts "A variable in this command can't be
  checked before it runs" is not stated anywhere this spec could read. The
  verification run reports it; if those refusals remain, they are counted by
  TCW-224's reporting and are a follow-up, not a reason to widen this change.
- **Windows and a Linux machine without bubblewrap and socat cannot run the
  harness at all now.** `failIfUnavailable` makes that a refusal at start
  rather than a run without limits. Today's harness is run by hand on macOS.
- **A newer Claude Code may rename these keys.** The isolation check reads
  `sandbox_enabled` from the `init` event, so a run whose sandbox silently
  failed to turn on is reported rather than trusted.

## Notes

The A8 stream this spec quotes is outside the repository, in the scratch
folder of the session that ran TCW-209; TCW-209's implement round 1 (task
11) records the run.
