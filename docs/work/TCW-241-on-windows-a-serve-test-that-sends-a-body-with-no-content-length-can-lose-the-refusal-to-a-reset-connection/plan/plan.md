# Plan — On Windows, a serve test that sends a body with no Content-Length can lose the refusal to a reset connection

1. **Reproduce:** a throwaway copy of the test that waits 0.5 s before
   sending the body. It should fail with WinError 10053 every time. Delete it.
2. **Fix the test:** send no body, and assert the answer took under 5 s. The
   docstring says why.
3. **Mutation check:** make the server read one byte before the missing-length
   refusal. The test should time out. Restore the server.
4. **Under load:** the full suite with `-n 10`, and 40 runs of the test in a
   loop alongside it.
5. **Docs:** a changelog entry under `## Internal`. No release note: nothing
   user-facing changes.
