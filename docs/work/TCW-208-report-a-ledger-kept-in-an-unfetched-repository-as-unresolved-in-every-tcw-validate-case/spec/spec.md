# Spec — Report a ledger kept in an unfetched repository as unresolved in every tcw validate case

## Capability changes

Changed: `tcw.capabilities/cli/validate-a-project`.

## Problem

`tcw validate` reports what is not on this machine as `unresolved`, which does not fail the run, so that a fresh clone in CI can pass it (UC-6, S-4). TCW-147 did this for an entry of an item's `capabilities.yaml`. Two cases still fail a fresh clone:

1. A parent that is here, and whose capabilities ledger is in a repository not fetched here. The entry's answer is an `InheritedUnavailable` with the reason `store`, which `_unchecked_from` (`tcw/work/gates.py`) counts as something wrong on this machine, whatever the store's own error was.
2. The project's own store, declared in a repository not fetched here. `_run_check` (`tcw/validate.py`) and its counterpart for the work store report every `ValueError` as an `error`, and `StoreNotProvisioned` is one.

## Goals

- Both are `unresolved`, with the command that fetches the store.
- A store that is here and cannot be read stays an error.

## Non-goals

- What any other command does without the store: each still stops and says what to run.

## Design

**D1. The question the request leaves open.** Both cases are "not on this machine". `StoreNotProvisioned` says of itself that nothing is wrong with the configuration and that the store has not been obtained here yet, and a project's own store that is located through another project's path, and is not here, is `unresolved` already. The alternative, an error because the project cannot be checked without its own ledger, would make every fresh clone fail until each store is fetched, which is what UC-6 rules out. The finding still says what was not checked.

**D2.** `InheritedUnavailable` gets a property-like field `absent`: true when the reason is `missing`, or when it is `store` and the store's own error is `StoreNotProvisioned`. `registry.unavailable` takes the error in place of its text, so the message is unchanged. `_unchecked_from` asks `absent`.

**D3.** `tcw validate` reports `StoreNotProvisioned` of one of the project's own stores as `unresolved`, for all three axes. Every other failure to open a store stays an error, with a `path` that names a file among them (since 4.0 any folder can be a store): a project with both problems has one error and one `unresolved` finding.

**D4.** The records gate is unchanged: what could not be checked still stops the move.

## Abstraction litmus test

"Declared, and not available here" is a state any store reaches, as `StoreNotProvisioned` says: a tracker without credentials is the same case.

## Use cases

- **UC-6, S-4:** a fresh clone passes `tcw validate` before any store is fetched, with one line for each store.
- **UC-4:** a member repository whose stores are kept in the planning repository.
- **S-6:** a CI job that forgot to fetch a store now passes. The `unresolved` line and the closing count say that it was not checked.

## Acceptance criteria

1. An entry owned by a parent that is here, whose ledger is in an unfetched repository, is `unresolved`, and so is one whose owner inherits from such a parent. The run exits 0.
2. The same parent with a ledger that is here and cannot be read: the entry is an error, exit 1.
3. A project whose own taxonomy, capabilities or work store is in an unfetched repository: one `unresolved` finding that names `tcw project provision`, and exit 0.
4. With a `path` that names a file and an unfetched repository as well: one error for the path, one `unresolved`, exit 1.
5. A malformed `repository` is still an error.
6. `tcw work advance` past the records gate is still refused in case 1.

## Risks

- Scripts that relied on exit 1 to notice an unfetched store. The release note says so.
