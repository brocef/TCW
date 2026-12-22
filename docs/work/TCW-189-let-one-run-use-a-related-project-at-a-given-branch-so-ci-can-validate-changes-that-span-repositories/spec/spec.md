# Spec — Fetch a related project at a branch chosen for one run

## Capability changes

Changed: `cli/fetch-a-project-that-is-not-on-this-machine`.

## Problem

A child project's change that needs an unmerged change of its parent cannot be validated in CI. `tcw project provision` clones the parent at the branch its manifest entry names (`tcw/provision.py`, `_fetch`), which is usually the main one. To use another, a job has to check the parent out itself and set `TCW_PROJECT_<ID>`, or write a personal manifest, once for each related project.

## Goals

- One command fetches the related projects, each at a branch given on the command line.
- One CI step serves both kinds of pull request: "the branch of the same name where the related repository has one, otherwise the manifest's".

## Non-goals

- A variable or a global option that makes other commands fetch. `tcw project provision` is the one command that contacts another repository on purpose; `tcw validate` or `tcw work list` must not start to.
- Switching a clone that is already there. TCW never changes the state of a repository, and somebody may be working in it.
- The stores a project keeps in a repository of their own (`<axis>.repository.ref`). They are fetched as before.
- Tags and commits. The options name branches.

## Design

1. `tcw project provision --branch <id>=<branch>`, repeatable: project `<id>` is cloned at `<branch>` in place of the branch its manifest entry names. The address and the folder still come from the entry. When the repository has no such branch, that project is refused and nothing is cloned for it.
2. `--try-branch <branch>`: every project this run fetches is cloned at `<branch>` when its repository has a branch of that name, and at the manifest's otherwise. A repository that cannot be reached is a failure, never "it has none". An empty value counts as not given, since a CI variable such as GitHub's `GITHUB_HEAD_REF` is empty outside a pull request.
3. `--branch` wins over `--try-branch` for the project it names.
4. The clone is made without writing any file. Whether the repository has the branch is then read from the clone, which holds every branch, and the files of the branch that is used are written once, before the clone is put in its place. The remote's name comes from the clone's own settings, and the branch or tag of the manifest is looked up in the same way, so that one that is gone stops nothing when the branch asked for exists. So the repository is contacted once, as for any clone, and with the same settings of git. For `--try-branch` the line before the clone gives the condition, and the line after it the branch. (The first two versions asked with `git ls-remote` beforehand. The reviews of 2026-12-22 showed that git reads other settings then than for a clone, which could ask the wrong repository or send it a token.)
5. Projects that share one clone share its branch. A `--branch` for one of them is the branch of the clone; two that differ refuse them all, naming both options.
6. A project named by `--branch` that is on this machine when the run starts is refused with exit code 1, before anything is fetched, stores included: `'<id>' is already on this machine at <folder>, and TCW does not switch it; switch it with git, or remove it and run this again`. Going on would validate against the wrong branch without a word, which is the fault being fixed. `--try-branch` passes such a project over with one line.
7. A project named by `--branch` that the run never came to is a failure at the end, naming it.
8. Usage errors (exit code 2): no `=`, an ID that is no project ID, an empty branch in `--branch`, a branch that starts with `-`, the same ID twice with different branches, and either option together with `--component`, which fetches no project.
9. `--dry-run` contacts nothing, so for `--try-branch` its line says `at <branch> if the repository has it, else at <the manifest's>`. A project named by `--branch` that is not among those to fetch gets a line that says so.

## Abstraction litmus test

No operation of the model or of the backend interface. Fetching a project is deployment: it is about this machine, and stays where `tcw project provision` is.

## Use cases

- S-6 and UC-4: the case asked for, a CI job with one repository of several.
- UC-6: the same command as today, with a choice of branch.
- UC-3: several projects in one repository share a clone (5).
- S-4: a checkout that is there is never changed (6).
- S-8: a repository that cannot be reached stops that project only, as today (2).
- S-12: only `git` is used, as today.
- S-11: nothing changes the state of a repository that exists.

## Acceptance criteria

1. With `--branch lib=feat/x`, `lib` is cloned at `feat/x`, and `tcw validate` in the child resolves a term that only that branch has. Without it, the term is an error.
2. `--branch lib=nosuch` exits 1, names the branch and the repository, and leaves no folder behind.
3. `--try-branch feat/x` with two parents, one of which has it: that one at `feat/x`, the other at its manifest's branch, exit code 0.
4. `--try-branch ''` does what the command does without it.
5. A repository that cannot be reached, with `--try-branch`: exit code 1, and no clone of the manifest's branch.
6. A project already here: `--branch` exits 1, no store and no project is fetched, and the message gives its folder; `--try-branch` says a line and goes on.
7. Two projects in one repository: `--branch` for one serves both; two different ones refuse both and name both options.
8. A project named by one that is fetched first, two rounds down, gets its `--branch`.
9. `--branch` for a project nothing names exits 1.
10. Each usage error of 8 exits 2 before anything is contacted.
11. `--dry-run` contacts no repository, and its line gives the condition.

### Coverage

All in `tests/test_provision_branch.py`.

| #   | rule | test |
| --- | ---- | ---- |
| 1   | 1, 4 | `test_a_branch_for_one_project` |
| 2   | 1, 4 | `test_a_branch_the_repository_has_not` |
| 3   | 2, 4 | `test_a_branch_where_there_is_one` |
| 4   | 2    | `test_an_empty_branch_to_try_is_none` |
| 5   | 2    | `test_a_repository_that_cannot_be_reached` |
| 6   | 6    | `test_a_project_that_is_here_is_not_switched` |
| 7   | 3, 5 | `test_projects_that_share_a_clone` |
| 8   | 7    | `test_a_project_found_on_the_way` |
| 9   | 7    | `test_a_project_the_run_never_met` |
| 10  | 8    | `test_usage_errors` |
| 11  | 9    | `test_a_dry_run_asks_nobody` |

## Risks

- A CI workspace that is kept between runs has the clone of the last run, and `--branch` then refuses. The message says what to do. A stale clone that is used silently would be worse.
- `--try-branch` takes any branch of that name. A name such as `fix` in an unrelated repository is a coincidence nobody can tell from intent; the line for each clone shows what was used.

## Notes

An advisor (a separate read-only agent) agreed with a choice on `provision` over a variable, and found rules 5, 6 (before the stores) and 7. Codex gave no answer: its usage limit was reached.
