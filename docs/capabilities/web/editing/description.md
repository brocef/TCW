As a user, I edit a project's TCW documents in the local web app, and create
TCW objects there, without leaving the browser.

For a work item I write each stage's document, add rounds and handoffs (a
round of a stage that judges carries its verdict, chosen from a fixed list),
and edit the item's declared ledger changes, `capabilities.yaml`, as six
lists. A declaration the parser cannot read opens as plain text with the
parser's message, so it can be fixed. In filesystem mode I also change the
item's properties and add comments; a comment is never edited. I create items
in this project only: the form offers no other project, since an item for
another project is made there. Its blocked-by field may name an item of any
project, and a value the backend records rather than links comes back with a
warning. In Jira mode I adopt
inbox tickets as items, which runs the request stage's `post` hooks as
`tcw work tickets adopt` does.

I create and edit taxonomy entries and capabilities. My project's own
override of an inherited one is editable like any other of its own, and the
page says what it overrides. An object that belongs to another project, whether a
taxonomy entry, a capability or a work item, is shown with whose it is and no
control that changes it: no edit, comment, file or declaration editing. It is
changed in the project that keeps it, and a write the app is sent for it is
refused. Editing a
capability's body changes only the capability's own description: the editor
starts from that description, not from the body shown on the page, and says,
when they differ, that the body shown also holds attached documents or an
inherited description, which the edit leaves unchanged. Clearing the field
leaves the capability with an empty description of its own, so the page falls
back to the inherited one. When inherited content cannot be read, I still edit my
project's own entries. What cannot be decided without that content is answered
with `503 Service Unavailable`, and nothing is written: an entry my project only
inherits; a change to a term's kind or vocabulary when the term, or an entry its
vocabulary names, may take its kind or vocabulary from the missing project; and a
field that names an entry of that project.

Every save carries the revision the page loaded, so a save over a change made
elsewhere is refused and the page offers to load the current version. A save
of a taxonomy entry or a capability that carries no revision at all is refused
too, so no save can skip that check. An item's files are only those inside its
folder: a file path that leads outside it, through a stage folder or a
`capabilities.yaml` that is a link to somewhere else, is refused as not one of
the item's files, and nothing outside is read or written. A value
that names nothing is refused before anything is written: with the command
line's own message where the operation refuses it, and with the viewer's
message, naming the field, where only the viewer does. A document saved with a link that does not resolve, or a
round with no verdict, is saved and comes back with a warning.

The web app never moves an item from one stage to another, and never changes
git state. Each item page names the command that moves it,
`tcw work advance <slug>`, and `tcw work discard` drops one.

The new item form offers to put a new child's folder inside its parent's folder, unticked by default.

The form for a term of my project's own lists its labels as key and value rows, each with a remove button, and an "Add label" button; creating a term takes labels the same way. A save sends only the labels that changed, a removed one as `null`, in the same write as the other fields and under the same check that the term is unchanged since it was read. A row with a bad key, an empty or multi-line value, or a key another row uses is named under it, and Save refuses while one stands. A term my project only inherits is relabelled with `tcw taxonomy set`.
