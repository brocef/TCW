## Fixes

- On a Mac without Xcode or the Command Line Tools, the Claude Code plugin's
  check on stage prompt commands no longer risks opening the system dialog
  offering to install the developer tools. It used to try Apple's `python3`,
  which on such a Mac is only a placeholder for the developer tools; it now
  skips that placeholder unless the developer tools are there to back it, and
  uses another Python if one is installed.
