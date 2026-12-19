## Fixed

- **Renaming a term or a capability whose name has no `/` in it lists only what names it.** `tcw taxonomy rename book volume` used to list every line that holds the word "book". Now such a name counts where it is written as a name: the full identifier, `` `book` `` in a code span, or a command such as `tcw taxonomy show book`.
