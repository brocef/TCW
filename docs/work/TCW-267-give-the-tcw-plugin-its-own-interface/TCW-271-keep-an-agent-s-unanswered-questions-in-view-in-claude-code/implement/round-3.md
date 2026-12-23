# Implement round 3

This round adds one rule, decided by the requester on 2026-12-23: a new session also offers the questions of
an earlier session in the same folder that crashed or was killed. It answers no rejection. The work is on
branch `tcw-271-questions`, in the worktree `.worktrees/tcw-271-questions`. It is not merged or pushed.

## Open

- **Criterion 16 is not met yet,** as in rounds 1 and 2. It is a measurement the lead session does later.
- **Nobody has reviewed this round.**
- **Not tried:** a real model, Windows, Linux, the desktop app, VS Code, a Claude Code folder shared with a
  container or another computer, and a background session that Claude Code itself put to rest after a long
  time without use.

## What was built

- `hooks/mod/sessions.ts` runs `claude agents --json`, Claude Code's own list of open sessions. The list
  counts only when it holds the session that asks. When the command is missing, fails, takes more than 5
  seconds, or prints anything else, the answer is "not known".
- `hooks/mod/saved.ts`: `isOver`, which was `hasEnded`, is still the one place that decides. With a list, a
  session is over when the list lacks it. Without one, its file decides, as before.
- The files are read first and the list after them. It is asked for again at `/tcw-questions back`, and the
  chosen file is read once more after that answer.
- `claude` is not started where no other session of the folder has questions that wait.

## Where it differs from the rule as given

1. **A file that says it ended, while its session is open in another terminal,** is not offered either. The
   rule as given would still have offered it. Letting the list decide alone fixes the fault that round 2 names, and is
   simpler than two conditions. It costs one start of the command where a session that ended normally left questions.
2. **The file is written with every message** of the person's, and not at most once a day. A killed session has
   no end date, so its file's date is all there is. Without this, A asks, B asks and ends, A is used on and is
   killed, and the new session offers B's questions. A test showed it.
3. **A session that ends is dated after every other file of the folder,** not only after those that ended, since
   a killed one can now be the last too.
4. **The command runs outside the queue for work on files.** A message and an agent's question wait for that queue, and
   would have waited for the command. When a message comes before the answer, no row is shown.

## What was found on the way

- `/tcw-questions back` given twice at the same moment brought the questions twice. This is older than this round. A value of the
  mod's that is read during an event is the one from when the event began. Fixed (`2478b8fc0`).
- For the same reason, `/clear` during a slow `/tcw-questions back` would have put the questions into the next
  conversation. It was seen in a test and fixed before the first commit.

## Questions the task asked

- **Which `claude`:** the first on PATH. A mod cannot read where its own program is. Another version does
  no harm: 2.1.299, 2.1.325 and 2.1.357 each list the sessions of the other two. With none on PATH, it is as before.
- **Another `CLAUDE_CONFIG_DIR`:** such a session has question files of its own and a list of its own. A `claude` that
  answers for another folder lacks this session's ID, so its answer is not used.
- **`claude -p` and background sessions** are in the list while they run, so their questions are not offered. The mod
  does not run the command under `claude -p`. A background session that was stopped had noted its end, and is offered.
- **Cost at the start:** the command takes 0.05 to 0.15 s. With a command made 3 s slower, the prompt came as
  soon as before (0.5 to 0.9 s) and the row 3 s later. A message sent at once reached the model after about 0.4 s, with a
  slow, a hanging and a missing command alike.
- **What the command changes:** nothing in a settings folder that is already in use.

## Test results

On the final code:

- `python3 scripts/test_mod.py`: validation passed, 524 passed, 0 failed.
- `python scripts/run_tests.py -j 8`: 11719 passed, 201 skipped in 268 s. The run before it had one failure: a word
  in the guide that `tests/test_docs_describe_3_0.py` does not allow. It was reworded.
- `tcw validate`: 0 errors. Prettier: no file to change.

**Tests first.** The new tests failed before the code was written, because the command was never run or the
wrong session was offered. Some passed at once: those that say what must stay as it was.

**Breaks made on purpose:** 34, one at a time in a copy. Two of the first 28 were not noticed, and got tests. One of
these two was unnoticed again after the double `back` was fixed, and got another. One is left: catching an unforeseen
failure while looking for the row, which no test can raise.

**Real sessions** with a stand-in for the model, in 2.1.299, 2.1.325 and 2.1.357:

- **14 new scenarios** for criterion 26, all as expected: killed, suspended, `/clear`, reopened between the row and
  the command, six ways for the command to fail, two terminals closed and killed in either order, `claude -p`, a
  background session, two settings folders, several killed, one used last, the time taken, and two versions at
  once (that one only in the two older versions, each together with the newest).
- **All 18 scenarios of round 1,** in the versions of round 2. As expected but "writes" in the two older versions, as in
  rounds 1 and 2: it finds nothing in the transcript there. "offer" now expects a row after a kill.
- **The scenarios of round 2.** "crash2" now expects a row after a kill. "last" expected the session that ended last, where
  the one killed after it is now the last. It was corrected and passed.
- **Two runs failed once and passed when repeated:** "two settings folders" in 2.1.325, and the row with 3,000 question
  files in 2.1.357. Both ran while the computer was very busy, and the script waited a fixed time. That this was the
  cause is likely, not proven. With 3,000 files the row takes 1.4 to 1.7 s, with this round's code and with the code before it.

## Criteria

- **26: met,** and 19 and 22 as changed.
- **16: open.** The others hold as before.

## Limits that remain

- Only the last session is offered. When several crash at once, the others' questions are there on resuming them, and
  nothing says so on screen. The guide does.
- In a container or on another computer that shares the Claude Code folder, with the project at the same path, an
  open session is not in the list and looks closed. The guide says so. This follows from how the list is made: it leaves out
  a session whose process is not on this computer. It was tried with a made-up session record only.
- When the clock was set back and a session was then killed, an older one may be offered in its place.

## What the spec and plan got wrong

- The spec said that a killed session cannot be told from an open one. Claude Code's list tells them apart.
- It said that a file written once a day is enough. That holds for keeping it, not for saying which session is last.
- The plan had no step for this. Step 18 was added.

## Documentation entries

- **Updated:** `docs/guide/ai-harness.md`, this item's release notes and changelog, and the capability
  `plugin/keep-open-questions-in-view`. `tests/test_plugin_manifests.py` holds the guide to naming the command and when it runs.
- **Not needed:** `README.md`, `CONTRIBUTING.md`, the taxonomy, whose texts are still true, the skills,
  `docs/guide/jira.md`, `docs/development/` and `examples/`. TCW-272's documents were left alone, though they still
  speak of the earlier answer.
