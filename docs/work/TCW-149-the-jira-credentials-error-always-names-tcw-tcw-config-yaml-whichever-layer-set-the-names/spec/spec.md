# Spec — Name the place that set the Jira credentials' variable names

## Capability changes

None: no record describes these words.

## Problem

A request to Jira with a credential missing stops with "Export them, or correct work.jira.credentials in .tcw/tcw-config.yaml" (`_request`, `tcw/work/jira/client.py:189`). The names of the two variables can come from five places: the project's shared file, its personal file, the user-wide file, an override variable, or a parent project's file (`LAYERS`, `tcw/config.py`). In a TCW 3.x project, which `tcw migrate` reads, they are in the root `tcw-config.yaml`. Whoever follows the message then edits a file that does not decide the name, and nothing changes.

## Goals

- The message names the file or the variable that set each name that has no value.
- A project that sets both in its shared file sees the message it sees today.

## Non-goals

- The message for credentials Jira rejects. It names no file.

## Design

`JiraConfig` gets `credentials_from`, a mapping from `email-env` and `token-env` to a text that says where the name was set. It does not take part in comparison. `load_config` fills it from the origins the configuration already records, with `shown_in` for a file, so one inside the project is relative to it and one outside is whole. `tcw migrate` fills it from `JiraLayers.file_of`.

The client writes, for the names that are missing: one place for both, "correct work.jira.credentials in <file>"; otherwise one part for each key, "work.jira.credentials.token-env in <file>". A name set by an override variable is "correct <VARIABLE> (which sets work.jira.credentials.email-env)". With nothing filled in, the text is today's.

## Abstraction litmus test

No new operation. The Jira client is given one more text with its settings; it reads no file.

## Use cases

- **UC-5 (a Jira project), S-3 (the backend) and S-5 (personal configuration):** the cases the message is wrong in today.
- **UC-4:** a child project whose parent's file holds `work.jira` is told the parent's file.

## Acceptance criteria

1. Names set in the project's shared file: the message is unchanged.
2. A name set in the personal file, in the user-wide file or by an override variable: the message names that file or variable.
3. Names set in a parent project's file: the message names that file with its whole path.
4. Two names set in two places, both without a value: each key is named with its place.
5. `tcw migrate` of a 3.x project names `tcw-config.yaml`, or the 3.x personal file when that set it.

## Risks

The message is quoted by tests and the Jira guide; both keep today's text for the ordinary case.
