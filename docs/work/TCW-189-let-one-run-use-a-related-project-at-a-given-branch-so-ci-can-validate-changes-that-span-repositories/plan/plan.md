# Plan: a branch for one run of tcw project provision

Implements `../spec/spec.md`, in the branch `auto/next`.

## Step 1: Tests

`tests/test_provision_branch.py`: criteria 1 to 11, against repositories in a temporary folder.

## Step 2: The options

`tcw/project_cli.py`: the two options; `tcw/cli.py`, `_cmd_provision` and `run_provision`: the usage errors, and the refusal of a project that is here before any store is fetched.

## Step 3: Which branch

`tcw/provision.py`: after the round is grouped, one branch for each clone, asked of the repository; `_line`, `_group_round`, `_fetch` use it.

## Documentation Sync

- `docs/guide/multi-repo.md` [Guide-Topic-Change], with a CI example.
- `skills/configure/references/projects.md` and `skills/setup/references/project.md` [Skill-Driven-Component].
- The capability record.
- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/` [Any-Code-Change], one file each named by the item's folder.

## Verification

The scenarios of the QA plan by hand on macOS, the whole suite as CI runs it, and the same scenarios on the Windows computer.
