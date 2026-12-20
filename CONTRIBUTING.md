# Contributing

Weak diagrams and rule ideas are welcome as issues; pull requests too, ideally after a short issue.

## What belongs in the skill

A rule earns its place when it changes what an agent draws in a situation it gets wrong today. Write it with its trigger ("when X, do Y"), in one line if you can. Format details go in `references/`, which the agent reads only when it uses that format. `SKILL.md` stays under 2,000 words because it is loaded whole.

## Checks

```bash
python3 scripts/check_skills.py
python3 skills/figure/scripts/render.py some-diagram.mmd   # needs Chrome, Chromium or Edge
```

## Behaviour tests

Each case in `evals/<case>/` has:

- `scaffold/make_repo.sh`: builds a small made-up repository with one trap
- `prompt.md`: the request
- `graders/`: what passing means (`llm` criteria and `tool_used` checks)

Run one case:

```bash
claude plugin eval . --case race-sequence --scaffold --allow-tools Bash Write Edit --runs 3 --judge-model sonnet
```

When the skill draws something wrong in real use, add the smallest made-up case that reproduces it, then fix the skill.
