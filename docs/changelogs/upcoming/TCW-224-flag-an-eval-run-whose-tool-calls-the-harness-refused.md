## Internal

- The eval grader (`evals/grade.py`) reports every tool call Claude Code
  refused in a run: `refused_calls(events)` reads each `permission_denied`
  system event with its tool, who made the call (`subagent` or
  `main session`), the refusal's text and the call's input. Each run's
  report and `grading.json` carry the list as `refused_calls`; the printed
  grade ends a run's summary line with ` REFUSED <n>` and lists each call
  under it. Refused calls never change a verdict or the exit status.
  Re-grading an existing run folder shows its refusals; the runner and
  `timing.json` are unchanged.
