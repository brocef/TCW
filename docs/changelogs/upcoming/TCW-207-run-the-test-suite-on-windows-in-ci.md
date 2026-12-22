## Fixed

- `tcw migrate` on Windows writes a relative's folder into the shared `.tcw/tcw-manifest.yaml` with `/`, where the 3.x file gave it with `\` (TCW-207). On macOS and Linux the text is kept, since a `\` can be part of a name there.
- `tcw migrate` on Windows refuses a store path that starts with `/` and names no drive with B6, whatever the Python version (TCW-207). From Python 3.13 it gave the less exact B3.

## Internal

- CI runs the whole suite on Windows, on Python 3.11 and 3.14, and each job ends after 60 minutes (TCW-207). `.gitattributes` checks text out with `\n` on every system. 27 tests written since the suite last ran on Windows are corrected for it.
