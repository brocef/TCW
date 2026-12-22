# Spec — Warn about a configuration key TCW does not know

## Capability changes

Changed: `cli/validate-a-project`.

## Problem

In a copy of an example project, `taxonmy:` with a `path:` under it, added to `.tcw/tcw-config.yaml`, gives `0 errors, 0 warnings` from `tcw validate` (run on 2026-12-22). The store is then read from its built-in place, and nothing says that the key was ignored. Keys under `work:` are checked (`tcw/work/config.py:502`). `docs/development/use-cases.md` lists the gap under S-9, and with it the keys under `taxonomy:` and `capabilities:`.

## Goals

- `tcw validate` warns about a key TCW does not know, at the top level and directly under `taxonomy:` and `capabilities:`. Brian decided on 2026-12-22 that it is a warning, and from `tcw validate` only. The two sections are added here because the gap is recorded as one and the check is the same.

## Non-goals

- An error, or a word from any other command: a file written for a newer TCW must go on working.
- `user:` and what is below `repository` and `procedures`, which have checks of their own or are read whole.
- Keys under `work:`, which stay errors.

## Design

1. `tcw validate` warns for each key of `.tcw/tcw-config.yaml` that `known_keys()` (`tcw/config_keys.py`) does not hold: `<key>: TCW does not know this key, so it is ignored; the known ones are …`. The finding names the file. The personal file and the user-wide file need no such check: what they may set is a fixed list, and anything else in them is already an error (`_allowed`, `tcw/config.py:611`).
2. A key that breaks the naming rule is already an error and gets no second finding.
3. A key TCW removed and refuses (`projects`, `connected-projects`, and `extends` under the two sections) keeps its own error, and gets no warning.
4. A key one edit away from a known one is named: `did you mean 'taxonomy'?`.

## Abstraction litmus test

No new operation. The configuration is the repository's, and both kinds of backend read it as a file.

## Use cases

S-9 (projects on different versions of TCW): a key a newer TCW added gives a warning under an older one, not a stop. UC-1 to UC-8 alike: only a mistyped key is reported. The gap recorded under S-9 is removed.

## Acceptance criteria

1. `taxonmy:` in the shared file: one warning naming the file, the key and `taxonomy`; exit code 0.
2. The same key in the personal file is still the error it is today, and is said once.
3. `taxonomy.pth` is reported; `taxonomy.path` is not.
4. Every key of `known_keys()` and `tcw-version` gives no warning.
5. A key against the naming rule, or a removed one, gives its error and no warning.
6. `tcw work list` prints nothing about the key.

### Coverage

| #   | 1 the check | 2 naming rule | 3 removed keys | 4 the suggestion |
| --- | ----------- | ------------- | -------------- | ---------------- |
| 1   | `test_an_unknown_key_is_a_warning` | n/a (a valid name) | n/a (never a key) | the same test |
| 2   | `test_the_personal_file_keeps_its_error` | n/a | n/a | n/a |
| 3   | `test_a_key_of_a_section` | n/a | n/a | the same test |
| 4   | `test_every_known_key_is_silent` | n/a | n/a | n/a |
| 5   | n/a | `test_a_key_with_an_error_gets_no_warning` | the same test | n/a |
| 6   | `test_no_other_command_says_it` | n/a | n/a | n/a |

## Risks

A project that keeps a key of its own in the file, for a tool of its own, gets a warning on each run. The exit code does not change.
