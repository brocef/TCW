# Spec — Say what is mistyped in an identifier, and do not advise renaming a folder

## Capability changes

None: no record describes these words.

## Problem

`Demo.work/x` and `demo.wrok/x` are full identifiers with one part mistyped. `_typed_full_id` (`tcw/ids.py`) refuses them with the right reason, and then adds that an id-path holds no '.', the rule for its parts, and "no command can be given a folder whose name breaks that rule: rename it by hand". That advice is for a folder on disk whose name holds a `.`, which no command can be given. Here there is no such folder.

## Goals

- For an identifier with a mistyped project or namespace, the message says which part is wrong and by what rule, and nothing else.

## Non-goals

- Suggesting the nearest right spelling.
- `tcw://` addresses, which already say only that (`_address_rename`).

## Design

When one of the two parts before the `/` is right, a valid project ID or one of the three namespaces, the text is a full identifier with the other part mistyped, and the reason stands alone. When neither is right, as in `Has.dot/x`, it may be the name of a folder, and the advice stays. So it does for a text with no `/`, such as `has.dot`, and for an id-path whose own part breaks the rule.

A folder named `has.dot` that holds records can be typed as `has.dot/x`, whose first part is a valid project ID. It no longer gets the advice from these commands. `tcw validate` reports such a folder with it.

## Abstraction litmus test

No new operation, and none changes what it does.

## Use cases

- **S-1 and S-6:** a person, or an agent alone, who mistypes an identifier gets one reason to act on.
- Others: none. Only words change.

## Acceptance criteria

1. `Demo.work/x`, `local.work/x`, `demo.wrok/x`, `demo.Work/x` and `demo.path/x` are refused with exit 2, naming the part and its rule, and without "rename".
2. `Has.dot/x`, `has.dot`, `cli/has.dot` and `demo.capabilities/cli/has.dot` are refused with the advice, as before.
3. `tcw validate` still gives the advice for a folder named `has.dot`.

## Risks

- The case in the Design: one hint less for a folder that `tcw validate` reports.
