# Code Review

Multi-agent code review skill for Claude Code. Simulates JaziTheDev's (Krzysztof Trzos) review style, derived from over a thousand real PR reviews. The orchestrator coordinates parallel review agents, deduplicates findings, classifies them as **[Must]** / **[Optional]** / **[Question]**, and posts the result as inline GitHub review comments.

## What it checks

| Agent | Concern |
|---|---|
| Scope analysis | Single reason for change — does the PR do one thing? |
| Size analysis | Lines changed against discipline thresholds; suggested splits |
| Project rules | Compliance with `CLAUDE.md` / `AGENTS.md`, the files they import and the configs that enforce them |
| Bug & smell scan | Bugs, code smells, design issues |
| Historical context | What `git log` / `git blame` tell us about the touched code |
| Previous comments | Unaddressed feedback from earlier review rounds (PR mode only) |
| Code documentation | Comment quality, naming, doc fitness |
| Tactical DDD | Aggregates, value objects, invariants, policies |
| Strategic DDD | Bounded contexts, modules, context maps |
| Personal patterns | The 58 review patterns extracted from past reviews |

They all run concurrently in one wave, so a review takes as long as its slowest agent rather than the sum. An agent is left out only when it is certain to have nothing to read — the DDD pair on a diff with no application code, history on files that are new in this PR — and every omission is listed under **Review Scope** in the preview, because a skipped agent that nobody declared is indistinguishable from one that found nothing.

Every agent runs as `code-review:reviewer`, a slim agent type with only file reading and the shell. It does not load `CLAUDE.md` or saved memory by itself. The skill collects the project rules once and hands them over, and it stops if that file is missing.

## Modes

- **PR mode** — `/code-review:code-review #123`, `/code-review:code-review 123`, or `/code-review:code-review https://github.com/org/repo/pull/123`. Fetches the PR via `gh`, reviews the diff, and posts inline comments — signed immediately when the verdict is a clean approval, otherwise left as a pending draft for you to submit.
- **Multi-PR mode** — `/code-review:code-review 12 13 14`. PRs that share a Work Item / ticket (a Jira key in the branch, title or body, or a linked GitHub issue) are reviewed together in one agent wave, so the agents see how the PRs fit together. A stack is read at its top PR and each finding is traced back to the PR that wrote the line by `git blame`. PRs that are not stacked are placed side by side. Every PR still gets its own review, with its own discipline verdict and status, plus one line saying which PRs it was checked with. Units run two at a time; `--no-group` turns grouping off.
- **Local mode** — `/code-review:code-review` (with no argument and no open PR for the branch). Reviews uncommitted local changes via `git diff HEAD`.
- **Auto-detect** — `/code-review:code-review` chooses the mode based on `git status` and whether an open PR exists for the current branch.

## Installation

Users of this marketplace can install via:

```
/plugin install code-review@jazis-ai-marketplace
```

## Usage

```
/code-review:code-review          # auto-detect: local changes or open PR for the branch
/code-review:code-review #123       # review a specific PR
/code-review:code-review 123        # same — bare PR number
/code-review:code-review <pr-url>   # review by URL
/code-review:code-review 12 13 14   # several PRs — grouped by shared ticket
```

The skill also activates automatically when you say "review this PR", "code review", "check this pull request", or "review my changes".

> **Always use the namespaced form.** `/code-review` is a Claude Code **built-in** command, and it
> shadows any plugin skill of the same name — typing it runs the built-in single-pass reviewer, not
> this skill. Invoke this one as `/code-review:code-review`.

## Output

For every finding the skill produces:

- **Classification** — `[Must]` (blocks merge), `[Optional]` (suggestion), `[Question]` (asks the author for rationale). Every badge is bracketed and carries a single leading capital. There is no separate subject line: the badge opens the comment and is followed directly by a sentence stating the finding (for a `[Question]`, the question itself), so the author never reads the verdict twice.
- **Certainty** — is the observation factually true of the code? Findings below 80 are filtered out. Scored separately from importance, so a definitely-present nitpick becomes an `[Optional]` instead of being dropped, and a serious-but-speculative hunch doesn't post as a `[Must]`
- **Materiality** — how much it matters, which is what drives the classification
- **File and line** — every inline-postable finding points at a real `file:line` **that this PR adds or modifies**; pre-existing violations are context, never an ask
- **Suggested fix** — present whenever there is something concrete to propose, which is nearly always for a `[Must]`
- **Why** — the full argument, folded into a collapsed `<details>` block so it costs nothing to skip. Included when it carries evidence the problem and the fix have not already given, and dropped when it would only repeat them

Each posted finding also carries a hidden `<!-- sig: pattern:identifier -->` marker. GitHub does not render it; the next review run uses it to recognise its own earlier comments and react or reply in those threads instead of posting duplicates.

The review body holds only the Summary: **Reasons for change found**, one sentence per reason, then **Comments**, a table with a coloured severity dot and a count per row. Every finding is its own comment on the code. A PR-level finding, or one on a line outside the diff, goes on the nearest suitable diff line, or the first changed line of the PR, and says so.

Findings are read against the PR head, fetched into a local ref, so reviews work on **stacked PRs** whose files don't exist on the branch you have checked out.

Reviewer preferences saved in Claude Code's auto-memory are applied as additional rules — but when such a rule justifies itself with a checkable claim about the codebase ("these paths are excluded from coverage", "the team removes these"), the skill verifies that claim first. If the codebase contradicts it, the finding drops to `[Optional]` with the measurement shown, and you're offered a correction to the rule instead of the same false `[Must]` on every future review.

A memory rule's **carve-out is permission, never a demand**. Most such rules are subtractive ("remove narrative PHPDoc, but keep array-shape annotations"), and the exception clause exempts code from the rule rather than creating a rule of its own — so the skill flags prose a PR *adds*, never prose a PR *deletes*. Relatedly, the skill never asks for documentation to be added or restored: absent documentation is not a finding, and a constraint worth stating is reported as something to express in code (a value object, a guard clause, a named argument, a named test) rather than in a paragraph.

In PR mode the review event is computed automatically: `REQUEST_CHANGES` if any `[Must]` or `[Question]` is present, otherwise `APPROVE`. That verdict also decides how the review lands on GitHub:

- **`APPROVE`** — posted for you straight away. A clean review has nothing for you to weigh, so there is nothing to confirm.
- **anything else** — created as a **pending draft**. The inline comments are attached but published to nobody; you read them on the PR's *Files changed* tab, edit or drop individual ones, and submit with the event you settle on.

Say so up front ("review it and post it") to publish immediately regardless, or ask to see it first ("show me before posting") to get the old `yes` / `no` / `edit` preview gate back.

Replies to existing threads are added to the draft too, so they stay private until you submit. Nothing is ever collected into a "confirming threads" section of the review body. Later in the same session you can ask the skill to submit the draft ("publish it as approved"). It then rebuilds the Summary table from the comments you kept, submits, posts the reactions a draft can't hold, resolves the threads that are done, and offers to remember what you removed.

When the author pushes after a review, the next run is a **delta re-review**. It reviews the new commits, checks each earlier finding against the head (fixed, partly fixed, open, answered), and answers the author's replies in their threads. It doesn't ask the author to undo a change they made on our own advice. A blocking follow-up never goes into an outdated thread, because GitHub folds those away. It gets a fresh comment on the current line instead.

## Requirements

- `gh` CLI authenticated against the target repo (PR mode)
- `git` available locally
- Claude Code 2.1.271 or later for the smallest start-up context
- Repo with optional `CLAUDE.md` / `AGENTS.md` for project-rules checks

## Evals

`skills/code-review/evals/run_evals.py` checks that the slim agent type finds as many known problems as `general-purpose`. It runs 6 small changes to an invented shop project, each with 1 known problem. A full run uses about 1 million tokens:

```bash
python3 skills/code-review/evals/run_evals.py --out /tmp/code-review-evals
```
