# Plan — Say in CONTRIBUTING.md how to run the test suite on Windows

## Steps

1. **The note.**
   - **Changes** `CONTRIBUTING.md`: add `### On Windows` at the end of
     "Running the tests", with the five bullets of spec Design 1.
   - **Done when:** each of spec Problem 1-6 is stated, and
     `tests/test_documentation_layout.py` and the link and heading checks
     pass.
2. **The worktree note.**
   - **Changes** `AGENTS.md` "Working in a git worktree": one sentence
     after the commands, as spec Design 2.
   - **Done when:** the same checks pass.
3. **Follow the note as written** on this machine:
   - make a new environment with `python -m venv` in a scratch clone;
   - install with the cmd line given;
   - run the suite with the `pytest` line given.

   **Done when:** the install succeeds and the run has 0 failures. Record
   the commands and the result in the round.

## Documentation Sync

- `CONTRIBUTING.md` **[Contributor-Workflow-Change]**: this item's own
  change.
- `docs/development/use-cases.md` **[Project-Setup-Change]**: S-12's gap on
  the suite gains "CONTRIBUTING says how to run it on Windows".
- No changelog or release note: nothing in TCW changes ("Any-Code-Change"
  and "Public-API" do not fire).

## Verification

Step 3 is itself the check the tests cannot make.
