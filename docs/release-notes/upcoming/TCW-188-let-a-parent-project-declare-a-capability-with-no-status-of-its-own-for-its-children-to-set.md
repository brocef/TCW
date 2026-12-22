## New

- A capability can have the status `Delegated`: your project declares it, and each project that inherits it sets its own. `tcw validate` warns a project that has not set one yet. Until now a parent had to call such a capability `Missing`, as if it meant to build it. Upgrade every project of a family before you use the status, since an older TCW reports it as invalid.
