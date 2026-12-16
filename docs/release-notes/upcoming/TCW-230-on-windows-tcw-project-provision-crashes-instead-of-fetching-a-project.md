## Fixes

- On Windows, `tcw project provision` now fetches the projects a manifest
  names, where before it stopped with a Python error. It fetches and
  refuses what it does on macOS and Linux, apart from one harmless case: an
  entry such as `../nowhere/../base`, which leads to the same folder either
  way, is accepted on Windows and refused there.
- On Windows, a store whose repository could not be checked out no longer
  leaves its half-made copy (a `.<name>.tcw-…` folder) behind.
