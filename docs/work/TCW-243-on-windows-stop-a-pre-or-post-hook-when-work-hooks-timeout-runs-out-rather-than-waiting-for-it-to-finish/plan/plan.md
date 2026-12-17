# Plan — On Windows, stop a pre or post hook when work.hooks.timeout runs out, rather than waiting for it to finish

1. **Tests first** (`tests/test_hooks_shell.py`):
   - `test_a_hook_over_its_timeout_is_stopped_at_the_timeout`, on every system;
   - `test_a_hook_over_its_timeout_leaves_nothing_it_started_running`, on
     Windows. Its script backgrounds `sleep 30`, writes that sleep's Windows
     pid from `/proc/$!/winpid` a second later, and waits.

   See both red.
2. **`tcw/process_tree.py`**: `contain`, `end`, `release` and `run`, as the
   spec says. TCW-237 round 2 uses the first three for `generate:`.
3. **`run_bindings`** calls `process_tree.run`. See both tests green.
4. **Mutation checks:** `contain` made a no-op, and `TerminateJobObject` left
   out of `end`. Each should turn the Windows test red.
5. **By hand:** a real `tcw work advance` with a hung `pre` hook and
   `work.hooks.timeout: 3`.
6. **Docs:** a changelog and a release-note entry; S-12's hooks requirements.
7. **Full suite**, `tcw validate`, and prettier.
