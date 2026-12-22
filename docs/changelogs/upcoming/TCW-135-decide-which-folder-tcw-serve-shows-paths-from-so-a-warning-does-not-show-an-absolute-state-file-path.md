## Fixed

- `tcw serve` shows a path in an answer, and in its terminal, from the served project's folder rather than from the folder it was started in (TCW-135). `tcw.output.showing_from` sets the folder for one thread. A server started in a folder inside the project says so on standard error. The warnings about a saved object are shown the same way: `tcw.cli._located` moved to `tcw.findings.located`, which both use.
