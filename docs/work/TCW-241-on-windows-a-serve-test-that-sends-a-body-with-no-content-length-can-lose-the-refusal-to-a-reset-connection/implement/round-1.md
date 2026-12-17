# Implement round 1

By hand on `fix/TCW-241`, branched from main at 960f2e7e (v4.4.2). Only a test
changes.

## What was done

1. **Reproduced.** A throwaway copy of the test waited 0.5 s between the
   headers and the body. It failed with `ConnectionAbortedError: [WinError
   10053]` in 3 of 3 runs, so the body arriving after the server has refused
   and closed is the cause. The copy was deleted.
2. **The test** (`tests/serve/test_security.py`,
   `test_a_write_with_no_content_length_is_refused_and_writes_nothing`):
   - sends the headers and no body;
   - asserts the answer came in under 5 s;
   - says in its docstring why no body is sent.
3. **Mutation check.** With the server reading one byte before its
   missing-length refusal (`tcw/serve/server.py:382`), the test failed with
   `TimeoutError` after 10.5 s. The server was restored, and `git diff tcw` is
   empty.
4. **Docs:** a changelog entry under `## Internal`. There is no release note:
   nothing a user sees changes.

## Tests

Run just now on Windows 11 at this commit:
- `pytest -n 10 -q -p no:cacheprovider` gave **10051 passed, 196 skipped, 0
  failed**.
- Alongside it, the test ran 40 times in a loop, with the suite still running
  when the loop ended: **40 of 40 passed**.

## What the plan or spec got wrong

Nothing.

## Records changed

None.

## Rejections answered

None; this is the first round.

## Autonomous decisions

- **The test changes, not the server**, as the ticket proposed. The server's
  refusal without reading is right: with no length, nothing bounds the read.
  Reading for a short time before closing would affect every refused write,
  for a client no browser is.
- **The 5 s bound is added** on top of the client's 10 s timeout, so the
  "does not wait" claim fails with its own message rather than as a socket
  timeout.
