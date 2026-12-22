# Spec — Let a project that keeps its work in files hold Jira settings for its children

## Capability changes

Changed: `cli/inherit-configuration-from-parents` and `work/keep-work-items-in-jira`.

## Problem

`docs/guide/jira.md`, "Settings a parent passes down", recommends keeping one site, one set of credential names and one pair of field names in a shared parent. A parent that keeps its own work in files cannot: `work.jira` without `backend: jira` is an error (`tcw/work/config.py:513`), `tcw validate` fails, and `tcw work list` in the parent exits 1 (run on 2026-12-22). `work.backend` is never inherited, so the parent would have to move its own work to Jira to share the settings.

## Goals

- A project may hold `work.jira` for the projects that inherit from it, whatever its own backend is. Brian decided on 2026-12-22 that this is no error.

## Non-goals

- Inheriting `work.backend` or the stages.
- Stage keys that belong to Jira (`work.stages.<stage>.status`) in a project that keeps its work in files. They never cross a parent link, so they are still a mistake there.

## Design

1. With the filesystem backend, `work.jira` is not used by the project and is no finding, whether or not the project lists children: a parent does not always know who inherits from it.
2. What is wrong with it whoever reads it, an unknown key or a value that cannot be, is still an error in the project that wrote it, since that is where it can be corrected. A key that is missing is not: a child may set it. (The first version checked only the names of keys; the review of 2026-12-22 showed that a wrong value then failed nobody's validation, while every work command of the child failed.)
3. Somebody who meant to use Jira and forgot `backend: jira` is still told: each stage's `status` is an error that names `backend: jira`.
4. A child reads the settings as it does today.

## Abstraction litmus test

No new operation. Which backend a project uses, and what it passes down, are configuration.

## Use cases

UC-4 and UC-5 (a planning workspace, and a Jira project shared by several projects): a workspace that keeps its plans in files can hold the settings once. UC-2: a library that others read can too. UC-1: a single project sees no difference.

## Acceptance criteria

1. A parent with files and a `work.jira` holding `site` and `credentials` passes `tcw validate`, and `tcw work list` works in it.
2. A child of it with `backend: jira` gets both values.
3. `work.jira.sight`, and a `site` of `5`, in that parent are errors in the parent. A missing `project` is not.
4. A project with a `status` on a stage and no `backend: jira` is still refused.
5. `tcw migrate` still plans such a file without a blocker, unless a stage holds a `status`.

### Coverage

| #   | 1 no finding | 2 mistakes below it | 3 the forgotten backend | 4 the child |
| --- | ------------ | ------------------- | ----------------------- | ----------- |
| 1   | `test_a_parent_with_files_may_hold_jira_settings` | n/a | n/a | n/a |
| 2   | n/a | n/a | n/a | the same test |
| 3   | n/a | `test_a_mistake_in_settings_for_children_is_the_parents` | n/a | n/a |
| 4   | n/a | n/a | `test_b3_a_planned_configuration_4_0_refuses` | n/a |

## Risks

A project with a `work.jira` it does not use, and no `status` on any stage, hears nothing. It works from files, as its configuration says.
