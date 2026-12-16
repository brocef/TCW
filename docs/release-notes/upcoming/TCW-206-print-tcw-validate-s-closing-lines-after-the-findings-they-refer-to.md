## Fixes

- `tcw validate` now prints its problems first, then any note about the run, such as "taxonomy and capabilities checks skipped: a YAML problem above stops them", then the closing count. The note used to come before the problem it pointed "above" to, and when the output went into a pipe or a log the count came before the problems too.
