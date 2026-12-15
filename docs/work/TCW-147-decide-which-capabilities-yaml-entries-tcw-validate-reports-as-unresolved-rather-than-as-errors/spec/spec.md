# Spec — Decide which capabilities.yaml entries tcw validate reports as unresolved rather than as errors

Written in an autonomous run with no requester present. Every decision taken
in the requester's place is marked **Decision**, with its reason and the
option not taken. Code references are to `main` at `9590f123` (2026-12-15).
The coordinating session settled one case before this spec: an entry naming
a project that is not on this machine is `unresolved`
(`docs/development/use-cases.md:426-428`, UC-6; TCW-110's spec, `:567` and
`:593-597`).

## Capability changes

Changed (declared in `capabilities.yaml`; no record is written at this stage):

- `tcw.capabilities/cli/validate-a-project`: while an item is being worked, a
  `capabilities.yaml` entry that cannot be checked because what it needs is
  not on this machine is `unresolved`; the other could-not-check cases stay
  errors.
- `tcw.capabilities/work/declare-capability-changes-in-a-child-projects-ledger`:
  says the same for `tcw validate`; the gate's refusal, which the record
  already describes, is unchanged.

## Reproduction

Checked on `main` with `tcw` 4.3.0. A project `p` (all three stores), a
project `noledger` beside it that keeps work only
(`tcw project new work --id noledger`), and `p`'s manifest placing `ghost` at
`../ghost`, a folder that does not exist, and `noledger` at `../noledger`. An
item at `request` in `p` whose `capabilities.yaml` is:

```yaml
changed:
    - ghost.capabilities/a/b
    - noledger.capabilities/a/b
    - p.capabilities/a/b
taxonomy:
    changed:
        - ghost.taxonomy/t
```

`tcw validate` in `p`, exit 1:

```
unresolved: .tcw/tcw-manifest.yaml: project 'ghost' is not on this machine: …/p/.tcw/tcw-manifest.yaml places it at …/ghost
error: docs/work/2026-12-15-probe/capabilities.yaml: ghost.capabilities/a/b: could not be checked: project 'ghost' is not on this machine: …
error: docs/work/2026-12-15-probe/capabilities.yaml: noledger.capabilities/a/b: could not be checked: project 'noledger' keeps no capabilities ledger
error: docs/work/2026-12-15-probe/capabilities.yaml: term ghost.taxonomy/t: could not be checked: project 'ghost' is not on this machine: …
3 errors, 0 warnings, 1 unresolved
```

The same run reports the missing project itself as `unresolved` (first line)
while failing on two entries into it. What should happen: the two `ghost`
entries are `unresolved` and the run exits 0, while the `noledger` entry
stays an error (Design, case 3).

## Problem

1. **Every records problem is printed as an error.** `records_problems`
   (`tcw/work/gates.py:219-238`) returns plain strings. Its three callers
   print each as an `error`, each with its own hard-coded `"error"`: the full
   run (`Finding("error", str(path), message)`, `tcw/validate.py:924-926`),
   the check of one item run after a write (`Finding("error", …)`,
   `:835-837`), and `tcw validate --remote` (`run.error(…)`,
   `tcw/work/jira/remote.py:576-577`).
2. **The answer that marks "could not be checked" does not say why.**
   `Unchecked` (`gates.py:44-50`) holds only a reason, and `_unchecked`
   (`:173-174`) turns it into an `_UncheckedProblem` string (`:169-170`).
   The cases that produce one:

   | # | Case | Where | Today |
   | - | ---- | ----- | ----- |
   | 1a | The entry's project is not on this machine (`Unreachable`) | `route_capability_path`, `gates.py:374-375`; for a term, `Locator.exists` answering `UNRESOLVED`, `:448-449` | error |
   | 1b | The project is here, but its ledger lives in a repository not fetched to this machine (`StoreNotProvisioned`, `tcw/store/base.py:88`, a `ValueError`) | caught as a read error, `gates.py:378-379` | error |
   | 1c | The ledger is here, but the capability's combined view needs a project that is not (`InheritedUnavailable` whose `reason` is `"missing"`, `tcw/errors.py:119`, built at `tcw/store/base.py:874-877`) | `gates.py:416-417`, `:429-430` | error |
   | 1d | The ledger is here, and the project it inherits from is here too, but that project's parent links cannot be read, or its store for the axis cannot be opened (`InheritedUnavailable` whose `reason` is `"unreadable"` or `"store"`, `tcw/store/base.py:867-881`) | same sites as 1c | error |
   | 2 | The entry names the item's own project, which keeps no capabilities ledger (or, for a term, no taxonomy) | `gates.py:367-370`, `:438-439` | error |
   | 3 | The entry names another project that is here and keeps no ledger | `gates.py:380-381` | error |
   | 4 | The ledger is here and cannot be read (a YAML error, a broken reference, a wrong store declaration) | `_READ_ERRORS`, `gates.py:387`, caught at `:378-379`, `:403-404`, `:416-417`, `:429-430`, `:442-443` | error |

3. **The item's own ledger, when not fetched here, is misreported.**
   `project_reader` (`gates.py:471-480`) opens the project's own stores with
   `_open_or_reason` (`:461-468`), which returns the reason a store could not
   be opened, and then discards it (`own, _ = …`, `:477-478`). A project
   whose own ledger is declared in a repository not fetched here (1b for its
   own project) therefore gets case 2's message, "this project keeps no
   capabilities ledger", which is false, and its docstring's promise that an
   unopenable store gives "an `Unchecked` answer naming why" is not kept.
   (Grounded in the code; plan step 1 writes the test that shows it.)
4. **The guides state today's behaviour as intended.**
   `docs/guide/linking-and-validation.md:251-257` ("which here is an error
   rather than unresolved") and `docs/guide/taxonomy-and-capabilities.md:788-792`.
5. **This contradicts a stated requirement.** UC-6
   (`docs/development/use-cases.md:426-428`): references into a missing
   project, "and what the project inherits from it", are unresolved, "so a
   fresh clone in CI can run it". The same run already treats an item's
   `parent` and `blocked-by` into a missing project as unresolved
   (`tcw/work/references.py:81-82`), and a project's own store declared but
   absent as unresolved (`tcw/validate.py:309`).

## Goals

1. Cases 1a, 1b and 1c are reported as `unresolved` by `tcw validate`, by the
   one-item check after a write, and by `tcw validate --remote`, so a run that
   has nothing else wrong exits 0.
2. Cases 1d, 2, 3 and 4 stay errors, in all three.
3. Case 1b for the item's own project is reported as 1b, with the store's own
   reason, not as case 2.
4. The records gate is unchanged: every could-not-check answer still stops
   the move out of `implement` (`gates.py:46-47`, `tcw/work/advance.py:208`).
5. The two guide passages and the two capability records say the new rule.

## Non-goals

- The records gate's verdict, as above.
- `tcw capabilities drift`, which reports could-not-check answers as its own
  kind, `unchecked` (`gates.py:330-333`), and exits 1 for any finding. Not
  changed here.
- Other could-not-check findings outside `capabilities.yaml`, including a
  `tcw://` link into a project whose store is not fetched (`Locator.exists`
  does not catch `StoreNotProvisioned`, `tcw/locate.py:108-112`). Noted for a
  follow-up, not changed.
- Letting one run use a related project at a chosen branch (TCW-189).
- Items at a finished stage, which are not checked today and stay unchecked.

## Design

**The rule.** A could-not-check answer is `unresolved` exactly when the thing
it could not read is not on this machine: a project, a store's repository, or
a project the owner inherits from. Every other could-not-check answer is an
error, because something that *is* on this machine says the entry is wrong.

- **Case 1a**: unresolved. Settled before this spec (UC-6, TCW-110).
- **[SIGNIFICANT] Decision, cases 1b and 1c: unresolved.** Both are "not on
  this machine": 1b is a ledger whose repository a fresh clone has not
  fetched, which is exactly UC-6's CI case and how `tcw validate` already
  treats the project's own absent store (`tcw/validate.py:309`); 1c is UC-6's
  "what the project inherits from it". The option not taken: keep them
  errors, on the ground that `tcw project provision` fixes 1b; but then a CI
  job on a fresh clone fails for a reason the project cannot fix in its own
  files, which is what UC-6 forbids.
- **Decision, case 1d: error.** `InheritedUnavailable` is one exception
  type for three causes, told apart by its `reason` attribute: `"missing"`
  (the inherited project is not on this machine), `"unreadable"` (it is here,
  but its parent links cannot be read) and `"store"` (it is here, but its
  store for the axis cannot be opened). Only `"missing"` is absence; the
  other two mean a file on this machine is wrong or cannot be opened, which
  is case 4's reasoning. So the exception type alone does not decide the
  severity; its `reason` does. The option not taken: every
  `InheritedUnavailable` unresolved, which would hide a broken parent
  configuration on this machine as "not here".
- **Decision, case 2: error.** The entry names a project that is here and
  that, by its own configuration, keeps no ledger; the message already says
  how to fix the entry. No machine has a different answer.
- **Decision, case 3: error.** Same reasoning: the project is on this machine
  and says it keeps no ledger, so the entry names the wrong project, or that
  project must start one. This is how a `tcw://` link to an object that is
  not there is treated (an error, `tcw/validate.py:562`). The option not
  taken: unresolved, which would let a misspelt-but-real project name pass
  CI for ever, the reason TCW-110 made an unknown project an error
  (its spec, `:571-573`).
- **Decision, case 4: error.** The ledger is here and broken; that is the
  owning project's problem to fix, and hiding it as "could not check" would
  hide it everywhere. Consistent with how `tcw validate` reports a broken
  state file in its own project.

**Consistency with TCW-146 and TCW-130.** Both are at `request`, with no
decision yet (`tcw work show`, 2026-12-15). TCW-146 decides the severity of
an unknown configuration key and TCW-130 which broken files may stop other
checks; neither reports anything as `unresolved`. The rule above (unresolved
means "not on this machine", nothing else) is the one `tcw validate` already
uses for its other `unresolved` findings
(`docs/guide/linking-and-validation.md:155-158`), and it is the rule those
items should keep; no conflict.

**Mechanism.**

1. `Unchecked` (`gates.py:44`) gains two fields: `absent: bool = False`,
   true when the cause is that something is not on this machine, and
   `cause: Exception | None = None`, the exception it was built from, so the
   typed cause is kept rather than flattened into text. Every place that
   builds an `Unchecked` sets `absent` from the cause: `Unreachable` and
   `StoreNotProvisioned` set it; `InheritedUnavailable` sets it only when its
   `reason` is `"missing"` (cases 1c and 1d); a term's `UNRESOLVED` lookup
   sets it; everything else leaves it false. One helper,
   `_unchecked_from(error) -> Unchecked`, makes that choice for a caught
   exception, so the six `except` sites do not each repeat it.
2. `_unchecked` returns an `_UncheckedProblem` carrying `absent`. A public
   function `problem_level(problem: str) -> str` in `tcw/work/gates.py`
   answers `"unresolved"` for an `_UncheckedProblem` whose `absent` is true,
   and `"error"` for every other problem. Records problems stay strings, so
   the gate (which only counts them) and drift (which already distinguishes
   `_UncheckedProblem`) need no change.
3. The three callers (Problem 1) print each problem at
   `problem_level(problem)`, all through that one function, so none of them
   keeps its own hard-coded `"error"`: `tcw/validate.py:835-837` (one item)
   and `:924-926` (the full run) build `Finding(problem_level(message), …)`.
   In `remote.py` that is
   `run.findings.append(Finding(level, str(item.slug), message))`, as the
   function already does for other findings (`:555`).
4. `project_reader` keeps the reason `_open_or_reason` returns for each own
   store, and the reader uses it: for the item's own project, a store that
   could not be opened answers `Unchecked(<its reason>, absent=<whether the
   cause is StoreNotProvisioned>)`, and only a project that declares no such
   store gets case 2's message. `_open_or_reason` returns the exception
   rather than its text, so the cause can be tested by type.
5. The message text of every finding is unchanged; only its severity moves.

## Abstraction litmus test

No new backend operation. The records reader (`RecordsReader`,
`gates.py:79`) is TCW's own model over stores, not a backend operation; its
`Unchecked` answer gains a field saying whether the cause was absence. Any
store, filesystem or not, can say "the project is not here" as distinct from
"the project said no", so the distinction is not a filesystem trick. Jira
mode reads `capabilities.yaml` as a repository file in both modes (the
abstraction guide's second question), and `--remote` takes the same answer.

## Use cases

- **UC-6** (a related project not on this machine): the case this fixes. An
  entry into a missing project, a ledger in an unfetched repository, or an
  owner whose parent is missing is `unresolved`; `tcw validate` exits 0 when
  nothing else is wrong.
- **S-4 and S-6** (a fresh clone; CI): a CI job that clones one repository
  can run `tcw validate` on it even when items declare changes in sibling
  projects' ledgers.
- **UC-4** (a planning workspace and several repositories): the planning
  project keeps no ledger and names others' (the guide's "A project with no
  ledger of its own"). Entries naming the workspace itself stay errors
  (case 2); entries naming a repository not cloned here become unresolved.
- **UC-3** (a monorepo): siblings are all present, so only cases 2–4 arise;
  unchanged.
- **UC-5 and S-3** (Jira; both backends): `--remote` gives the same severity
  as plain `tcw validate` for the same entry.
- **UC-1** (single project): an item naming its own project with a ledger
  never produces an unresolved finding; no change.

Checklist: 1 — locates projects through the command's `Locator` as today.
2 — writes nothing. 3 — reads other projects as today; several levels of
inheritance give 1c; missing projects as above. 4 — passes; files and Jira
agree. 5, 6 — no person or harness assumption. 7 — nothing stops halfway.
8 — no cost. 9 — no file format change. 10 — tests remove a sibling project's
folder, use an unfetched store, and a missing grandparent.

## Acceptance criteria

1. In the Reproduction's setup, `tcw validate` in `p` prints the two `ghost`
   lines with severity `unresolved` (text after the severity unchanged), the
   `noledger` line as `error`, and the summary
   `1 error, 0 warnings, 3 unresolved`; exit 1 (because of `noledger`).
   With the `noledger` entry removed from the file, the same run exits 0.
2. An entry naming a project whose capabilities store is declared in a
   repository that is not provisioned here is `unresolved`, and its message
   is the store's own `has not been provisioned here` reason; the same holds
   when that project is the item's own project, whose message then does not
   say `keeps no capabilities ledger`.
3. An entry naming the item's own capability where the item's project
   inherits from a project whose folder was removed (an override whose
   combined view needs it) is `unresolved`. Where that inherited project is
   present but its own parent links cannot be read (its
   `.tcw/tcw-config.yaml` is not valid YAML), the same entry is an `error`.
4. An entry naming the item's own project when it keeps no ledger is an
   `error` with today's message (`… keeps no capabilities ledger; name the
   ledger's project in the entry …`).
5. An entry naming a project whose ledger holds a state file that is not
   valid YAML is an `error`.
6. `tcw validate --remote` gives the same severity as plain `tcw validate`
   for criteria 1 and 4, at the item's identifier (as it reports today).
7. The one-item check after a write gives the same severities as the full run
   for the same item.
8. `tcw work advance` out of `implement` still refuses for every one of the
   cases above, naming the entry and `could not be checked`.
9. `docs/guide/linking-and-validation.md` and
   `docs/guide/taxonomy-and-capabilities.md` no longer say an entry into a
   missing project is an error, and say which cases are unresolved.

## Risks

- **A real error hidden as unresolved.** The `absent` flag is set only from
  two exception types, a third (`InheritedUnavailable`) only when its
  `reason` is `"missing"`, and one lookup answer; a test per case (plan
  step 1) pins each one, including cases 1d and 4 staying errors.
- **A new exception type later.** A cause not listed stays an error, which
  fails safe (loud rather than silent).
- **The gate and validate now disagree in severity.** Intended, and already
  true of `parent` links: validate reports what is wrong *here*; the gate
  refuses to accept work it could not check.

## Autonomous decisions

- Question: should cases 1b (a ledger in a repository not fetched here) and
  1c (a missing inherited project) be `unresolved`, like case 1a? / Advisor 1
  (a separate Opus agent) said: yes — 1c is UC-6's own words, and
  provisioning fixes 1a too, so "provisioning would fix it" is no reason to
  call 1b an error. / Advisor 2 (Codex) said: yes — provisioning is a remedy
  for absence, not a reason to call absence an error. / Chosen: both
  `unresolved`. / Why: both advisors agreed, and it matches UC-6.
- Question: is every `InheritedUnavailable` an absence? / Advisor 2 (Codex)
  said: no — the same exception also stands for unreadable parent
  configuration and a store that cannot be opened, so the flag must come
  from its `reason` being `"missing"`, keeping the typed cause for the
  others. / Advisor 1 raised no objection. / Chosen: Codex's correction
  (case 1d, Mechanism 1). / Why: the exception type alone would hide broken
  files on this machine as "not here".
- Question: which places print records problems as errors? / Advisor 1
  (Opus) said: two call sites in `tcw/validate.py` hard-code `"error"` (one
  item, `:835-837`; the full run, `:924-926`), as well as `--remote`; all
  must go through one shared classification. / Advisor 2 did not dispute
  it. / Chosen: all three through `problem_level` (Mechanism 3). / Why: a
  site missed would report a different severity for the same entry.

## QA plan (to post)

QA plan

**What changed.** When a work item's `capabilities.yaml` names a capability
or term in a project that is not on this machine, `tcw validate` used to fail
(exit 1). It now lists that entry as `unresolved` and passes, as it already
does for other references into a missing project. Entries that are wrong for
reasons on this machine still fail.

**Environment.** This branch's `tcw` installed. Two folders side by side:
`p`, a git repository made a project with `tcw project new --id p`, and
`noledger`, made with `tcw project new work --id noledger`. In `p`, a file
`.tcw/tcw-manifest.yaml` with `tcw-version: 4.3.0` and `projects:` mapping
`ghost: ../ghost` and `noledger: ../noledger` (no `ghost` folder exists). No
accounts; scenario 4 needs a Jira-backed test project.

**Scenarios.**

1. `tcw work new Probe`, then write in its folder a `capabilities.yaml`
   whose `changed:` lists `ghost.capabilities/a/b`. `tcw validate`.
   Expected: one `unresolved:` line for the entry, exit 0.
2. Add `noledger.capabilities/a/b`. Expected: that entry is an `error:`
   line, exit 1; the `ghost` entry is still `unresolved`.
3. Replace the list with `p.capabilities/a/b` after deleting `p`'s
   capabilities folder and its line in `.tcw/tcw-config.yaml` (so `p` keeps
   no ledger). Expected: `error:` saying this project keeps no capabilities
   ledger, exit 1.
4. In a Jira-backed project, the same as scenario 1 with
   `tcw validate --remote`. Expected: `unresolved`, exit 0.
5. Move the item of scenario 1 to `implement` and try
   `tcw work advance` to the next stage. Expected: refused, naming the
   `ghost` entry as could not be checked.
6. A project that inherits its capabilities from a parent which is present
   but whose `.tcw/tcw-config.yaml` is not valid YAML, with an item naming
   one of its own overriding capabilities. Expected: `error:` (not
   `unresolved`), exit 1. Then remove the parent's folder entirely.
   Expected: `unresolved:`, exit 0.

**Not tested.** `tcw capabilities drift` (unchanged); links in Markdown
(unchanged).
