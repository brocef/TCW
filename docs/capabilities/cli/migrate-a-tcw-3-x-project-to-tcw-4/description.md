As a user, I can move a project from TCW 3.x to TCW 4 with one command, and
see everything it will change before it changes anything.

`tcw migrate`, run in the project's folder, converts the active project in
place: its configuration moves into `.tcw/`, each object's state file takes
its TCW 4 name, every reference the project's files make is written as a
full identifier naming the project that owns the object (the project itself;
a project it inherits from, when the reference is prefixed with that
project's ID or only that project has it; and, in an item's `capabilities.yaml`, a child project the
entry is prefixed with, in the taxonomy lists as in the capability lists),
and, when its work is kept in Jira, the
`TCW Item` of each of its tickets is converted last, after every file. It
needs no argument, and runs in a 3.x project, which every other command
refuses. A 3.x project is a folder whose root `tcw-config.yaml` names a
project `id`; a folder whose root file of that name holds something else is
not a TCW project at all, though `tcw migrate` run in it still reads it and
says the `id` is missing.

`tcw migrate --dry-run` lists every file and ticket it would change, every
report of what needs attention or reads differently in TCW 4, and every
blocker, and changes nothing. `tcw migrate --no-jira` converts the files
only: it never contacts Jira, and says what the Jira step would do, so a
later `tcw migrate` converts the tickets.

A blocker, such as a file TCW 4 would refuse as planned, refuses the whole
run before anything is written. A run that stops partway is finished by
running it again; a run with nothing left to do changes nothing and says
so. When a file the run still needs was changed after it stopped, the next
run still refuses and writes nothing, and it says how to finish without
losing the change; it never advises restoring the project or deleting the
progress record until the person has copied the whole project folder
outside it.

Where the 3.x file gives a related project's folder with `\`, as Windows writes it, and I run `tcw migrate` on Windows, the file the project shares gives it with `/`, so it holds on macOS and Linux too.
