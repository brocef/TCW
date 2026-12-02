The file whose presence makes a folder an object, and which holds the object's properties: `tcw-taxonomy.yaml` for a term, `tcw-capability.yaml` for a capability, `tcw-work-item.yaml` for a work item. Its first line is `tcw-version`.

Under `record-layout: front-matter` a term or capability has no state file:
its properties are the front matter of its `description.md`, which then marks
the folder as an object and starts with the same `tcw-version` line. A work
item always has its state file.
