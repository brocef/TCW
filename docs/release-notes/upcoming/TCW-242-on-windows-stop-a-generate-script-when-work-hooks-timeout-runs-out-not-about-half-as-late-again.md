## Fixes

- On Windows, a `generate:` script that runs past `work.hooks.timeout` is
  stopped when the timeout runs out. Before, it was stopped about half as
  late again: after about 7.75 minutes with the default 5.
