---
name: arbel-web-quality
description: Compare authorized local web exports before handoff. Check a disclosure control in Hebrew RTL layouts, its rendered content, keyboard interaction, breakpoints and exact screenshot differences. Produce a local audit report for changed builds.
---

# Web quality review

1. Establish the approved source version, candidate, target selector and intended differences. Use a separate directory for each trusted static export. Never handle production submissions or use a logged-in browser in this workflow.
2. Read README.md. Validate the required local tools. Run scripts/quality.py inspect, then baseline, check, retest and report with the printed evidence directories. Use a unique CSS selector for a disclosure with aria-controls, aria-expanded, Tab, Enter and Space. For forms and other interactions use project-specific tests.
3. Review the original and candidate before and after opening. Inspect mobile and desktop screenshots, text, links, layout, keyboard access and the highlighted differences. Check below-fold and dynamic content separately. Measure only authorized exports and keep evidence local.
4. Block a handoff for a failed critical action, destination change, or incomplete critical evidence. Record and review visual differences. Never replace an approved baseline to make the tests pass. Allow at most two repair attempts with the same reference, then escalate the unresolved cause.
5. Reopen the report, verify hashes, and state exactly which behavior and viewport sizes were covered. A synthetic suite is evidence about the checker, not about a live website.
