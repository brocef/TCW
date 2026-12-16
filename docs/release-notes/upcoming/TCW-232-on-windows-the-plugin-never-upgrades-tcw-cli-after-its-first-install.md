## Fixes

- On Windows, the plugin now keeps `tcw-cli` at its own version at session
  start, as on macOS and Linux. Before, it installed it once and never
  upgraded it, so every session warned that the two versions differ.
