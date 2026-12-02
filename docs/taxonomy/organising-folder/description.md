A folder in a store that holds no state file and groups objects. It is no object and is never listed, but its name is part of the id-path of every object inside it. The only file it holds directly without a finding is a `README.md` describing the objects in it, as is the only one directly in a store's root.

Under `record-layout: front-matter`, a folder holding a `description.md` is an
object, so an organising folder holds none; `tcw project convert-records`
refuses to convert while one does.
