## Improvements

- **`tcw validate` passes in a fresh clone.** When your project keeps its taxonomy, capabilities or work in another repository that has not been fetched, `tcw validate` now lists it as "unresolved", with the command that fetches it, and exits 0. If a script relied on the failure to notice a store that was not fetched, run `tcw project provision` first, or look for "unresolved" in the output.
