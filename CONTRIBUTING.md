# Contributing

## Adding a New Plugin

1. Create a directory under `plugins/` with your plugin name (lowercase, hyphens):

```
plugins/my-plugin/
├── .claude-plugin/
│   └── plugin.json
├── skills/
│   └── my-skill/
│       └── SKILL.md
└── README.md
```

2. Create `.claude-plugin/plugin.json`:

```json
{
  "name": "my-plugin",
  "description": "What the plugin does",
  "author": {
    "name": "Your Name"
  }
}
```

3. Create your skill(s) in `skills/<skill-name>/SKILL.md` with proper frontmatter:

```yaml
---
name: skill-name
description: When Claude should use this skill
allowed-tools: Bash(git diff:*), Read, Grep
---

# Skill instructions here...
```

4. Add the plugin entry to `.claude-plugin/marketplace.json`.

5. Submit a pull request, following [Opening a Pull Request](#opening-a-pull-request).

## Adding a Mod

A mod changes Claude Code's own interface or behaviour (a pane, a band above the prompt, hooks on tool calls) instead of adding a skill. Its layout differs from a skill plugin:

```
plugins/my-mod/
├── .claude-plugin/
│   └── plugin.json
├── hooks/
│   ├── hooks.json        # { "modules": ["./register.tsx"] }
│   └── register.tsx
├── types/index.d.ts      # only when the mod keeps $.state values
└── README.md
```

Check it with `claude plugin validate plugins/my-mod` and `claude plugin test plugins/my-mod` before submitting, then add the marketplace entry as above.

## Guidelines

- One plugin per logical domain (e.g., git workflow, testing, deployment)
- Skills must have clear, descriptive `description` fields for proper auto-invocation
- Write [commit messages](#commit-messages) as Conventional Commits; the pipeline checks them
- Test your skill locally before submitting (place it in `~/.claude/skills/` to verify)
- Keep SKILL.md focused and under 500 lines — use supporting files for reference material

## Commit Messages

Write every commit message as a [Conventional Commit](https://www.conventionalcommits.org/en/v1.0.0/):

```
<type>(<scope>): <summary>

<optional body>

<optional footers>
```

- **Type:** `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`, `perf`, `ci`, `build` or `revert`.
- **Scope:** optional. Name the plugin or area in lowercase letters, digits and hyphens, for example `feat(await): add a timeout`. Never use a ticket key; put it in a footer, such as `Refs: #ABC-12`.
- **Breaking change:** add `!` before the colon, a `BREAKING CHANGE: <what to do>` footer, or both.
- Leave the second line blank.

The pipeline checks every commit in a pull request, except merge commits. Check yours before you push:

```
python3 .github/scripts/check_commit_messages.py origin/main..HEAD
```

Merge pull requests with a merge commit. A squash merge can use the pull request title as the commit message, and that title is not a Conventional Commit.

## Opening a Pull Request

`/pull-request:create-pull-request` (the [pull-request](plugins/pull-request) plugin) follows these rules for you. They apply to pull requests opened by hand too. If you change them here, also change [the pull request template](.github/pull_request_template.md) and [the skill in the plugin](plugins/pull-request/skills/create-pull-request): its `SKILL.md`, `references/pull-request-template.md` and `references/stacked-prs.md`.

### Before you open it

- Work on a branch, never on `main`. Name it `<type>/<kebab-summary>`, for example `feat/await-plugin`.
- Commit everything that belongs to the change. Uncommitted work is not published.
- Give each pull request one reason to exist. If the branch holds several independent groups of commits, open a [stack](#stacked-pull-requests).
- Target `main`, unless the pull request is part of a stack.
- Title it `<TICKET>: <summary>`, for example `ABC-12: Added a timeout`. Start the summary with a capitalised verb in the past tense and keep it to 70 characters, not counting the ticket key. If there is no ticket, use only the summary. Conventional Commits are for commit messages, not for pull request titles.
- Put the ticket key in the title only, never in the body.
- Always open it as a **draft**.

### Template

GitHub fills this in for you from `.github/pull_request_template.md`:

````markdown
<!-- Rules for each section: CONTRIBUTING.md, "Opening a Pull Request". Delete these comments. -->

## ℹ️ Responsibility

- <!-- One sentence: why this PR exists and what it achieves. -->

## 🔍 Summary

<!-- One small sketch of the key point. Delete the section if a sketch adds nothing. -->

```diff

```

## 🛠️ Side effects

<!-- Small changes a reviewer would not expect from the title. Delete the section if there are none. -->

- [what changed] → [why it was touched]

## ⚠️ Additional comments

- <!-- Decisions, trade-offs, links, screenshots. Keep the two lines below last. -->
- Merge danger: [two-way door, or one-way door (reason)]; blast radius: [who or what breaks]
- AI: solution by [model]; PR by [model]
````

### What stays out of the body

The body carries only what a reader cannot get from the diff.

- **Check results.** Leave out test, linter and build outcomes, and the commands you ran. The pipeline reports those.
- **Restatements of the diff, including absences.** Leave out lists of what changed, and lines like "no new dependencies". The Summary sketch and the incidental changes in Side effects are the only exceptions.
- **AI footers.** The `AI:` line is the only mention of AI. Do not add "Generated with" footers, co-author trailers or emoji signatures to the body, or any AI line to a commit.

### Responsibility

- Write one clear sentence that says why the pull request exists and what it achieves.
- Ideally it names one thing and has no "and".

### Summary

- Show the key point of the change as one small sketch in a fenced block:
  - `diff` over pseudocode, a call tree or a file tree, when the surrounding shape already exists
  - plain pseudocode or a tree, when most of it is new
  - Mermaid, when the point is how components interact
- Aim for 15 lines or fewer. Sketch the idea; do not paste the real diff.
- Add at most one short sentence beside it, and no list of changes.
- Omit the section when a sketch adds nothing, such as for a typo, a version bump, a one-line fix or a plain rename.

```diff
 on(save)
-  write content
+  if content is unchanged
+    return cached result
+  write new content
```

### Side effects

- List only small, incidental changes that a reviewer would not expect from the title.
- Use one short line per item: `<what changed> → <why it was touched>`.
- Group items by type (renames, moves, cleanups) if there are several.
- If the list grows past about 5 items, move them to a separate pull request.
- Omit the section when there are none. Do not write "None".

### Additional comments

- Add decisions, trade-offs, context for reviewers, and links to related pull requests or resources.
- Add screenshots if the change affects a user interface.
- Use one short line per item. If an item needs several sentences, put the explanation in the docs and link to it.
- Never omit this section. It always ends with the merge danger line and then the AI line.

**Merge danger**

```
- Merge danger: two-way door; blast radius: settings page
- Merge danger: one-way door (drops a column); blast radius: billing exports
```

- **Door:** it is two-way when reverting the pull request restores the previous state. It is one-way when it does not, such as after migrated data, a published contract or sent messages. Give the reason in brackets for one-way doors only.
- **Blast radius:** say who or what breaks if the pull request is wrong. Look at what uses the changed code, not only at the files in the diff.

**AI**

```
- AI: solution by Claude Opus 5.6; PR by Claude Sonnet 5.6
- AI: solution by Claude Opus 5.6 and Claude Sonnet 5.6; PR by Claude Opus 5.6
- AI: solution model unknown; PR by Claude Opus 5.6
```

- **Solution by:** every model known to have worked on the commits. If you do not know, write `solution model unknown`.
- **PR by:** the model that opened the pull request. If you opened it yourself, write `PR by hand`.
- If no AI was used, say so on this line.

### Stacked pull requests

Use a stack when a branch holds several groups of commits that can be reviewed on their own.

```
main
  ← collective branch      (starts empty, equal to main)
      ← child 1            (base: collective)
          ← child 2        (base: child 1)
```

- Name the collective branch `<type>/collective-<kebab-summary>` and each child `<type>/<N>-<kebab-summary>`. `<N>` is the child's place in the stack, starting at 1.
- Keep the groups in their original commit order. Never reorder commits.
- Each child is a draft, uses the template above, and has a `Part of: <collective PR URL>` line above the merge danger line. Until the collective pull request exists, say there that it is pending.
- Merge the children one by one, starting with child 1, and delete each branch after its merge. GitHub then moves the next child onto the collective branch.
- Open the collective pull request after child 1 merges, then put its URL in the `Part of:` line of every open child. Never add an empty commit to open it sooner.
- Add `[<N>]` to a child's title and `[Collective]` to the collective's title, before the summary. For example: `ABC-12: [1] Added a timeout`.

The collective pull request does not use the template. Its body is:

```
- <one sentence: what this collective introduces or solves>
- This is a collective PR; its code changes are reviewed in the related child PRs below.
- Related PRs:
  - <child PR URLs, in chain order, including merged ones>
- <merge danger line, judged over the whole stack>
- <AI line, combining the models from all children>
```
