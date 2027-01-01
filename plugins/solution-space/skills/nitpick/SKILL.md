---
name: nitpick
description: Finds one break of the repository's written coding standards, fixes it, and opens a small draft pull request without asking. Runs only as /solution-space:nitpick, optionally with a standards file or an area to look in.
argument-hint: "[standards file or area]"
disable-model-invocation: true
allowed-tools: Read, Edit, Write, Grep, Glob, Bash(git fetch:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git worktree add:*), Bash(git worktree remove:*), Bash(git switch -c:*), Bash(git add:*), Bash(git commit:*), Bash(git push -u origin:*), Bash(gh pr list:*), Bash(gh pr create:*), Bash(glab mr list:*), Bash(glab mr diff:*), Bash(glab mr create:*)
---

# Nitpick

Find one break of the coding standards, fix it, and open a draft pull request (PR) that a reviewer can approve in a minute.

Running this command is the user's approval to commit, push a new branch and open one draft PR. Do not ask again, even if the project's docs say to ask before a push. The approval covers nothing else: never merge, force-push or push to the default branch. Every other project rule still applies.

Input: `$ARGUMENTS`. It may name a standards file, or a folder or rule to look at. It is usually empty.

## 1. Start from the newest code

Fetch, then check out the remote default branch in a separate git worktree: `git worktree add --detach <path> origin/<default branch>`. Put it where the project keeps its worktrees, otherwise in `.claude/worktrees/`, because Claude Code asks for permission outside the project folder. The local branch is often behind, so a rule or a break you see there may already be gone. The worktree also keeps the user's unfinished work safe. From here on, `cd` into the worktree and read, edit and run everything there.

List every open PR and the files it changes, and leave those files alone. The lists are short by default, so ask for more:

- GitHub: `gh pr list --limit 1000 --json number,title,files`
- GitLab: `glab mr list --per-page 100`, then `--page 2` and so on until a page is not full. Run `glab mr diff <number>` for each one, because the list has no files.

If you cannot read the list, remove the worktree, say why and stop. Without it you could repeat or block someone's work, and you could not open the PR later either.

## 2. Read the rules

Use the file the user named. Otherwise look for coding rules in `CODING_STANDARDS.md`, `CONTRIBUTING.md`, `CLAUDE.md` and `AGENTS.md`, in that order. Read the project's rules for checks, commits and PRs too.

If no file has coding rules, remove the worktree, say so and stop. Your own taste is not a standard.

## 3. Pick one break

Look first at rules that no tool checks, because tools already catch the rest. Pick a break where all of this is true:

- You can quote the written rule, and none of its exceptions apply.
- The fix keeps the behaviour the same.
- The fix touches few files, and little other code depends on them.

If nothing fits, remove the worktree, say so and stop without a PR. A forced fix wastes the reviewer's time.

## 4. Fix only that

Create a branch in the worktree with `git switch -c`, and name it after the fix. Change the one place. Leave other breaks alone, even in the same file, and mention them in the report.

If no test covers the changed code, add a small one. Run it on the old code first, to prove that the behaviour stays the same.

## 5. Run the project's checks

Run every check the project requires. If one fails because of your change, fix your change. If one still fails, or already failed before your change, stop: do not push and do not open a PR. Report the failure and where the branch is.

## 6. Open the draft PR

Commit and push the branch. Open the PR as a draft with the project's own script and template if it has them, otherwise with `gh` or `glab`. Skip a step that only asks the user to approve the commit, the push or the PR. If any other step needs an approval, stop and report it. Do not create an issue, and leave out the issue reference.

In the PR, quote the rule, say what broke it, and say why the behaviour is the same. Unless the project asks for them, add no AI lines: no "Generated with" footer or emoji signature in the PR, and no co-author trailer in the commit.

## 7. Report

Give the PR link, the rule, the file and the check result. Name other breaks you saw in one line. Leave the worktree in place for review changes, and say where it is.
