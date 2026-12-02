A folder holding a state file: one term, capability or work item. It holds its state file and fixed files, the folders of its child objects, and one `resources/` folder for anything else.

Under `record-layout: front-matter` a term's or capability's folder is one
holding `description.md`, whose front matter holds its fields, and that file is
its only fixed file. A folder kept in the other layout, or holding both a state
file and a `description.md` with front matter (half converted), is still an
object folder, reported as one that cannot be read until
`tcw project convert-records` is run.
