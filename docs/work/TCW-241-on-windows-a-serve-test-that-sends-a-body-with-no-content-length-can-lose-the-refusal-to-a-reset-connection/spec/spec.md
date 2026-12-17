# Spec — On Windows, a serve test that sends a body with no Content-Length can lose the refusal to a reset connection

## Capability changes

None.

## Reproduction

`tests/serve/test_security.py::test_a_write_with_no_content_length_is_refused_and_writes_nothing`
failed once on Windows, in a full `pytest -n` run, with
`ConnectionAbortedError: [WinError 10053]` while the client read the answer.

Made deterministic on Windows 11, from a copy of the test that waits 0.5 s
between the headers and the body: 3 of 3 runs failed with that error.

## Problem

The test sends the headers of a `POST /api/work` with no `Content-Length`, and
then a body. The server refuses with 400 without reading the body, as it
should: with no length, nothing bounds the read (`_drop_unread_body` in
`tcw/serve/server.py`).

When the body reaches the server after it has answered and closed, Windows
resets the connection. The client then loses the 400 before reading it.
Under load, scheduling delays produce that order by chance. On macOS and Linux
the answer is still read.

The server is right. The test sends something no real client sends: `fetch`
always sends a length.

## Goals

- The test passes on Windows every time, under load.
- It still proves that the refusal does not wait for a body, and that nothing
  is created.

## Non-goals

- Changing the server. Reading for a short time before closing would touch
  every refused write, for a client no browser is.

## Design

The test sends the headers and no body.
- A server that waited for a body would never answer, and the client would
  time out after its 10 s, so the test would fail.
- The test also asserts that the answer took under 5 s, which states the "does
  not wait" claim outright.

## Abstraction litmus test

No store operation is added or changed: this is a test.

## Use cases

None. `tcw serve` behaves the same in every setup; this changes one test of it.

## Acceptance criteria

1. The test sends no body, and passes on Windows.
2. With the server changed to wait for a body before refusing (a mutation),
   the test fails.
3. The test passes 40 times in a row on Windows while the full suite runs
   alongside it.
4. A changelog entry under `## Internal` records the change.

## Risks

None to users: no code under `tcw/` changes.
