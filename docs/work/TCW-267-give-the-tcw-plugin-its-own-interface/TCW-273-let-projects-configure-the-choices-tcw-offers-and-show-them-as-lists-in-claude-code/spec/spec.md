# Spec — Let projects configure the choices TCW offers, and show them as lists in Claude Code

Terms: a **choice** is a question TCW has an agent ask a person, with **options** to pick
from. A **mod** is plugin code that runs inside Claude Code and can draw in its interface. A
**pane** is the area a mod opens for its own content. D1 to D8 are the shared decisions in
TCW-267's spec. "Tested" means a run described under [Notes](#notes). "Documented" means read
in Claude Code's published types and not tried.

## Capability changes

- **New:** `work/ask-a-choice` (the command), `work/configure-choices`, `plugin/answer-a-choice`.
- **Changed:** `work/run-a-procedure` (the audit), `skills/work`, `skills/extras-autonomous-work`,
  `skills/commands-drive-work-to-completion`, and `plugin/turn-the-interface-off`, which gains a
  setting.
- **New taxonomy:** the Vocabulary term `choice`. **Changed:** the Feature `claude-code-interface`.

TCW-267's list of expected records did not have `work/ask-a-choice`, `skills/work` or
`plugin/turn-the-interface-off`.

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
3. In Claude Code a person answers for two items or forty with the arrow keys and Enter, and
   sends one message.
4. A person can read what an option will have the agent do before picking it.

## Non-goals

- Submitting an answer, or acting on it, without the person pressing Enter.
- Options that run a command, a script or a file's contents.
- Recording who decided something. An answer to a choice is never a qa verdict.

**Left for later,** so that the first version stays small:

- **choices of a project's own**, attached to a stage or not. This is the request's open question,
  and the answer here is no. No TCW text would ask such a choice, a project can already write a
  question into a stage's instructions, and procedures have the same limit;
- options for some items only (`when:`), which procedures do have;
- options one person sets for themselves. TCW-267 decided that the key is shared (its S-5);
- changing a choice's question, or reordering items in the list. The person can type an order;
- one answer for all remaining items at once;
- a list for a choice with one answer, such as `run-stages`. Typing "here" is shorter than opening
  a list;
- opening an item from the list. `/tcw-work-item` does it;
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

**6. The list in Claude Code.** It is part of TCW-270's mod and starts under the same conditions. A
new setting, `choices`, on by default, turns off this part alone. The mod names only events that
Claude Code 2.1.299 knows.

- **Noticing a choice.** When `tcw work choice` succeeds in the main conversation, the mod runs the
  same command with `--json`, in the folder the session was in before the call and with the same
  `-C`. The name `tcw` must stand where a command starts, as in TCW-272. Output shortened by a pipe
  does no harm, since the mod does not read it. It notices only a choice asked about two or more items.
- **What it can read:** plain words, text in single quotes, text in double quotes without `$` or a
  backquote, an apostrophe written `'\''`, any character after a backslash, and a command split over
  lines with a backslash at each end. Forty items with notes are written that way.
- **When it cannot tell,** because the command line also changes folder (`cd`), or an argument holds a
  shell variable or another command, the earlier choice is no longer offered. `/tcw-choices` then says
  that a newer choice was asked which cannot be shown, and to answer it in the chat.
- **A choice asked again** with the same name and the same items keeps the answers already given.
- **A new choice while the pane is open** waits. The pane says that a newer one was asked, and
  `/tcw-choices` opens that one after the pane is closed.
- **Telling the person.** At the end of that turn one dim line in the chat says "To answer from a
  list, type /tcw-choices". The model does not receive it (documented). The mod has one listener for the
  end of a turn, shared with TCW-272, because a second one stops the whole mod from loading (tested). Nothing opens by itself (D6), and the strip
  above the prompt stays TCW-271's.
- **Until when.** `/tcw-choices` opens the last choice asked, answered or not, until another is asked
  or the conversation is cleared. With none, it says so. The choice and the answers are kept with
  the conversation, as TCW-271's list is, under a key of their own, so they survive compaction. They
  return after resuming in the versions rule 8 of TCW-271's spec names, the first tried being 2.1.333.

**7. Answering.** The pane is TCW-270's, with its size rules. It asks about one item at a time.

- The line above the options gives the place, the item and what it is about, such as "3 of 12,
  TCW-40, Discard: done in TCW-38". That is the note, or without one the title from TCW-270's list. The
  question, title and note stand above it in full where there is room.
- Up and Down choose, and Enter answers and goes on. After the options come "No answer now", "What these
  options mean" and "Go back" to the item before. These are rows because a letter key does nothing while a list has the keyboard (tested). On an item already
  answered, the list starts at that answer.
- "What these options mean" shows each option's label and whole description, wrapped, and `b` returns.
  For an option of the project's own it also shows the whole instruction, and in the list its label is
  followed by "(this project's)". So a label such as "Leave it as it is" cannot hide an instruction
  that does something else. A person whose list shows no such mark has TCW's own options.
- Where the list has more rows than the pane, the last row that fits is "More", which shows the rest.
  Before 2.1.334 a pane at 80x24 has 6 rows, and a longer list goes on below its edge unseen (tested).
- After the last item, a final page counts the answers for each option, and the items without one. It
  has two rows, first "Go back" and then "Put these answers in the prompt box", so holding Enter down
  never fills the box.
- Closing the pane loses nothing. `/tcw-choices` goes on where the person was.

**8. The message.** It is added after any text in the prompt box, on a new line. The pane stays,
and says "In the prompt box. Press Esc to go there.", because a second Enter right after the first would
otherwise send the message unread (tested). The person goes to the box, reads it, changes it if they like, and presses Enter:

```text
Answers to the TCW choice settle-audit:
- TCW-38: Leave it as it is (keep)
- TCW-40: Discard it (discard)
No answer: TCW-41
```

- An item is named by its ticket key when TCW-270's list has one for it, and otherwise as the agent
  named it. Titles and notes are left out: other people or the agent wrote them, and the message
  counts as the person's own words. "Do what the audit recommends" for an item whose note begins with
  "Discard:" is written "Do what the audit recommends: discard it (recommend)".
- The message never says who decided (S-1). The agent has the instructions from the command.
- If Claude Code refuses the text, as it does while a dialog is open, the pane says so, and shows the
  message to type. When it cannot say whether the text arrived, the pane says to look in the box first.
- `/tcw-choices` on a choice already put in the box says when that was.

**9. A rule of the earlier items changes.** TCW-270's criterion 15 forbids `$.prompt.fill`, and
TCW-271's criterion 14 and TCW-272's criterion 14 repeat it. D1 allows filling the box, and TCW-267's
own criterion 4 forbids only `$.prompt.submit` and `$.session.send`. From this item on, one function of
the mod may call `$.prompt.fill`, and only when the person has picked the row for it. TCW-281 needs the
same.

### Alternatives considered

- **Claude Code's question dialog.** It takes 2 to 4 options (documented), one set for each question,
  and a project cannot configure it.
- **Reading the options from the command's printed text.** A pipe that shortens it would lose them.
- **Opening the pane when a choice is asked.** D6 forbids it.
- **A row in the strip, or a label in the footer.** TCW-271 and TCW-272 use those.
- **The whole instruction in the message.** Forty copies of a paragraph hide what was chosen.
- **Items as the options of one list.** Nothing would then be left for a project to configure, and each
  item could get only a yes or a no.

## Abstraction litmus test

- **`work.choices`** belongs to the repository. It is configuration, read like `work.procedures` in both
  modes. No backend operation.
- **`tcw work choice`** adds no backend operation. It uses two that exist, **lookup** for a ticket key and
  **is item folder**, exactly as `tcw work path` does. A store that is not files answers both.
- **The list and the answers** are session data in one harness, and stay out of the model. The answer
  reaches TCW only as what the agent then does, under TCW's normal checks.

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
- **S-1:** rules 1, 3 and 8. An answer picks what the agent does next. It is not a verdict, and does not
  move an item out of a stage that the backend keeps.
- **S-2:** the choice, its options and the rules for the agent come from the CLI. Only the list is
  Claude Code's.
- **S-3, S-8:** the same in both backends, and it works with Jira unreachable.
- **S-4:** a worktree has its own copy of the shared file.
- **S-5:** a shared key, unlike `work.procedures`, which a person may override. The `choices` setting is
  the person's own.
- **S-6:** the command never waits for input. An unattended run asks only `pick-items`, at its start, as
  it does today. Without a screen there is no list.
- **S-7, S-10, S-11:** no item, project file or git state is changed.
- **S-9:** a TCW older than this one refuses a project that sets `work.choices`, as an unknown key, on every
  command (run on 4.5.0). The document accepts that for new keys, and the release notes say it. A project
  that does not set it is unaffected.
- **S-12:** no shell is started. A PowerShell command is read like a Bash one.
- **S-13:** a project with no work items never has these choices asked.

This adds no setup to that document.

## Acceptance criteria

"Newest" is the newest Claude Code when the round is written, and is meant where no version is named.

1. With nothing configured, `tcw work choice` prints for each of the three choices the question and the
   options of rule 1, in that order, as text and as JSON.
2. With the list `inherit: true` and an option `keep` of the project's own under `settle-audit`, both
   forms show four options in TCW's order, with only `keep` changed. The mod's list shows the same.
   With a list that has no `inherit: true`, only the project's options appear. With `inherit: true`
   last, the project's come first. In both forms, and in the mod's list, exactly the project's options are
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
6. A choice set to `[]` prints nothing on standard output, a note on standard error, and exits 0. In
   Claude Code no line about `/tcw-choices` then appears.
7. The three places of rule 4 name the command and single quotes, and state no default option's label. The text form holds every rule for the agent that rule 3 names. The `work` skill holds the
   text of rule 5 word for word, and the instruction of `recommend` its sentence on discarding. The
   instruction of `work` says that it is no word to leave a stage the backend keeps.
8. With `choices` off, with `interface` off, under `claude -p` and outside a TCW project there is no line,
   no `/tcw-choices` and no extra `tcw` process. With `choices` off, `/tcw-work-item` works.
9. Each of these in the main conversation makes `/tcw-choices` show the right items and options:
   the plain command; one with a note in single quotes and one in double quotes; one with
   `tcw -C <folder>`; one piped into `tail -1`; one run after an earlier command changed
   folder; and one with 40 items over 40 lines, with an apostrophe in a note. Each of these leaves the last
   choice as it was: the command run by a subagent; one that failed; one about a single item; and
   `echo "tcw work choice pick-items"`. After `cd <folder> && tcw work choice …` and after one with `$ITEMS`,
   `/tcw-choices` offers no list and says to answer in the chat. The same choice asked again about the same
   items keeps its answers. A choice asked while the pane is open leaves the pane's rows as they were.
10. At 80x24 and at 160x50, in fullscreen display mode and with `CLAUDE_CODE_NO_FLICKER=0`, which turns
    it off, using only the keyboard: a person answers 12 items with a note each, seeing each item's key
    and the start of its note while choosing; goes back and changes the fifth; reads the whole description of every
    option, and the instruction of one that is the project's own; leaves one without an answer; closes and reopens the pane without losing an answer; and puts the message in the
    prompt box. The message is exactly as rule 8 says, and nothing was sent. The same holds in 2.1.299 and
    in one version from 2.1.314 to 2.1.333, where every row of the list can be reached and seen.
11. Pressing Enter 40 times in a row from the first of 12 items puts nothing in the prompt box. Pressing it
    twice within a tenth of a second on "Put these answers in the prompt box" fills the box once and sends
    nothing.
12. With "Also, thanks." in the prompt box, the message follows it on a new line. After Enter, the model
    receives one message with both, not marked as a plugin's. While a permission question is open, the box
    is unchanged, and the pane says why.
13. After `/clear`, `/tcw-choices` says that there is no choice. After `/compact`, after resuming with
    `--continue` and after `/resume`, it shows the last one with its answers. TCW-271's question list is the same before and after all of this.
14. An item whose title and note hold marker words gives a message without them.
15. `claude plugin validate` reports no error and lists no `$.prompt.submit` and no `$.session.send`. The
    mod's source calls `$.prompt.fill` in exactly one place. The tests that hold TCW-270's criterion 15 are
    changed to say this, and nothing else in that criterion changes.

### Coverage

"M" is a test of the mod's own, "P" a pytest test, "H" a check by hand recorded in the implement round.
"-": the criterion does not reach the rule. Nothing is built, so no line is cited.

| #   | 1   | 2   | 3   | 4   | 5   | 6    | 7    | 8    | 9   |
| --- | --- | --- | --- | --- | --- | ---- | ---- | ---- | --- |
| 1   | P   | -   | P   | -   | -   | -    | -    | -    | -   |
| 2   | P   | P   | P   | -   | -   | M, H | M    | -    | -   |
| 3   | -   | P   | -   | -   | -   | -    | -    | -    | -   |
| 4   | -   | P   | -   | -   | -   | -    | -    | -    | -   |
| 5   | -   | -   | P   | -   | -   | -    | -    | -    | -   |
| 6   | -   | P   | P   | -   | -   | M    | -    | -    | -   |
| 7   | P   | -   | P   | P   | P   | -    | -    | -    | -   |
| 8   | -   | -   | -   | -   | -   | M, H | -    | -    | -   |
| 9   | -   | -   | -   | -   | -   | M, H | -    | -    | -   |
| 10  | -   | -   | -   | -   | -   | H    | M, H | M, H | -   |
| 11  | -   | -   | -   | -   | -   | -    | M, H | -    | -   |
| 12  | -   | -   | -   | -   | -   | -    | -    | M, H | -   |
| 13  | -   | -   | -   | -   | -   | M, H | M    | -    | -   |
| 14  | -   | -   | -   | -   | -   | -    | -    | M    | -   |
| 15  | -   | -   | -   | -   | -   | -    | -    | -    | P   |

TCW-267's criterion 7 is held by 2 and 3, its criterion 4 by 15, and its criterion 9 by 8.

## Risks

- **An agent may ask in prose without running the command.** Then no list appears, and the person answers
  as today. No real model has been tried with this wording. The QA plan has one do all three.
- **A project that replaced `audit-backlog` or `unattended-work`** keeps its own text. The skills still name
  the choices.
- **A question may show twice,** in TCW-271's strip and as a choice, since agents are told to list whatever
  waits for the person. Answering the choice answers the question, and the agent closes it.
- **A note can mislead,** since the agent writes it. "Do what the audit recommends" then approves what the
  report says, so the audit's own rules on evidence still matter.
- **The mod interface may change.** All calls to it stay in `hooks/mod/`.

## Notes

Tested on 2026-12-22 with a throwaway mod and a stand-in for the new command, in a simulated terminal on
macOS, with clean settings and a stand-in for the model. Claude Code 2.1.299, 2.1.325 and 2.1.356 gave the
same results unless said here.

- The mod saw the command, ran it again with `--json`, and drew the list. At the end of the turn the line in
  the chat appeared, in 2.1.356 without fullscreen display mode too.
- With arrow keys and Enter, three items were answered, one after going back, and the message was put in the
  prompt box at 80x24. One Enter sent it, and the request to the model held it without the mod's name.
- With 40 items at 160x50, in 2.1.299 and 2.1.356, the message was added after text already in the box, which
  was kept. The model received both as one message.
- `cd sub && tcw …` reported the folder from before the command, also when asked after it. The next command
  reported `sub`. This is why rule 6 leaves such a line alone.
- In 2.1.299 and 2.1.325 at 80x24 the pane had 6 rows. A heading above the list scrolled out of view, so the
  line that belongs to the list has to name the item. A list of 7 rows hid the last two. With "More", all
  were reached.
- A letter key did nothing while the list had the keyboard, in 2.1.299 and 2.1.356.
- Claude Code remembers the last row picked in a list. Returning to an item therefore started at "Go back",
  until each visit used a list of its own.
- Rows and the line above them are cut at the edge with "…", not wrapped.

Not tried: a real model, the desktop app, VS Code, Windows, mouse clicks on a row, filling the box while a
dialog is open (documented as refused), "What these options mean", a command over several lines, compaction,
and resuming. That kept data survives resuming from
2.1.333 is TCW-271's finding, not repeated here.
