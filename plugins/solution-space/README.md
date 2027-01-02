# Solution Space

Skills for building the solution, once the problem is clear. The counterpart of [Problem Space](../problem-space), which looks at what to solve and why.

| Skill | Command | Purpose |
|---|---|---|
| Nitpick | `/solution-space:nitpick` | Finds one break of your coding standards, fixes it and opens a small draft pull request |

## Nitpick

```
/solution-space:nitpick
/solution-space:nitpick docs/php-rules.md
/solution-space:nitpick src/Billing
```

- **Does not ask**: it commits, pushes a new branch and opens the draft on its own, even if the project's docs say to ask before a push. It never merges. Claude Code may still ask before other commands, such as your project's own checks, unless you allow them.
- **Runs only when you type it**: Claude cannot start it by itself.
- **Uses your written rules**: the file you name, or `CODING_STANDARDS.md`, `CONTRIBUTING.md`, `CLAUDE.md` or `AGENTS.md`.
- **Stays small**: 1 rule, 1 place, the same behaviour.
- **Leaves your work alone**: it works in a separate git worktree, on the newest code, and skips files that open pull requests change.
- **Stops without a pull request** when it finds nothing worth fixing, or when a check fails.

It needs `gh` for GitHub or `glab` for GitLab, signed in.

## Evals

`skills/nitpick/evals/run_evals.py` runs the skill on 5 small practice projects, with a fake GitHub, and checks what it pushed. Claude may run any shell command during a run:

```
python3 skills/nitpick/evals/run_evals.py --out /tmp/nitpick-evals
```

Add `--only fix-one` to run one project.

## Installation

```
/plugin install solution-space@jazis-ai-marketplace
```
