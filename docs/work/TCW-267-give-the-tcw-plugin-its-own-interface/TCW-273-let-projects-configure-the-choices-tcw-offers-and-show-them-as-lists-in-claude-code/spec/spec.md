# Spec — Let projects configure the choices TCW offers

_Approved on 2026-12-22. The requester split the item the same day: the list in Claude Code is now
TCW-282, with its design moved there unchanged._

Terms: a **choice** is a question TCW has an agent ask a person, with **options** to pick
from. D1 to D8 are the shared decisions in TCW-267's spec.

## Capability changes

- **New:** `work/ask-a-choice` (the command), `work/configure-choices`.
- **Changed:** `work/run-a-procedure` (the audit), `skills/work`, `skills/extras-autonomous-work`,
  `skills/commands-drive-work-to-completion`.
- **New taxonomy:** the Vocabulary term `choice`.

TCW-267's list of expected records did not have `work/ask-a-choice` or `skills/work`.

## Problem

- Three choices exist only as sentences, so a project cannot change what is offered, and no
  program can draw them:
    - which items to work on, and in what order (`skills/extras-autonomous-work/SKILL.md:31`);
    - whether to run an item's stages in this session or hand some to subagents
      (`skills/commands-drive-work-to-completion/SKILL.md:19`);
    - what to do with what a backlog audit found (`skills/work/SKILL.md:118`). The audit
      procedure itself only says that approval belongs to the session with the user
      (`tcw/work/procedures/audit-backlog.md:98`).
- Answering for many items means typing a reply for each. The `work` skill therefore forbids
  asking for each item in an audit: "Asking per item is unusable".
- A configuration that holds `work.choices` is refused today as an unknown key (run on 4.5.0).

## Goals

1. A project changes the options of a choice in its configuration.
2. Every harness, and a person at a terminal, gets the same options as text.
3. A person can read what an option will have the agent do before picking it.

## Non-goals

- A list to pick from in Claude Code (TCW-282).
- Options that run a command, a script or a file's contents.
- Recording who decided something. An answer to a choice is never a qa verdict.

**Left for later,** so that the first version stays small:

- **choices of a project's own**, attached to a stage or not. This is the request's open question,
  and the answer here is no. No TCW text would ask such a choice, a project can already write a
  question into a stage's instructions, and procedures have the same limit;
- options for some items only (`when:`), which procedures do have;
- options one person sets for themselves. TCW-267 decided that the key is shared (its S-5);
- changing a choice's question;
- an option marked as recommended. The note in rule 3 says what the agent recommends.

## Design

**1. The three choices.** Their names are fixed, like those of procedures. The question belongs
to TCW, and only the options can be changed. The defaults are:

| Choice         | Question                                      | Options, in this order (ID: label)                                                                                           |
| -------------- | --------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `pick-items`   | Should this item be worked on in this run?    | `work`: Work on it. `leave`: Leave it out.                                                                                   |
| `run-stages`   | How should the remaining stages be done?      | `here`: In this session. `subagents`: Hand stages to subagents.                                                              |
| `settle-audit` | What should be done about the audit's advice? | `keep`: Leave it as it is. `recommend`: Do what the audit recommends. `discard`: Discard it. `discuss`: Talk about it first. |

The instructions behind them keep today's rules. That of `work` says that picking an item does
not tell the agent to move it out of a stage whose record the backend keeps. That of `subagents`
says that moves stay in this session. That of `discard` says to give the reason the audit found.

**2. The configuration.** `work.choices.<choice>` is a list of options:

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

- An option has exactly these four keys, all required and all text. `id` follows TCW's naming
  rule. `label` is one line of at most 40 characters, `description` one line of at most 200, and
  `instruction` at most 2,000 characters.
- A list replaces TCW's options, and `inherit: true` keeps them at that place. An option with the
  ID of one of TCW's own replaces that one where it stood, so one option can be changed without
  copying the others. The same ID twice in the project's own list is refused.
- An empty list turns the choice off (rule 3).
- `command`, `file`, `generate`, `skill`, `blob` or `when` in an option is refused, with a message
  saying that an option is text. An instruction may name a command in words, as TCW's own do:
  the agent reads it, and TCW runs nothing.
- As with a procedure, a mistake is an error in `tcw validate`, and stops every command that reads
  the configuration, naming the key.
- Only `.tcw/tcw-config.yaml` may set it. A personal file or an override variable that tries is
  refused, as for every shared key. A child project does not inherit it, as with procedures.
- `tcw project config` prints each choice, with one `builtin: true` entry for TCW's own options, as
  it does for procedures.

**3. The command.** `tcw work choice <choice> [<item>[=<note>] …] [--json]` prints a choice, and
writes nothing. With items, the question is asked for each. With none, it is asked once.

- An item is named in any form `tcw work path` accepts, another project's by its full identifier. It
  is resolved the way that command does it, so Jira is not contacted.
- A **note** is one line the agent adds about an item, such as what the audit recommends for it. A
  line break in it becomes a space, and an empty note is no note. One longer than 200 characters is
  cut, with a mark that says so.
- The options are those of the project the command runs in, whichever project an item is in.
- The text form prints the question, the items with their notes, and each option with its ID, label, description and instruction, and says which options are the project's own. It ends with rules
  for the agent: show the person the question, the items and the options, with the instruction of each
  option that is the project's own; accept an answer by label, by ID or in the person's own words; let a
  later answer for an item replace an earlier one; do nothing about an item that got no answer; and do not treat an answer as a
  qa verdict.
- With `--json` it prints the choice's ID and question, the project's ID, for each item the name as
  given, the full identifier and the note, and every option with its four fields and `own`, which is true
  for the project's own. For a choice that is turned off, the options are an empty list.
- An unknown choice, or one item named twice, also by two of its names, is a usage error (exit code 2).
  Every other error has the exit code `tcw work path` gives it: 4 for an item that does not exist, 5 for
  one whose project is not on this machine, 1 for a project nobody knows. Nothing is then printed on
  standard output.
- A choice that is turned off prints no text. A note on standard error says that the project offers no
  options, and that the agent should ask in its own words. The exit code is 0.

**4. Where the choices are asked.** The skills and the procedure run the command at the point where
they ask today, on a line of its own:

- `extras-autonomous-work` asks `pick-items`, once, at the start, with the items in the order it
  proposes. An unattended run still decides about subagents by itself
  (`tcw/work/procedures/unattended-work.md:33`), so it never asks `run-stages`.
- `commands-drive-work-to-completion` asks `run-stages` for the item before
  implement begins.
- The audit asks `settle-audit` after its report, for each item it recommends a change to, with the
  recommendation as the note and the items ordered by kind of change.

The skills tell the agent to put each note in single quotes. Notes often repeat words other people
wrote, and in double quotes the shell would run what stands in backquotes or `$(…)`. With a `tcw` that
has no such command, they say to ask in the agent's own words.

**5. The audit's rule changes.** `skills/work/SKILL.md:118` asks for one approval for each kind of
change, because typing an answer for each item is too much work. Its first two sentences become:

> **An audit asks before changing the board**, with the `settle-audit` choice, for every item it
> recommends a change to. Each item gets its own answer, picked or in words. In words, one answer may
> cover one kind of change, such as "yes to the tag edits", or the discards when the question named
> each of them. Asking once for everything is a blanket yes on decisions that deserve thought: when
> the person says yes to everything, ask again by kind. Discard an item only when the answer says so, or
> is "Do what the audit recommends" for an item whose note begins with "Discard:". Otherwise ask again,
> naming it. Ask in words about a finding that belongs to no item.

The rest of the rule stays. So nothing that is refused today is accepted, and in Codex and Pi an audit
takes no more typing than today. The audit begins each note with the kind of change, such as "Discard:"
or "Tag:", and names every kind when it recommends several
for one item, a discard first. The instruction of `recommend`
repeats the sentence on discarding.

### Alternatives considered

- **Claude Code's question dialog.** It takes 2 to 4 options, a project cannot configure it, and other
  harnesses do not have it.
- **Items as the options of one list.** Nothing would then be left for a project to configure, and each
  item could get only a yes or a no.

## Abstraction litmus test

- **`work.choices`** belongs to the repository. It is configuration, read like `work.procedures` in both
  modes. No backend operation.
- **`tcw work choice`** adds no backend operation. It uses two that exist, **lookup** for a ticket key and
  **is item folder**, exactly as `tcw work path` does. A store that is not files answers both.
- **An answer** reaches TCW only as what the agent then does, under TCW's normal checks.

## Use cases

- **UC-1:** no configuration, and no command gets slower. `tcw project config` prints three more keys.
- **UC-2, UC-7, UC-8:** nothing changes. Nothing about a reader is written into a library.
- **UC-3:** the options are those of the project whose folder the command runs in, and each project
  sets its own. A family that wants the same options copies them. For stages and procedures a script can
  share text, but here scripts are refused, so this change adds that to the known gap there.
- **UC-4:** items resolve through the store's configured location, in another repository too. An audit
  of several projects asks about all their items at once, by full identifier, and a change to another
  project's item is still made in that project.
- **UC-5:** a ticket key is looked up in this project's items only, as in `tcw work path`.
- **UC-6:** exit code 5 for an item of a project that is not here. Without items the command reads
  nothing inherited, so a missing parent does not stop it.
- **S-1:** rules 1 and 3. An answer picks what the agent does next. It is not a verdict, and does not
  move an item out of a stage that the backend keeps.
- **S-2:** the choice, its options and the rules for the agent come from the CLI, so every harness has them.
- **S-3, S-8:** the same in both backends, and it works with Jira unreachable.
- **S-4:** a worktree has its own copy of the shared file.
- **S-5:** a shared key, unlike `work.procedures`, which a person may override.
- **S-6:** the command never waits for input. An unattended run asks only `pick-items`, at its start, as it does today.
- **S-7, S-10, S-11:** no item, project file or git state is changed.
- **S-9:** a TCW older than this one refuses a project that sets `work.choices`, as an unknown key, on every
  command (run on 4.5.0). The document accepts that for new keys, and the release notes say it. A project
  that does not set it is unaffected.
- **S-12:** no shell is started. The skills' advice on single quotes holds in PowerShell too.
- **S-13:** a project with no work items never has these choices asked.

This adds no setup to that document.

## Acceptance criteria

1. With nothing configured, `tcw work choice` prints for each of the three choices the question and the
   options of rule 1, in that order, as text and as JSON.
2. With the list `inherit: true` and an option `keep` of the project's own under `settle-audit`, both
   forms show four options in TCW's order, with only `keep` changed.
   With a list that has no `inherit: true`, only the project's options appear. With `inherit: true`
   last, the project's come first. In both forms, exactly the project's options are
   marked as its own.
3. `tcw validate` exits 1 and names the key for each of: an unknown choice; a value that is not a list; an
   option with a missing, extra, blank or over-long field; a label of two lines; an ID used twice; a second
   `inherit: true`; `builtin: true`; and an option holding each of the six keys rule 2 refuses. An
   instruction that says "run `tcw work discard`" passes.
4. `work.choices` in `.tcw/tcw-config.local.yaml`, in the user-wide file and in
   `TCW_WORK_CHOICES__<PROJECT>` is refused as a shared key. A child whose parent link passes `config`
   does not get the parent's options.
5. `tcw work choice` accepts a ticket key, an id-path of a nested item, a full identifier, a full
   identifier with a key, and another project's full identifier, with the store in a second repository, and
   with Jira unreachable. Each error of rule 3 gives the exit code stated and nothing on standard
   output. A note with a line break is printed on one line, and `<item>=` prints no note.
6. A choice set to `[]` prints nothing on standard output, a note on standard error, and exits 0.
7. The three places of rule 4 name the command and single quotes, and state no default option's label. The text form holds every rule for the agent that rule 3 names. The `work` skill holds the
   text of rule 5 word for word, and the instruction of `recommend` its sentence on discarding. The
   instruction of `work` says that it is no word to leave a stage the backend keeps.

### Coverage

"P" is a pytest test. "-": the criterion does not reach the rule. Nothing is built, so no line is cited.

| #   | 1   | 2   | 3   | 4   | 5   |
| --- | --- | --- | --- | --- | --- |
| 1   | P   | -   | P   | -   | -   |
| 2   | P   | P   | P   | -   | -   |
| 3   | -   | P   | -   | -   | -   |
| 4   | -   | P   | -   | -   | -   |
| 5   | -   | -   | P   | -   | -   |
| 6   | -   | P   | P   | -   | -   |
| 7   | P   | -   | P   | P   | P   |

TCW-267's criterion 7 is held by 2 and 3 for the text form, and by TCW-282 for the list.

## Risks

- **An agent may ask in prose without running the command.** Then the project's options are not offered, and the person answers as today. No real model has been tried with this wording. The QA plan has one do all three.
- **A project that replaced `audit-backlog` or `unattended-work`** keeps its own text. The skills still name
  the choices.
- **A note can mislead,** since the agent writes it. "Do what the audit recommends" then approves what the
  report says, so the audit's own rules on evidence still matter.

## Notes

The refusal of `work.choices` by 4.5.0 was run on 2026-12-22. No real model has been tried with the
wording of the skills. What was tested for the list is in TCW-282's spec.
