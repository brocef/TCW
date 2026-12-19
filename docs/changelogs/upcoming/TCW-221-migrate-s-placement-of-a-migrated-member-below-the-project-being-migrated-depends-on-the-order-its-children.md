## Fixed

- The order of the children decides in fewer cases where `tcw migrate` places a project that a migrated child names (TCW-221):
    - A 3.x project's links count the projects its `extends` entries name also before they are converted, and the links looked at so far are compared again when a walk places more projects. Two manifests that place a project in two folders were found with one order and missed with another.
    - A project that one relative finds nowhere is looked for through the others too. The run stopped with B5, "not on this machine", where the relative that finds nothing came first.
