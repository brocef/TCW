As a user, I change a work item, a term or a capability only from the project
that owns it. Every command and web route that changes or deletes an object
refuses one that another project owns (exit 3, and on the web `403`), writes
nothing, and names the folder to run the command in instead, or says that the
owning project is not on this machine. The rule has one answer whatever the
projects' relation: a parent's object, a child's and an unconnected project's
are refused alike.

A reference to another project's object is still allowed, because it belongs to the object that holds it: an item of mine may name a parent or a blocker in
any project TCW can locate, and a document of mine may link to anything.
Overriding an inherited capability is allowed too, since the override is my
project's own capability at the same path
([Override an inherited capability](tcw://tcw.capabilities/capabilities/override-inherited)).

The same holds when two projects' stores are one folder, or one lies inside
the other, so that an object written in one would be the other's too: every
command and web route that would write to or delete from such a store is
refused before it changes anything (exit 3, and on the web `409`). The refusal
names both projects, both stores and the folder, and says which project's
`.tcw/tcw-config.yaml` holds the store location that makes them meet, since
that is usually the setting to change. Commands that only read are unchanged.

A new object is always made in the active project's own store. To make one in
another project I run the command there, usually with
[`tcw -C`](tcw://tcw.capabilities/cli/run-a-command-as-if-started-in-another-folder).
