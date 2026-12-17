## Fixes

- On Windows, a `pre` or `post` hook that runs past `work.hooks.timeout` is
  now stopped, and the move fails with the timeout message, as on macOS and
  Linux. Before, `tcw` waited for the hook to finish, however long that took.
