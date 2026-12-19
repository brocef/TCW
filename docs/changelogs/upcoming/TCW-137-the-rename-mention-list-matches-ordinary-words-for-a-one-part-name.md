## Fixed

- `mentions` (`tcw/rewrite.py`) lists a term or a capability whose id-path has one part only where it is written as a name: its full identifier, alone in a code span, as an argument of a command on the same namespace, or, for a term, as a field's value in a `tcw capabilities` command. Id-paths of several parts and work items are listed as before (TCW-137; changes TCW-114 Design 6.4).
