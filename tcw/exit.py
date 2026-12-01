"""The exit codes every `tcw` command returns.

TCW-73 owns the table that documents them; these are its numbers. `advance`
already returns them, which is why they exist before the commands that print
them.
"""

OK = 0
# An error: TCW, the backend, or something it was told to read failed, such as
# a configuration problem or an unknown project ID.
ERROR = 1
USAGE = 2  # the command was asked for something that cannot be asked
REFUSED = 3  # a legal request that a rule or a gate turned down; nothing changed
NOT_FOUND = 4
UNREACHABLE = 5  # a backend or another project could not be reached
MOVED_WITH_PROBLEM = 6  # the item moved, but something after the move failed
INHERITED_UNAVAILABLE = 7  # something this project inherits is not available here
# Stopped by an interrupt (Ctrl-C): 128 plus the number of SIGINT, 2, as shells
# report it. `tcw.cli.main` returns it; the `tcw` command itself then ends by
# SIGINT, which a shell also shows as 130 (TCW-139).
INTERRUPTED = 130
