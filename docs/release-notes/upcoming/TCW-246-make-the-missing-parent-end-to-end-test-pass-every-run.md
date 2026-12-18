## Fixes

- In the web app, when one part of a project cannot be read, the rest stays usable. Before, the error could take the place of the page you were on, closing an open form and losing what you had typed. Now a notice above the page says what could not be read and why, with a Retry button, and stays until it is read.

- In the web app, a project that inherits from a parent that is not on your machine now lists its own taxonomy entries and capabilities. Before, both lists were empty, sometimes with no explanation. This is for the default scope, "own"; a wider scope still needs the parent. Forms suggest the project's own entries until the parent is there.

- In the web app, saving a work item's properties no longer undoes a change someone else made while the form was open, in the case where the page had read the item again meanwhile. You are told the property changed, as in every other case.

- In the web app, when a taxonomy entry or capability cannot be opened, the error is shown on that entry's page only, with a Retry button for it, and no longer follows you to other pages.
