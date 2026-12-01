## Fixes

- A script that a stage runs to generate its prompt is now stopped, with
  anything it started, when `tcw` itself is stopped with SIGTERM (`kill
  <pid>`, or a harness or job runner timing it out). Before, it kept running
  after `tcw` had ended, with nothing left to enforce its time limit. `tcw`
  still ends the way it did.
- Pressing Ctrl-C now also stops what such a script started when the script
  itself has already finished but something it started is still running.
