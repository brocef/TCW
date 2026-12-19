## Internal

- One function says whether a folder declares a project of any version, `declares_project` in `tcw/project_files.py`, with `project_kind` for which. `_declares_a_project`, `holds_project` and the test inside `find_marker` are gone (TCW-172). `tcw migrate` no longer takes a project's own `.tcw/` folder for a 3.x project.
