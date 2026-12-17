# Plan — On Windows, stop a generate: script when work.hooks.timeout runs out, not about half as late again

1. **Test first** (`tests/test_generate_hook.py`): add
   `test_the_timeout_is_measured_by_the_clock`. It monkeypatches
   `subprocess.Popen.wait` so that any call with a timeout under 0.5 s first
   sleeps 0.1 s. It then runs `_run("sleep 30", tmp_path, timeout=1)`, expects
   `GenerateError` naming the timeout, and asserts the elapsed time is under
   2.5 s. Run it and see it red: it should take about 6 s.
2. **Fix** (`tcw/work/generate.py` `_run`): `import time`; replace
   `deadline`/`waited` with `started = time.monotonic()` and
   `time.monotonic() - started >= timeout`. Update the loop's comment. Run the
   test and see it green; run all of `tests/test_generate_hook.py`.
3. **Check by hand on Windows:** re-run the scratchpad timing script (`_run`
   called directly with timeout 3; the kill should start by 3.5 s), and a real
   `tcw work stage prompt` with a `sleep 60` `generate:` script and a 3 s timeout.
4. **Docs** (the documentation gate):
   - `docs/changelogs/upcoming/<folder>.md`, `## Fixed`;
   - `docs/release-notes/upcoming/<folder>.md`, a user-facing sentence;
   - `docs/development/use-cases.md` S-12: one clause on the hooks requirement.
   - The guide and `skills/configure/references/work.md` need no change, since
     they already state the timeout.
5. **Full suite**, `tcw validate`, and prettier on the changed documents.
