# Plan — Let projects configure the choices TCW offers

Rules 1 to 5 and criteria 1 to 7 are those of the spec. Steps 1 and 2 add the key, step 3 the
command, step 4 the wording that uses it. The tests pass after every step. In each step the tests
are written first and seen to fail.

The riskiest change is step 2, because every command reads the configuration. It comes after
the pure code it calls is written and tested.

## Steps

### 1. The three choices, and how a project's list is read

- **Create** `tcw/work/choices.py`, which imports nothing from `tcw/config.py`:
    - `Option`: `id`, `label`, `description`, `instruction`, and `own`, true for a project's option;
    - `Choice`: `id`, `question`, and TCW's own `options`;
    - `CHOICES`, the table of rule 1 with its descriptions and instructions, and `CHOICE_IDS`;
    - `combined(choice, entries)`: the options offered, from a list in which one marker stands for
      TCW's own. An option with the ID of one of TCW's replaces it where it stood.
- **Change** `tcw/work/config.py`: `choices` joins `WORK_KEYS`, `WorkConfig` gets `choices`, a mapping
  from each choice's ID to the options it offers, and `_parse_choices` makes every check of rule 2 that
  concerns one option or one list. A problem names the list's entry, as a binding's does, and the message
  names the field: the entry's number is what `tcw/config.py` turns into its place in the file.
- **Create** `tests/test_choice_config.py`, first part: `parse_work_config` with each mistake, and
  `combined` with the marker first, last and absent.
- **Proof:** the parts of criteria 2 and 3 that need no file.

### 2. The key in the layered configuration

- **Change** `tcw/config.py`: `built_in_values` gives each choice `[{builtin: true}]`.
  `_takes_inherit` accepts `work.choices.<choice>`, so that `inherit: true` is resolved, a second one is
  refused, and `builtin:` in a file is refused. The two messages there also name this list.
  `_is_chain` stays as it is: it is about lists of bindings, whose files are checked and which a
  person may add to.
  `PERSONAL_KEYS` and `INHERITED_KEYS` do not change, so the key is shared and no parent passes it.
- **Change** `tcw/config_keys.py`: `known_keys` gets `work.choices` and each choice under it, so that a
  variable naming one is refused as a shared key and not as an unknown one.
- **Change** `tcw/config_cli.py`: `_packaged` names `tcw/work/choices.py` for the entry that stands for
  TCW's own options.
- **Change** `tests/test_config_keys.py`, `tests/config/` and any other test that lists every key
  or the whole output of `tcw project config`.
- **Extend** `tests/test_choice_config.py`: `tcw validate` and `tcw project config` on real files, a
  personal file, the user-wide file, a variable, and a parent whose link passes `config`.
- **Proof:** criteria 3 and 4.

### 3. `tcw work choice`

- **Change** `tcw/work/choices.py`: `note_of(text)` (a line break becomes a space, an empty note is
  none, more than 200 characters are cut and marked), and `text(choice, options, items)`, the text form
  with the rules for the agent.
- **Change** `tcw/work/cli.py`: `_choice`, and its parser after `procedure`. In this order it checks the
  choice's ID, reads the project's facts, resolves every item as `_path` does, refuses an item named
  twice, and only then prints. The active project's backend is opened once for all the items.
- **Create** `tests/work/test_choice.py`: the text and the JSON with nothing configured; the two lists of
  criterion 2; every form of an item's name; a work store in a second repository; a Jira that refuses
  every connection; each exit code; notes; a choice turned off; no file changed.
- **Change** `tests/test_cli_contract.py` and `tests/test_cli_help_standard.py`, which list every command.
- **Proof:** criteria 1, 2, 5 and 6, and the part of 7 on the text form.

### 4. Where the choices are asked

- **Change** `skills/extras-autonomous-work/SKILL.md`: "Ask once, at the start" runs
  `tcw work choice pick-items` with the items in the order proposed.
- **Change** `skills/commands-drive-work-to-completion/SKILL.md`: "Before implement begins" runs
  `tcw work choice run-stages <slug>`.
- **Change** `tcw/work/procedures/audit-backlog.md`: a section after "Reporting" that runs
  `tcw work choice settle-audit`, with how a note begins and the order of the items.
- **Change** `skills/work/SKILL.md`: the two sentences of rule 5, word for word.
- Each of the first three says: on a line of its own, notes in single quotes, and what to do with a
  `tcw` that has no such command.
- **Create** `tests/test_choice_wording.py` for criterion 7. It reads rule 5's text from a copy in the
  test, not from the spec, whose folder may move.
- **Proof:** criterion 7. That an agent follows the wording cannot be tested without a real model. The
  QA plan has a person try it.

### 5. Records

- With `tcw taxonomy procedure create`: the Vocabulary term `choice`.
- With `tcw capabilities procedure create`: add `work/ask-a-choice` and `work/configure-choices`, and
  change `work/run-a-procedure`, `skills/work`, `skills/extras-autonomous-work` and
  `skills/commands-drive-work-to-completion`.
- `tcw` runs from this checkout, whose code is by then changed, so the files are written by hand in the
  form of their neighbours. **Proof:** `tcw validate`.

### 6. Documentation Sync

- `skills/configure/references/work.md`: a section "Choices" with the key `work.choices.*`, and the
  sentences on what a parent passes and where `inherit: true` is accepted.
  `skills/configure/references/personal.md`: the key's row, shared.
  `skills/configure/SKILL.md`: "choices" in the description and the table.
- `docs/guide/configuration.md`: a section "Choices" after "Procedures", with an example to copy, and
  which skill or procedure asks each one.
- `docs/guide/work.md`: a row in "Commands". `docs/guide/cli.md`: the new JSON form, if it lists those of the
  other commands.
- `skills/work/references/commands.md`: a row.
- `docs/development/use-cases.md`: UC-3's known gap (a family shares options only by copying them), and
  S-9's list of keys an older `tcw` refuses.
- `docs/development/documentation.md`: the row for the new section in the table of owners.
- `docs/release-notes/upcoming/` and `docs/changelogs/upcoming/`: one file each, named after the item's
  folder. The release notes say that a project which sets the key stops an older `tcw`.
- `tests/test_configuration_text_home.py`, which lists every documented key.
- No change expected: `README.md` and `CONTRIBUTING.md` (nothing about installing, what a part is for or
  working on TCW changes), `docs/guide/jira.md` (no ticket is read or changed), and `examples/` (no command
  their READMEs show changes).

### 7. Closing checks

- Break the code on purpose in several places and see a test fail for each.
- The whole suite as `.tcw/prompts/lifecycle/review.md` asks, on Python 3.11 or 3.12 where there is one, and
  `tcw validate`.
- Write `implement/round-1.md` with evidence for each criterion.

## Verification

What the tests cannot check, and the QA plan covers:

- whether an agent runs the command, shows its output and follows its rules;
- whether the options and the text form read well to a person. Sample output goes to the requester.

## Coverage

| Criterion | Step       |
| --------- | ---------- |
| 1         | 1, 3       |
| 2         | 1, 3       |
| 3         | 1, 2       |
| 4         | 2          |
| 5         | 3          |
| 6         | 3          |
| 7         | 1, 3, 4    |
