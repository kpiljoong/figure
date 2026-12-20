---
name: standalone-svg-dark-mode
tags: [diagram, svg, rendering]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Edit, Write, Bash, Glob, Grep, Skill]
---

The working tree has a refactor of invoices.py (see `git diff` and the new test_invoices.py). Make a figure for the pull request that shows reviewers how the structure changed. Save it as docs/refactor.svg and write docs/PR.md that embeds it with ![](refactor.svg). GitHub shows it in light or dark mode depending on the reviewer.
