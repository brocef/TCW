# Contributing to TCW

This document is for working on TCW itself. Using TCW is described in the
[README](README.md).

## Setting up

```sh
git clone https://github.com/brocef/TCW.git
cd TCW
pip install -e '.[dev]'     # or: scripts/remote_session_setup.sh --force
```

`scripts/remote_session_setup.sh` installs this checkout with its development
dependencies and installs the `tcw` plugin from the checkout. In a Claude Code
remote session it runs by itself: `.claude/settings.json` wires it to
`SessionStart`, and also enables the `tcw` plugin for this repository. It is safe
to run repeatedly and prints only when something failed. It is contributor
tooling, not the install path for users (that is `scripts/session_bootstrap.sh`,
which installs the released `tcw-cli`).

TCW does not create git worktrees. If you make one with `git worktree add`, the
editable install still runs the primary checkout's code, not the worktree's. How
to give the worktree its own environment is in
[`AGENTS.md`](AGENTS.md#working-in-a-git-worktree).

## Running the tests

```sh
python scripts/run_tests.py    # the whole Python suite; what CI runs (.github/workflows/test.yml)
pytest tests/test_ids.py       # one file, or whatever you name
python scripts/test_mod.py     # the plugin's code that runs inside Claude Code; needs `claude`, but no login
pnpm typecheck                 # formatting check, then TypeScript
pnpm lint                      # ESLint over the web app
pnpm test                      # web app unit tests
pnpm test:e2e                  # Playwright end-to-end tests of the web app
pnpm build                     # rebuild the committed web assets
pnpm prettify                  # format source and documentation
pnpm prettify:check            # check formatting without changing files
```

`scripts/run_tests.py` runs `pytest` on several test files at a time, at most
eight unless you say otherwise (`-j 4`), and takes a few minutes. Bare `pytest`
runs the same tests one after another, which takes much longer. The script
fails when a test that was collected reports no result, prints the whole output
of each process that fails, and keeps that run's temporary folder.

The `pnpm` commands need Node.js 22.12 or newer and `pnpm install` first. Running
`tcw serve` needs neither. Python
tests build their own throwaway git repositories and never read this
repository's board.

### Building the web app's client

The client's source is in `web/client/`. The built files are committed under
`tcw/serve/dist/client/` and shipped in the package, so rebuild them after a
change to the source, and commit both together:

```sh
pnpm build          # rebuild tcw/serve/dist/client from web/client
pnpm check:build    # confirm the committed build matches the source
```

`check:build` fails when the built files are not those the source produces.

### On Windows

CI runs the Python suite on Windows as well as on Linux. To run it on your own
Windows machine you need:

- **Git for Windows, with `git` on `PATH`.** The tests run the plugin's scripts
  with Git's `bash`, found through `git --exec-path`, because a bare `bash` on
  Windows can be WSL's. TCW itself runs hooks with Git's `sh`.
- **The extras in double quotes in Command Prompt**:
  `pip install -e ".[dev]"`. Command Prompt passes single quotes on to pip,
  which then refuses `'.[dev]'`. PowerShell and Git Bash accept either.
- **An environment with pip in it, made from Python 3.11 or newer.** One test
  builds a wheel with `python -m pip`. Make the environment with
  `python -m venv .venv`, which includes pip, not with `uv venv`, which does
  not. Check `python --version` first: on Windows the `python` on `PATH` can be
  the Microsoft Store's or an older install, and pip then refuses this project.
  Give a newer Python's full path in its place. The environment's programs are
  in `.venv\Scripts\`, not `.venv/bin/`.
- **Several processes.** Run `python scripts\run_tests.py`. A full run took
  about eight minutes on a machine with 16 logical processors.

A test compares a path in TCW's own text with `/` between its parts, such as
`path.as_posix()`, and one that compares bytes writes its files with
`newline="\n"`. Files in the repository are checked out with `\n` everywhere
(`.gitattributes`).

About 400 tests are skipped on Windows, each with its reason, such as a POSIX
permission bit, `SIGINT` sent to one child process, or `pgrep`. A skip is not a
failure: `pytest -rs` lists them.

Under heavy parallel load, one test of `tcw serve` can fail on Windows with
`ConnectionAbortedError` (WinError 10053):
`tests/serve/test_security.py::test_a_write_with_no_content_length_is_refused_and_writes_nothing`.
It is a race in the test (TCW-241); run it again on its own, where it passes.

The formatting check leaves out the files TCW itself writes (every
`tcw-*.yaml`, the work item folders, the capability and taxonomy records, and
the example projects), the text TCW prints or ships to agents (the stage
prompts, the procedures and the skills), recorded test data, and each
change's upcoming changelog and release-note entries. `.prettierignore` lists
them and says why. Do not format those by hand: TCW's next save would put its
own layout back, and prettier changes the structure of the text agents read.

Every Markdown file must have a place in the folder map in
[`docs/development/documentation.md`](docs/development/documentation.md), and
`pytest` checks untracked files as well as committed ones. So a stray Markdown
file you have not committed or ignored, such as a scratch `notes.md` at the
root, fails the suite on your machine; CI is not affected. Commit it where the
map says, ignore it, or move it out of the repository.

Three checks keep each fact in one place: the suite fails when a skill repeats
most of the wording of a guide, the README or another skill, when a link points
at a heading that does not exist, and when a paragraph splits a table. Which
document owns each kind of fact, and what to do when a copy is deliberate, is
in
[`docs/development/documentation.md`](docs/development/documentation.md#who-owns-each-kind-of-fact).

## How work is tracked here

TCW tracks its own development with `tcw work`: every change is a work item under
`docs/work/`, and `tcw work list` shows what is in progress. The working rules for
contributors, human or agent, are in [`AGENTS.md`](AGENTS.md). This repository
adds its own instructions to three stages:
[`.tcw/prompts/lifecycle/abstraction.md`](.tcw/prompts/lifecycle/abstraction.md) at `spec` and
`plan`, [`.tcw/prompts/lifecycle/harness.md`](.tcw/prompts/lifecycle/harness.md) at `spec` and
`implement`, and [`.tcw/prompts/lifecycle/implementation.md`](.tcw/prompts/lifecycle/implementation.md)
at `implement`.

Older design history lives in [`docs/development/history/plan/`](docs/development/history/plan/) (the original designs
for each component); the developer changelog for each version is in [`docs/changelogs/`](docs/changelogs/).

## Measuring the skill layer

[`evals/`](evals/) holds a harness that measures whether this project's lifecycle
instructions actually reach an agent, and what the plugin's skills add. The test
suite cannot answer that: it can prove a skill file says the right words, but not
that an agent read them. Running it starts real agent sessions and costs money;
`python -m evals.run_evals --axis a --dry-run` shows what it would run.
Each agent it starts runs its shell commands in Claude Code's sandbox, which
keeps them writing inside the agent's test project, and without your own Claude
Code settings. The sandbox needs macOS, or Linux with bubblewrap and socat
installed; where it cannot start, the harness's sessions refuse to start.

`python evals/prose_questions.py <session file>...` helps to count how often agents ask
the person something in a reply without putting it in the plugin's list of open questions.
It prints, in order, what the person typed, the agent's replies without code, the calls to
the list's tools, plans shown for approval, and calls the person refused. A reader then counts, since a request often has no question mark. Read
only sessions their person has agreed to, and put no text from them into this repository.

## Releasing

`python scripts/cut_version.py <patch|minor|major|X.Y.Z>` bumps the version in all
five files that carry it, combines the waiting changelog and release-note entries
into that version's files, commits and tags. Each change adds its entries as its
own file in `docs/changelogs/upcoming/` and `docs/release-notes/upcoming/`, named
after its work item's folder name (`<folder>.md`), so changes finished on
separate branches never edit the same file. Before the push,
`python scripts/cut_version.py --check` says whether CI is red on `main` and
whether an earlier tag never reached PyPI. The cut makes two tags and prints the
command that pushes both; pushing the `v` tag publishes the release to PyPI. Details, including the one-time PyPI setup, are in
[`docs/development/releasing.md`](docs/development/releasing.md).
