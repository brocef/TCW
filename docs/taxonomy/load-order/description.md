The order in which a project's ancestors are read, ending with the project
itself. Where two of them say something about the same thing, the later one wins,
so the project's own word is always the last. The order keeps to the one in which
each project lists its parents (TCW works it out with C3, the method Python uses
for classes). When no order can keep them all, TCW uses
the depth-first order and warns, in `tcw validate`,
`tcw project list --json` and `tcw project info`.
