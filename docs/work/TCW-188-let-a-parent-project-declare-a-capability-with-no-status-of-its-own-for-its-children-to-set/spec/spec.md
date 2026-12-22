# Spec — A capability status for "each project that inherits it sets its own"

## Capability changes

Changed: `capabilities/set-a-capabilitys-status`, `capabilities/add-a-capability`, `capabilities/validate-capabilities`. Changed term: `capability/status`.

## Problem

A capability has one of five statuses (`CAP_STATUSES`, `tcw/store/base.py:1342`), and a record without one is an error. A parent project that declares a capability only its children deliver has to pick one. The convention is `Missing`, and then

- the parent's own list reads as if the parent should build it;
- a child that forgot to set a status inherits `Missing`, which looks like a choice. `tcw validate` in that child says nothing: its checks visit only the project's own records (`tcw/store/fs.py:3821`), and it has none there.

## Goals

- A parent can say "declared here, each project that inherits it sets its own".
- A project that has not set its own is told so by `tcw validate`.

## Non-goals

- Refusing the status in a project that has no children. The issue asks for that, and TCW cannot know it: a parent never has to name its children (`docs/guide/multi-repo.md`, "A parent never has to name its children"), so a library that others read would be refused for no fault.
- A report in the parent about its children. Whether they have done it is theirs to answer, the parent often cannot correct it, and a child that is not on this machine would be missed. `tcw capabilities show <path> --scope down` shows each listed child's status.
- Making the warning an error. `tcw validate` exits 0 on warnings today.

## Design

1. A sixth status, `Delegated`. `Unset` would read as no status at all, which is an error, and `Abstract` is a programmers' word.
2. Everything that takes or shows a status takes it: `add`, `set`, `list --status`, the web app's form.
3. `tcw validate` warns, for each capability whose status in this project is `Delegated` and is set by another project: `its status is Delegated by '<project>', and this project has not set its own; set one with tcw capabilities set <path> --status <status>, or write Delegated here to leave it to the projects that inherit from this one`. It is asked of everything the project sees, not only of its own records. A record that only clears the status with `null` has not set one.
4. A project in the middle that passes the choice on writes `Delegated` itself. It gets no warning, and the projects below it are told that the choice comes from it.
5. `Gaps` and `Blocked by` say what is wrong with a delivery, and nothing is delivered here. A record that is `Delegated` and has one of them, its own or an inherited one, is an error that names the field and says how to clear it. `add` refuses it, as it refuses a `Partial` without `Gaps`; `set` leaves it to `validate`, as it does there.
6. `drift` and the check on completing a work item need no change: `drift` lists an inherited capability until the project rules on it, and writing `Delegated` is a ruling. Only `Missing` stops a new capability at completion (`tcw/work/gates.py:342`).

## Abstraction litmus test

No new operation. A status is a value in a record, and the warning reads the combined records, which every store gives.

## Use cases

- UC-2 and UC-7, a library others read: it can use the status without naming who reads it.
- UC-3 and UC-4, a family of projects: the case asked for.
- UC-6, a parent that is not on this machine: what is inherited cannot be read, so nothing is said, and `validate` already says what it could not check.
- S-9: a TCW older than this one reports `Delegated` as an invalid status. The release note says to upgrade every project of the family first.
- UC-1 alone has no use for it.

## Acceptance criteria

1. `tcw capabilities add` and `set` take `--status Delegated`; `list --status Delegated` keeps those records.
2. A child with no record of its own there, and one whose record sets no status, each get one warning from `tcw validate`, which exits 0. The parent gets none.
3. After `set --status Supported` in the child the warning is gone.
4. Three levels: the middle project writes `Delegated`. It gets no warning; the lowest gets one that names the middle one.
5. `Delegated` with `Gaps` is an error in `validate`, also when `Gaps` is inherited, and is refused by `add` with exit code 2.
6. `tcw capabilities drift` in the child lists the capability until it has a status there.
7. The check of one capability, which the web app runs after a save, gives the same warning for an inherited one.
8. The web app's status field offers `Delegated`.

### Coverage

All in `tests/test_delegated_status.py` unless named.

| #   | 1, 2 the value | 3 the warning | 4 the middle | 5 fields | 6 drift |
| --- | -------------- | ------------- | ------------ | -------- | ------- |
| 1   | `test_the_status_is_taken_and_filtered` | n/a | n/a | n/a | n/a |
| 2   | n/a | `test_a_project_that_set_none_is_told` | n/a | n/a | n/a |
| 3   | n/a | the same test | n/a | n/a | n/a |
| 4   | n/a | n/a | `test_a_project_in_the_middle_passes_it_on` | n/a | n/a |
| 5   | n/a | n/a | n/a | `test_gaps_and_blockers_do_not_belong` | n/a |
| 6   | n/a | n/a | n/a | n/a | `test_drift_lists_it_until_ruled_on` |
| 7   | n/a | `test_one_capability_by_name` | n/a | n/a | n/a |
| 8   | `test_the_form_offers_every_status` in `tests/serve/test_scope.py` | n/a | n/a | n/a | n/a |

## Risks

A family that turns many `Missing` records into `Delegated` gets one warning per capability and child. That is the list the reporter asked for.

## Notes

An advisor (a separate read-only agent) agreed with the name, with 5 and with both of the first two non-goals, and found that the check visits only the project's own records. Codex gave no answer: its usage limit was reached.
