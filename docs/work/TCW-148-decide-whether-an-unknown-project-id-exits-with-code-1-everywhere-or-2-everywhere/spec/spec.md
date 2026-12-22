# Spec — One exit code for a project ID that nothing has

## Capability changes

Changed: `cli/choose-which-projects-a-list-or-show-command-covers`.

## Problem

A project ID that no project has gives exit code 1 in `tcw work show nosuch.work/x`, `tcw -C tcw://nosuch.path/ work list`, `tcw project path nosuch`, `tcw project provision nosuch` and `tcw work new --blocked-by nosuch.work/x`, and exit code 2 in `tcw work list --project nosuch` and the other commands with `--project` (all run on 2026-12-22). The table of exit codes in `docs/guide/cli.md` gives "an unknown project ID" as an example of 1. The 2 comes from `cover` in `tcw/scope.py`, which raises `UsageError` for every project a scope does not cover, whether or not the project exists.

## Goals

- An ID that no project has gives 1 everywhere, as Brian decided on 2026-12-22.

## Non-goals

- A project that exists and that the scope does not cover: the command was asked for something that cannot be asked, and stays 2.
- A value that is not a project ID at all, such as `Bad_Id`: stays 2.
- The wording of the messages.
- `tcw work show nosuch.work/x --project other`: the two name different projects, which is a mistake in the command whether or not either exists, and nothing is looked up. It stays 2.
- A write that names an object of another project, such as `tcw capabilities set nosuch.capabilities/x`: a command changes only its own project's objects, so it is refused with 3 before any project is looked for.

## Design

1. `cover` raises `UnknownProject` (code 1) instead of `UsageError` when the lookup says no project has the ID. The message is the same.
2. `tcw serve` keeps answering 400 with code `usage` for such a `?project=`, since a web address has no exit code.

## Abstraction litmus test

No new operation. Finding a project from its ID is the project registry's, and is unchanged.

## Use cases

UC-3, UC-4 and S-6 (a family of projects, scripts that read exit codes): one code to test for. The others have no `--project` in use, or do not mistype it.

## Acceptance criteria

1. `--project nosuch` exits 1 on `list`, `show` and `search` of each axis that has them, with the message of today.
2. `--project <a project outside the scope>` exits 2, and so does `--project Bad_Id`.
3. `/api/work?scope=down&project=nosuch` answers 400 `usage` with the same message.
4. The guide's table and the paragraph on `--project` say so.

### Coverage

| #   | 1 `cover` | 2 the web app |
| --- | --------- | ------------- |
| 1   | `test_a_project_id_no_project_has_says_so` | n/a (`tcw/serve/records.py:65`, the CLI does not pass there) |
| 2   | `test_the_exit_code_of_a_project_not_covered` | n/a, as above |
| 3   | n/a (`tcw/serve/records.py:74` catches it) | `test_a_project_no_scope_covers_is_refused_with_the_clis_message` |

## Risks

A script that tests for exactly 2 to find a mistyped `--project` stops seeing it. The release note says so.
