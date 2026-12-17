# Implement round 2

Answers the QA findings (on the ticket), which rejected scenario 4, by hand on
`fix/windows-442`.

## What was done

1. **A `generate:` script's MSYS programs are ended with it.** Git for
   Windows' `sh` (MSYS) runs a program by forking and exec'ing. For an MSYS
   program such as `sleep`, the process that forked has exited, so the new
   process's parent id names nothing, and `taskkill /T` never reaches it.
   - The new module `tcw/process_tree.py` puts the command in a Windows Job
     Object as soon as it starts (`contain`). Every process it then starts
     joins the job, whatever its parent id says.
   - `_kill_group` on Windows calls `process_tree.end`, which ends the job,
     then runs `taskkill /T` for anything outside it, then kills the child.
   - `_run` calls `contain` after `Popen`, and `release` in a `finally`.
   - The job has no kill-on-close limit, so closing its handle ends nothing.
2. **New test:**
   `test_an_msys_program_a_script_started_does_not_survive_the_timeout_on_windows`.
   A script backgrounds `sleep 30`, writes its Windows pid from
   `/proc/$!/winpid`, and waits. Before the fix it was red: "returned 13.1s
   after a 3s timeout". The `sleep` outlived the timeout, and each of the two
   readers waited its full 5 s.
3. **Mutation checks.** Making `contain` a no-op, and leaving
   `TerminateJobObject` out of `end`, each turned this test red ("returned
   13.1s after a 3s timeout"), and TCW-243's Windows test with it. Restored,
   both pass.
4. **By hand,** with the branch's `tcw.exe`: a `generate: sh slow.sh` binding
   with a 3 s timeout now fails at 3.6 s, not 13.6 s, and nothing it started
   is left running. That holds for a script whose foreground is `sleep`, for a
   backgrounded `sleep | cat`, and for a Python grandchild.
5. **Docs:**
   - the changelog gains a Fixed entry, and its Internal entry names the new
     test;
   - the release notes gain a Fixes entry;
   - S-12's `generate` requirement says Job Object, not `taskkill /T`.

## Tests

Run just now, on Windows 11, at 5d82b622: `pytest -n 10 -q -p no:cacheprovider` gave **10033 passed, 196 skipped, 0 failed**. The run before it, at 89022a69, failed `tests/test_subprocess_stdin.py` twice; TCW-243 round 1 says why and how that was fixed. Not run on macOS or Linux: the Mac session is paused. The POSIX paths changed only in `generate._run`'s clock (TCW-242), which its new test covers on every system.

## What the plan or spec got wrong

- **The spec's premise that `taskkill /T` ends what `sh` starts.** It holds
  for a native program, which is what the round 1 test used (a Python
  grandchild). It fails for an MSYS program, which is most of what a script
  runs. The QA plan's scenario 4 caught it, because it ran a real script.

## Records changed

None.

## Rejections answered

QA finding, scenario 4: fixed as above. The other scenarios passed.

## Autonomous decisions

- **Job Object or a better `taskkill`.** Nothing that follows parent ids can
  reach a process whose parent has exited. MSYS's own `kill` would need the
  MSYS pid of every process, which `tcw` does not have. A Job Object is the
  Windows way to hold a tree whatever its parent ids say, so I chose it. A
  prototype ended every shape tried.
- **Found alongside, filed and fixed on this branch,** under Brian's standing
  word to fix pre-existing issues as they are found:
  - TCW-242: the `generate:` timeout was counted in steps;
  - TCW-243: a `pre`/`post` hook's timeout did not stop the hook on Windows.
