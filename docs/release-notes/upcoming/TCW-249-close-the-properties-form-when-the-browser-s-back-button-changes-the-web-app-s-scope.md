## Fixes

- In the web app, the browser's Back and Forward buttons now treat a change of scope as the scope control does: you are asked about unsaved changes, and an open form closes. Before, the form stayed open with no question, and saving it could be refused with "Changed since this form loaded it" though nobody else had changed anything.

- In the web app, when you change the scope while a save is still running, the page now shows the saved value. Before, it could go on showing the old one until you reloaded.
