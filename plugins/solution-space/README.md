# Solution Space

Skills for building the solution, once the problem is clear. The counterpart of [Problem Space](../problem-space), which looks at what to solve and why.

| Skill | Command | Purpose |
|---|---|---|
| Nitpick | `/solution-space:nitpick` | Finds one break of your coding standards, fixes it and opens a small draft pull request |
| Finish | `/solution-space:finish` | Merges a pull request, cleans up after it and says what is left |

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

## Finish

```
/solution-space:finish
/solution-space:finish 42
```

You can also say "merge it", "clean up" or "is anything left to do here?". It does only the part you asked for; the command does all 3.

- **Merges only when it is safe**: it stops when a check fails, a reviewer asked for changes, or work is not pushed. It never forces a merge.
- **Deletes only what the merge made useless**: the worktree and the branches of that pull request, after it checks that all their work is merged.
- **Says what is left**: for example a release, an open issue or a local branch that is behind.

Nitpick and Finish need `gh` for GitHub or `glab` for GitLab, signed in.

## Installation

```
/plugin install solution-space@jazis-ai-marketplace
```

## Evals

Two runners test Nitpick and Finish on small practice projects with a fake GitHub, and check what changed. Claude may run any shell command during a run:

```
python3 skills/nitpick/evals/run_evals.py --out /tmp/nitpick-evals
python3 skills/finish/evals/run_evals.py --out /tmp/finish-evals
```

Add `--only <name>` to run one project.
