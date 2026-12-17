# Implement round 1

This work was done by hand on `fix/windows-442`, with TCW-235, TCW-236 and
TCW-237.

## What was done

1. **`CONTRIBUTING.md`**: a new `### On Windows` under "Running the tests"
   covers:
   - Git for Windows on `PATH`, and why;
   - the extras in double quotes in Command Prompt;
   - an environment with pip, made with `python -m venv` from Python 3.11 or
     newer, with its programs in `.venv\Scripts\`;
   - `pytest-xdist`, and `pytest -n auto`;
   - about 200 skips, each with its reason, and `pytest -rs` to list them.
2. **`AGENTS.md`** "Working in a git worktree": one sentence after the
   commands gives the `.venv\Scripts\` paths, and the double quotes in
   Command Prompt.
3. **S-12**: the suite line now says `CONTRIBUTING.md` explains how to run
   the suite on Windows.
4. **I followed the note as written** in a fresh clone of the branch, from
   Command Prompt. It failed twice, and each failure fixed the note:
   - **The Python version.** `python -m venv .venv`, then
     `.venv\Scripts\pip install -q -e ".[dev]"`, failed with "File setup.py
     or setup.cfg not found". The `python` on `PATH` here is the Microsoft
     Store's 3.9.6, with pip 21.1.3, and this project needs 3.11. The note
     now says to check `python --version` and to give a newer Python's full
     path. The `py` launcher here knows no Python, so the note does not
     rely on it.
   - **`pytest-xdist`.** With Python 3.12.16 the install exited 0, and the
     environment held `pip.exe`, `pytest.exe` and `tcw.exe`. But
     `.venv\Scripts\pytest -n auto` failed with "unrecognized arguments:
     -n". The dev extras leave `pytest-xdist` out, so the note now says to
     install it.
   - **The run.** After `pip install pytest-xdist`,
     `.venv\Scripts\pytest -n auto` ran: 10002 passed, 196 skipped and 3
     failed, in 8 minutes 36 seconds. Two of the failures were guards that
     TCW-236 and TCW-237 had tripped, both since fixed. The third was a race
     in a serve test, filed as TCW-241.

## Tests

Run just now, on Windows 11, at 068af96e:
`pytest -n 10 -q -p no:cacheprovider` gave **10006 passed, 196 skipped, 0
failed**. `npx prettier@3.10.2 --check CONTRIBUTING.md AGENTS.md`: clean.

## What the plan or spec got wrong

- **Problem 5's "pytest-xdist is already a dev dependency" was wrong.**
  `pyproject.toml`'s `dev` is `["pytest", "jsonschema", "setuptools>=61"]`.
  The environment used at spec time had `pytest-xdist` installed separately.
- **The spec named no Python version.** On a Windows machine, the `python`
  on `PATH` can be too old to install the project.
- **"About 196 skips"** is written as "about 200", so the note does not
  date as tests are added.

## Records changed

None: `capabilities.yaml` is empty.

## Rejections answered

None: this is round 1.

## Autonomous decisions

- **The note says to install `pytest-xdist`**, rather than adding it to the
  dev extras. Adding it is a dependency change, and the spec's non-goals rule
  out any change to code or tests. Not consulted: the spec settles it.
