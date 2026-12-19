"""The names of the skills and commands the plugin once had and has no more
(TCW-39). Written here and not read from git's history, which a shallow copy
such as CI's does not hold. A skill or command that is removed or renamed adds
its old name."""

#: The skills TCW 3.0 removed.
REMOVED_IN_3_0 = ("post-mortem", "work-stage", "commands-verify-work")

REMOVED_NAMES = REMOVED_IN_3_0 + (
    "autonomous-work", "tcw-audit-work-backlog", "tcw-capabilities", "tcw-capabilities-init",
    "tcw-commands-drive-work-to-completion", "tcw-commands-plan-work",
    "tcw-commands-process-inbox", "tcw-commands-verify-work", "tcw-configure",
    "tcw-consolidate-plans", "tcw-cut-version", "tcw-docs-sync-setup", "tcw-doctor",
    "tcw-drive-work-to-completion", "tcw-extras-autonomous-work", "tcw-extras-report",
    "tcw-extras-triage-issues", "tcw-init", "tcw-plan-work", "tcw-plugin", "tcw-post-mortem",
    "tcw-process-inbox", "tcw-report", "tcw-setup", "tcw-taxonomy", "tcw-taxonomy-init",
    "tcw-triage-issues", "tcw-verify-work", "tcw-work", "tcw-work-create", "tcw-work-search",
    "tcw-work-stage", "tcw-work-stage-implement", "tcw-work-stage-plan",
    "tcw-work-stage-request", "tcw-work-stage-spec", "tcw-work-stage-verify",
)
