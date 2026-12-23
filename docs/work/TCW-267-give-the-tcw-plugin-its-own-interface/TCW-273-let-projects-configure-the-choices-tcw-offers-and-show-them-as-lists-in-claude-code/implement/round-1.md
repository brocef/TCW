# Implement round 1

Built as planned, on branch `tcw-273-choices`, on 2026-12-22. This is the first round, so it answers no
rejection. Nothing under `hooks/mod/` was changed.

## What was done

1. **The choices and a project's list.** `tcw/work/choices.py` holds the three choices, their default
   options, and `combined`, which puts a project's options in place. `_parse_choices` and `_parse_option`
   in `tcw/work/config.py` make the checks.
2. **The key.** `tcw/config.py` gives each choice a built-in entry and lets its list take
   `inherit: true`. `tcw/config_keys.py` knows the key, so that a variable that sets it is refused as a
   shared key. `tcw project config` prints it.
3. **The command.** `_choice` and `_asked` in `tcw/work/cli.py`. The active project's store is opened once
   for all the items: 40 items took 0.2 seconds, as long as none.
4. **Where the choices are asked.** The two skills, the `audit-backlog` procedure, and rule 5's text, word
   for word, in the `work` skill.
5. **Records.** The term `choice`, the capabilities `work/ask-a-choice` and `work/configure-choices`, and
   the four changed ones that `capabilities.yaml` names. They were written by hand, because the `tcw` that
   would have written them is the code being changed.
6. **Documentation**, listed below.

Every test was seen to fail before its code, except for those named under "Tests that passed at once".

## Evidence for each criterion

| #   | Result | Evidence                                                                                                                                                                                                                                                                                    |
| --- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | met    | `test_with_nothing_configured_the_question_and_tcws_options_are_printed`, for each choice, as text and JSON, against a table written out in the test (`tests/work/test_choice.py`)                                                                                                          |
| 2   | met    | `test_a_projects_options_are_shown_in_place_and_marked`, with the three lists the criterion describes, as text and JSON                                                                                                                                                                     |
| 3   | met    | `test_each_mistake_is_one_problem_that_names_the_key`, 29 cases; `test_what_is_refused_of_the_entry_that_keeps_tcws_options`; `test_an_unknown_choice_is_refused_naming_the_three`; `test_an_instruction_may_name_a_command_in_words`. Each runs `tcw validate` (`tests/test_choice_config.py`) |
| 4   | met    | `test_a_personal_file_may_not_set_it`, `test_the_user_wide_file_may_not_set_it`, `test_a_variable_may_not_set_it`, `test_a_child_does_not_get_its_parents_options`                                                                                                                           |
| 5   | met    | `test_an_item_is_named_in_every_form_path_takes`, with the store in a second repository; `test_ticket_keys_work_while_jira_is_unreachable`, which also checks that Jira was not asked; `test_an_error_prints_nothing_on_standard_output`; `test_a_note_is_one_line`                          |
| 6   | met    | `test_a_choice_that_is_turned_off_prints_no_text`                                                                                                                                                                                                                                           |
| 7   | met    | `tests/test_choice_wording.py`; `test_the_text_ends_with_every_rule_for_the_agent`; `test_what_the_instructions_behind_the_options_keep_to`                                                                                                                                                  |

Also run by hand, in a small project of files made for it: the default and changed options, a choice turned
off, an option with `command`, and `tcw project config --origin`. In this repository, with Jira's variables
unset and the network sent to a closed port, the command found two items by their keys. An unknown key gave
exit code 4, and an unknown project 1. Nothing was written to Jira.

## Breaking the code on purpose

24 changes were made one at a time. 23 made a test fail at once, for the reason expected. Among them: an
option that does not replace TCW's in place, options not marked as the project's own, the key allowed in
personal files, the key passed by a parent, an ID used twice, a note that keeps its line break, an item
named twice, Jira contacted, a choice turned off that still prints, a rule for the agent left out, a default
label named in a skill, and "single quotes" missing.

The other one did not: refusing a text of exactly the greatest length.
`test_a_text_may_be_as_long_as_its_limit` was added, and it now does.

## Tests that passed at once

`test_no_place_states_a_default_options_label` for two of its three places, and
`test_an_unattended_run_asks_only_which_items`, since they say what must not be there. Both were seen
to fail with the forbidden text put in.

## What the plan or spec got wrong

- **Nothing in the spec had to change.**
- **Rule 3, a small addition.** A ticket key is printed with the full identifier after it. An id-path, which
  is only the end of the identifier, is not repeated.
- **Notes with an apostrophe.** The skills tell the agent to leave apostrophes out of a note, because one
  would end the single quotes. The spec does not mention it.
- **The plan** put the guide's section after "Configurable Skills". It stands after "Procedures", and the
  plan now says so. Two tests that list every caller and count every command also had to change.
- **On Python 3.11**, `--json` has to stand after the items or before the choice, because of how
  that version's own argument reader treats a repeated argument. The help says to put it after the items. The review ran it: 3.11.18
  refuses it between the two, with exit code 2, and 3.12, 3.13 and 3.14 accept any place. `tcw work procedure` and
  `tcw work stage prompt` already do the same with `--no-exec`.

## Documentation entries

| Entry                                   | Answer                                                                                                                             |
| --------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `README.md`                             | not fired: neither installing nor what a part is for changed                                                                       |
| `CONTRIBUTING.md`                       | not fired                                                                                                                          |
| `docs/development/documentation.md`     | the new reference section has an owner                                                                                             |
| `docs/guide/jira.md`                    | not fired: no ticket is read or changed                                                                                            |
| `docs/guide/<topic>.md`                 | `configuration.md` (a section "Choices"), `work.md` and `cli.md`                                                                   |
| `docs/release-notes/upcoming/`          | written; it says that an older TCW refuses a project that sets the key                                                             |
| `docs/changelogs/upcoming/`             | written                                                                                                                            |
| `examples/`                             | not fired: no command their READMEs show changed                                                                                   |
| `skills/<component>/SKILL.md`           | `work` with its `commands.md`, `extras-autonomous-work`, `commands-drive-work-to-completion`, `configure`                          |
| `skills/configure/references/`          | `work.md` and `personal.md`                                                                                                        |
| `docs/development/use-cases.md`         | the known gap of UC-3, and S-9                                                                                                     |

## Checks

- `python scripts/run_tests.py -j 8`, on Python 3.14.6: 11839 passed, 201 skipped in 267 s, in 76 parts, 8 at a
  time. Only this round was written after it.
- The new tests and `tests/test_config_keys.py` also pass on Python 3.12: 115 passed.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## Not checked

- Whether an agent runs the command, shows its output and follows its rules. No real model was used. The QA
  plan has a person try all three choices.
- Windows.

## Changed after the first review, 2026-12-23

- The texts say that TCW 4.4.2 and older refuse the key. 4.5.0 is not released yet, and will hold this change.
- The instruction of `here` excepts what a stage gives to someone else, such as a separate reviewer.
- Every place that says to put a note in single quotes also says to leave apostrophes out of it.
- New tests hold the instructions of six options, the rule to follow the option picked, and the advice on
  apostrophes.
