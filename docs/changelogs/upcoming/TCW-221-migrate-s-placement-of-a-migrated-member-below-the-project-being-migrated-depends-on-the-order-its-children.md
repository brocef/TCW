## Fixed

- `tcw migrate` places the projects that a migrated child names in the same way whatever the order of the children. A 3.x project's links count the projects its `extends` entries name also before they are converted, and the links looked at so far are compared again when a walk places more projects (TCW-221).
